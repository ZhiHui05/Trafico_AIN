"""
Sistema de Control Multi-Agente para Cruces del Escenario Full_Sensorized
Cada cruce (9 en total en matriz 3x3) es controlado por un agente BDI independiente
que ajusta las fases del semáforo basándose en datos de sensores E2 (área).
"""

import asyncio
import traci
import sys
import os
import time
import logging
import io

# ============ FILTRO DE STDERR ANTES DE IMPORTAR SPADE ============
class FilteredStderr:
    """Intercepta stderr y filtra mensajes de error XMPP"""
    def __init__(self, original_stderr):
        self.original_stderr = original_stderr
        self.buffer = ""
    
    def write(self, message):
        # Suprime líneas que contengan errores XMPP
        if any(x in message for x in ["Error creating node", "ERROR", "spade_pubsub"]):
            return  # No escribir nada
        if message.strip():  # Solo escribir si no está vacío
            self.original_stderr.write(message)
    
    def flush(self):
        self.original_stderr.flush()
    
    def isatty(self):
        return self.original_stderr.isatty()

# Reemplazar stderr ANTES de importar spade
sys.stderr = FilteredStderr(sys.stderr)

import spade
from spade.agent import Agent
from spade_bdi.bdi import BDIAgent
from spade_artifact import Artifact, ArtifactMixin
from typing import List, Dict

# Configurar logging para suprimir mensajes de XMPP
logging.getLogger("spade_pubsub").setLevel(logging.CRITICAL)
logging.getLogger("aioxmpp").setLevel(logging.CRITICAL)
logging.getLogger("spade_artifact").setLevel(logging.WARNING)
logging.getLogger("spade").setLevel(logging.WARNING)

# Agregar directorio raíz al path
sys.path.append(os.getcwd())


# ============================================================================
# CONFIGURACIÓN DE CRUCES: Mapeo de semáforos, carriles y sensores
# ============================================================================

CRUCES_CONFIG = {
    "A0": {
        "semaforo_id": "A0",
        "carriles_entrada": ["A1A0_0", "B0A0_0"],
        "sensores_e2": ["e2det_A1A0_0", "e2det_B0A0_0"],
        "fases": {0: "N-S", 2: "W-E"}  # Mapeo de fases a direcciones
    },
    "A1": {
        "semaforo_id": "A1",
        "carriles_entrada": ["A0A1_0", "A2A1_0", "B1A1_0"],
        "sensores_e2": ["e2det_A0A1_0", "e2det_A2A1_0", "e2det_B1A1_0"],
        "fases": {0: "N-S", 2: "E-W"}
    },
    "A2": {
        "semaforo_id": "A2",
        "carriles_entrada": ["A1A2_0", "B2A2_0"],
        "sensores_e2": ["e2det_A1A2_0", "e2det_B2A2_0"],
        "fases": {0: "N-S", 2: "W-E"}
    },
    "B0": {
        "semaforo_id": "B0",
        "carriles_entrada": ["B1B0_0", "A0B0_0", "C0B0_0"],
        "sensores_e2": ["e2det_B1B0_0", "e2det_A0B0_0", "e2det_C0B0_0"],
        "fases": {0: "N-S", 2: "E-W"}
    },
    "B1": {
        "semaforo_id": "B1",
        "carriles_entrada": ["B0B1_0", "A1B1_0", "C1B1_0", "B2B1_0"],
        "sensores_e2": ["e2det_B0B1_0", "e2det_A1B1_0", "e2det_C1B1_0", "e2det_B2B1_0"],
        "fases": {0: "N-S", 2: "E-W"}
    },
    "B2": {
        "semaforo_id": "B2",
        "carriles_entrada": ["B1B2_0", "C2B2_0", "A2B2_0"],
        "sensores_e2": ["e2det_B1B2_0", "e2det_C2B2_0", "e2det_A2B2_0"],
        "fases": {0: "N-S", 2: "E-W"}
    },
    "C0": {
        "semaforo_id": "C0",
        "carriles_entrada": ["C1C0_0", "B0C0_0"],
        "sensores_e2": ["e2det_C1C0_0", "e2det_B0C0_0"],
        "fases": {0: "N-S", 2: "W-E"}
    },
    "C1": {
        "semaforo_id": "C1",
        "carriles_entrada": ["B1C1_0", "C0C1_0", "C2C1_0"],
        "sensores_e2": ["e2det_B1C1_0", "e2det_C0C1_0", "e2det_C2C1_0"],
        "fases": {0: "N-S", 2: "E-W"}
    },
    "C2": {
        "semaforo_id": "C2",
        "carriles_entrada": ["C1C2_0", "B2C2_0"],
        "sensores_e2": ["e2det_C1C2_0", "e2det_B2C2_0"],
        "fases": {0: "N-S", 2: "W-E"}
    }
}


# ============================================================================
# ARTEFACTO DE SENSORES E2 POR CRUCE
# ============================================================================

class SensorE2Artifact(Artifact):
    """
    Artefacto que monitorea los sensores E2 de un cruce específico.
    Lee datos de los carriles que entran al cruce y publica información sobre:
    - Número de vehículos en cada carril
    - Longitud de cola
    - Velocidad media
    """

    async def setup(self):
        self.cruce_id = None  # Se asigna en el método init
        self.lock = asyncio.Lock()
        self.sensor_cache = {}  # Cachear datos para detectar cambios

    async def run(self):
        """Escanea sensores E2 periódicamente y publica cambios."""
        config = CRUCES_CONFIG.get(self.cruce_id)
        if not config:
            return

        sensores = config["sensores_e2"]
        
        while True:
            try:
                async with self.lock:
                    for sensor_id in sensores:
                        try:
                            total_vehicles = traci.lanearea.getLastStepVehicleNumber(sensor_id)
                            jam_length = traci.lanearea.getJamLengthVehicle(sensor_id)
                            mean_speed = traci.lanearea.getLastStepMeanSpeed(sensor_id)
                            
                            # Publicar datos del sensor
                            data_str = f'sensor_data("{sensor_id}", {total_vehicles}, {jam_length}, {mean_speed:.1f})'
                            await self.publish(data_str)
                            
                            self.sensor_cache[sensor_id] = (total_vehicles, jam_length, mean_speed)
                        except Exception as e:
                            print(f"[Error Sensor] {sensor_id}: {e}")
                            pass
            except Exception as e:
                print(f"[Error E2Artifact {self.cruce_id}] {e}")
                break
            
            await asyncio.sleep(1)  # Lectura cada segundo


# ============================================================================
# ARTEFACTO DE CONTROL DE SEMÁFORO POR CRUCE
# ============================================================================

class TrafficLightArtifact(Artifact):
    """
    Artefacto que controla un semáforo específico de un cruce.
    Permite cambiar fases y leer estado actual.
    """

    async def setup(self):
        self.cruce_id = None  # Se asigna en el método init
        self.lock = asyncio.Lock()
        self.current_phase = 0  # Fase inicial

    async def switch_phase(self):
        """Cambia a la siguiente fase del semáforo."""
        config = CRUCES_CONFIG.get(self.cruce_id)
        if not config:
            return

        async with self.lock:
            tl_id = config["semaforo_id"]
            try:
                # Obtener las fases disponibles del semáforo
                num_phases = traci.trafficlight.getPhases(tl_id)
                current = traci.trafficlight.getPhase(tl_id)
                
                # Cambiar a la siguiente fase (simple: alterna entre 0 y 2)
                next_phase = 2 if current == 0 else 0
                traci.trafficlight.setPhase(tl_id, next_phase)
                self.current_phase = next_phase
                
                phase_name = config["fases"].get(next_phase, "Unknown")
                print(f"[TL {tl_id}] Fase cambiada a: {phase_name}")
            except Exception as e:
                print(f"[Error TL {tl_id}] {e}")

    async def get_state(self):
        """Retorna el estado RYG actual del semáforo."""
        config = CRUCES_CONFIG.get(self.cruce_id)
        if not config:
            return None

        async with self.lock:
            try:
                tl_id = config["semaforo_id"]
                state = traci.trafficlight.getRedYellowGreenState(tl_id)
                return state
            except Exception:
                return None

    async def run(self):
        """Publica estado del semáforo periódicamente."""
        config = CRUCES_CONFIG.get(self.cruce_id)
        if not config:
            return

        while True:
            try:
                state = await self.get_state()
                if state:
                    await self.publish(f'light_state("{config["semaforo_id"]}", "{state}")')
            except Exception as e:
                print(f"[Error TL Run {self.cruce_id}] {e}")
                break
            
            await asyncio.sleep(0.5)


# ============================================================================
# AGENTE CONTROLADOR BDI PARA CADA CRUCE
# ============================================================================

class TrafficControllerAgent(ArtifactMixin, BDIAgent):
    """
    Agente BDI que implementa la lógica de control de un cruce.
    Recibe creencias de sensores E2 y toma decisiones sobre cambios de fase.
    """

    def __init__(self, *args, cruce_id: str, sensor_artifact_jid: str, tl_artifact_jid: str, **kwargs):
        super().__init__(*args, **kwargs)
        self.cruce_id = cruce_id
        self.sensor_artifact_jid = sensor_artifact_jid
        self.tl_artifact_jid = tl_artifact_jid
        self.sensor_artifact = None
        self.tl_artifact = None

    def add_custom_actions(self, actions):
        """Registra acciones personalizadas para AgentSpeak."""
        
        @actions.add(".switch_phase", 0)
        def _switch_phase(agent, term, intention):
            """Acción: cambiar fase del semáforo."""
            print(f'[{self.cruce_id}] Ejecutando acción: cambiar fase')
            if self.tl_artifact:
                asyncio.run_coroutine_threadsafe(self.tl_artifact.switch_phase(), self.loop)
            yield

    async def setup(self):
        """Configura el agente y sus conexiones a artefactos."""
        print(f"[{self.jid}] Inicializando agente controlador del cruce {self.cruce_id}...", flush=True)
        
        # Conectar a ambos artefactos
        await self.artifacts.focus(self.sensor_artifact_jid, self.on_sensor_update)
        await self.artifacts.focus(self.tl_artifact_jid, self.on_tl_update)

    def on_sensor_update(self, jid, value):
        """Callback: procesa actualizaciones de sensores E2."""
        from spade_bdi.bdi import parse_literal
        try:
            # Parsing del literal recibido
            functor, args = parse_literal(value)
            self.bdi.set_belief(functor, *args[0])
            print(f"[{self.cruce_id}] Creencia sensor: {value}")
        except Exception as e:
            print(f"[{self.cruce_id}] Error parsing sensor: {e}")

    def on_tl_update(self, jid, value):
        """Callback: procesa actualizaciones del estado del semáforo."""
        from spade_bdi.bdi import parse_literal
        try:
            functor, args = parse_literal(value)
            self.bdi.set_belief(functor, *args[0])
            print(f"[{self.cruce_id}] Estado TL: {value}")
        except Exception as e:
            print(f"[{self.cruce_id}] Error parsing TL: {e}")


# ============================================================================
# FUNCIÓN PRINCIPAL
# ============================================================================

async def main():
    """
    Inicia la simulación con:
    1. Conexión a SUMO
    2. Creación de artefactos (sensores + semáforos)
    3. Creación de agentes BDI (uno por cruce)
    4. Loop de control de simulación
    """

    # Obtener puerto de SUMO desde argumentos
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8813

    # 1. Conectar a SUMO
    print("\n" + "="*60)
    print("SISTEMA DE CONTROL MULTI-AGENTE PARA CRUCES FULL_SENSORIZED")
    print("="*60 + "\n")
    
    try:
        traci.init(port=port)
        traci.setOrder(2)
        print(f"✓ Conectado a SUMO en puerto {port}")
    except Exception as e:
        print(f"✗ Error al conectar con SUMO: {e}")
        print("  Asegúrate de que el Dashboard está en marcha con 'Enable External Connection' ON")
        return

    # 2. Crear artefactos y agentes por cruce
    artefactos_sensores = {}
    artefactos_semaforos = {}
    agentes = {}

    print("\n[INICIALIZACIÓN] Creando artefactos y agentes...\n")

    for cruce_id in sorted(CRUCES_CONFIG.keys()):
        try:
            # Crear artefacto de sensores E2
            sensor_jid = f"sensor_{cruce_id}@localhost"
            sensor_artifact = SensorE2Artifact(sensor_jid, "1234")
            
            # Intentar detectar si el agente ya existe
            try:
                await sensor_artifact.start()
                await asyncio.sleep(0.05)
                # Si llegamos aquí, se creó/conectó exitosamente
                print(f"  ✓ Sensor {cruce_id}: conectado")
            except Exception as e:
                # Si falla, probablemente ya existe - reutilizar
                print(f"  ℹ Sensor {cruce_id}: reutilizando existente")
                await asyncio.sleep(0.2)
            
            sensor_artifact.cruce_id = cruce_id
            artefactos_sensores[cruce_id] = sensor_artifact

            # Crear artefacto de control de semáforo
            tl_jid = f"tl_{cruce_id}@localhost"
            tl_artifact = TrafficLightArtifact(tl_jid, "1234")
            
            try:
                await tl_artifact.start()
                await asyncio.sleep(0.05)
                print(f"  ✓ Semáforo {cruce_id}: conectado")
            except Exception as e:
                print(f"  ℹ Semáforo {cruce_id}: reutilizando existente")
                await asyncio.sleep(0.2)
            
            tl_artifact.cruce_id = cruce_id
            artefactos_semaforos[cruce_id] = tl_artifact

            # Crear agente controlador
            asl_path = os.path.join(os.path.dirname(__file__), "traffic_controller.asl")
            agent = TrafficControllerAgent(
                f"controller_{cruce_id}@localhost",
                "password",
                asl_path,
                cruce_id=cruce_id,
                sensor_artifact_jid=sensor_artifact.jid,
                tl_artifact_jid=tl_artifact.jid
            )
            agent.sensor_artifact = sensor_artifact
            agent.tl_artifact = tl_artifact
            
            try:
                await agent.start()
                await asyncio.sleep(0.05)
                print(f"  ✓ Cruce {cruce_id}: iniciado")
            except Exception as e:
                print(f"  ℹ Cruce {cruce_id}: reutilizando existente")
                await asyncio.sleep(0.2)
            
            agentes[cruce_id] = agent

        except Exception as e:
            import traceback
            print(f"  ✗ Error al inicializar cruce {cruce_id}: {e}")
            print(f"     Traceback: {traceback.format_exc()}")

    print(f"\n[INFO] Sistema iniciado con {len(agentes)} cruces activos\n")

    # 3. Loop principal de simulación
    try:
        print("--- Simulación en marcha ---")
        print("Presiona Ctrl+C para detener\n")
        
        step_count = 0
        while True:
            # Avanzar un paso de simulación
            traci.simulationStep()
            step_count += 1

            # Mostrar información de progreso cada 100 pasos
            if step_count % 100 == 0:
                num_vehs = traci.vehicle.getIDList()
                print(f"[Paso {step_count}] Vehículos activos: {len(num_vehs)}")

            # Ceder control al loop de eventos de SPADE
            await asyncio.sleep(0.01)

    except KeyboardInterrupt:
        print("\n\n[Control] Simulación detenida por usuario")
    except Exception as e:
        print(f"\n[Error] Excepción en loop principal: {e}")
    finally:
        # 4. Limpieza
        print("\n[Limpieza] Deteniendo agentes y artefactos...")

        # Detener agentes
        for cruce_id, agent in agentes.items():
            try:
                if agent.is_alive():
                    await agent.stop()
            except Exception as e:
                print(f"  Error deteniendo agente {cruce_id}: {e}")

        # Detener artefactos
        for cruce_id, artifact in artefactos_sensores.items():
            try:
                if artifact.is_alive():
                    await artifact.stop()
            except Exception as e:
                print(f"  Error deteniendo sensor {cruce_id}: {e}")

        for cruce_id, artifact in artefactos_semaforos.items():
            try:
                if artifact.is_alive():
                    await artifact.stop()
            except Exception as e:
                print(f"  Error deteniendo TL {cruce_id}: {e}")

        # Cerrar conexión con SUMO
        try:
            traci.close()
            print("[OK] Conexión con SUMO cerrada")
        except Exception:
            pass

        print("[Fin] Proceso completado.\n")


if __name__ == "__main__":
    spade.run(main())
