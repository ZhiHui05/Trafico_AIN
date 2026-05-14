"""
VERSIÓN SIMPLIFICADA para Testing Rápido
Controla solo los cruces A1 (central), A0 (norte) y B1 (centro) de la matriz 3x3
Útil para verificar el sistema antes de ejecutar con todos los 9 cruces
"""

import asyncio
import traci
import sys
import os
import spade
from spade.agent import Agent
from spade_bdi.bdi import BDIAgent
from spade_artifact import Artifact, ArtifactMixin

# Agregar directorio raíz al path
sys.path.append(os.getcwd())

# Configuración simplificada de solo 3 cruces para testing
CRUCES_TEST = {
    "A1": {
        "semaforo_id": "A1",
        "carriles_entrada": ["A0A1_0", "B1A1_0"],
        "sensores_e2": ["e2det_A0A1_0", "e2det_B1A1_0"],
        "fases": {0: "N-S", 2: "E-W"}
    },
    "A0": {
        "semaforo_id": "A0",
        "carriles_entrada": ["A1A0_0", "B0A0_0"],
        "sensores_e2": ["e2det_A1A0_0", "e2det_B0A0_0"],
        "fases": {0: "N-S", 2: "W-E"}
    },
    "B1": {
        "semaforo_id": "B1",
        "carriles_entrada": ["B0B1_0", "A1B1_0"],
        "sensores_e2": ["e2det_B0B1_0", "e2det_A1B1_0"],
        "fases": {0: "N-S", 2: "E-W"}
    }
}


class SensorE2Artifact(Artifact):
    async def setup(self):
        self.cruce_id = None
        self.lock = asyncio.Lock()

    async def run(self):
        config = CRUCES_TEST.get(self.cruce_id)
        if not config:
            return

        while True:
            try:
                async with self.lock:
                    for sensor_id in config["sensores_e2"]:
                        try:
                            count = traci.lanearea.getLastStepVehicleNumber(sensor_id)
                            jam = traci.lanearea.getJamLengthVehicle(sensor_id)
                            speed = traci.lanearea.getLastStepMeanSpeed(sensor_id)
                            
                            await self.publish(f'sensor_data("{sensor_id}", {count}, {jam}, {speed:.1f})')
                        except:
                            pass
            except:
                break
            await asyncio.sleep(1)


class TrafficLightArtifact(Artifact):
    async def setup(self):
        self.cruce_id = None
        self.lock = asyncio.Lock()

    async def switch_phase(self):
        config = CRUCES_TEST.get(self.cruce_id)
        if not config:
            return

        async with self.lock:
            try:
                tl_id = config["semaforo_id"]
                current = traci.trafficlight.getPhase(tl_id)
                next_phase = 2 if current == 0 else 0
                traci.trafficlight.setPhase(tl_id, next_phase)
                print(f"[TL {tl_id}] Fase: {config['fases'][next_phase]}")
            except Exception as e:
                print(f"[Error TL] {e}")

    async def run(self):
        config = CRUCES_TEST.get(self.cruce_id)
        if not config:
            return

        while True:
            try:
                async with self.lock:
                    state = traci.trafficlight.getRedYellowGreenState(config["semaforo_id"])
                    await self.publish(f'light_state("{config["semaforo_id"]}", "{state}")')
            except:
                break
            await asyncio.sleep(0.5)


class TrafficControllerAgent(ArtifactMixin, BDIAgent):
    def __init__(self, *args, cruce_id: str, sensor_artifact_jid: str, tl_artifact_jid: str, **kwargs):
        super().__init__(*args, **kwargs)
        self.cruce_id = cruce_id
        self.sensor_artifact_jid = sensor_artifact_jid
        self.tl_artifact_jid = tl_artifact_jid
        self.sensor_artifact = None
        self.tl_artifact = None

    def add_custom_actions(self, actions):
        @actions.add(".switch_phase", 0)
        def _switch_phase(agent, term, intention):
            if self.tl_artifact:
                asyncio.run_coroutine_threadsafe(self.tl_artifact.switch_phase(), self.loop)
            yield

    async def setup(self):
        print(f"[{self.jid}] Cruce {self.cruce_id} listo")
        await self.artifacts.focus(self.sensor_artifact_jid, self.on_sensor_update)
        await self.artifacts.focus(self.tl_artifact_jid, self.on_tl_update)

    def on_sensor_update(self, jid, value):
        from spade_bdi.bdi import parse_literal
        try:
            functor, args = parse_literal(value)
            self.bdi.set_belief(functor, *args[0])
        except:
            pass

    def on_tl_update(self, jid, value):
        from spade_bdi.bdi import parse_literal
        try:
            functor, args = parse_literal(value)
            self.bdi.set_belief(functor, *args[0])
        except:
            pass


async def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8813

    print("\n" + "="*50)
    print("TESTING: Control de 3 Cruces (A0, A1, B1)")
    print("="*50 + "\n")
    
    try:
        traci.init(port=port)
        traci.setOrder(2)
        print(f"✓ Conectado a SUMO en puerto {port}")
    except Exception as e:
        print(f"✗ Error: {e}")
        return

    agentes = {}
    artefactos_sensores = {}
    artefactos_semaforos = {}

    print("\n[INIT] Creando 3 cruces de test...\n")

    for cruce_id in ["A1", "A0", "B1"]:
        sensor_artifact = SensorE2Artifact(f"sensor_{cruce_id}@localhost", "1234")
        sensor_artifact.cruce_id = cruce_id
        artefactos_sensores[cruce_id] = sensor_artifact

        tl_artifact = TrafficLightArtifact(f"tl_{cruce_id}@localhost", "1234")
        tl_artifact.cruce_id = cruce_id
        artefactos_semaforos[cruce_id] = tl_artifact

        agent = TrafficControllerAgent(
            f"controller_{cruce_id}@localhost",
            "password",
            os.path.join(os.path.dirname(__file__), "traffic_controller.asl"),
            cruce_id=cruce_id,
            sensor_artifact_jid=sensor_artifact.jid,
            tl_artifact_jid=tl_artifact.jid
        )
        agent.sensor_artifact = sensor_artifact
        agent.tl_artifact = tl_artifact
        agentes[cruce_id] = agent

        await sensor_artifact.start()
        await tl_artifact.start()
        await agent.start()
        print(f"  ✓ Cruce {cruce_id}")

    print("\n--- Simulación (Testing) en marcha ---")
    try:
        step = 0
        while True:
            traci.simulationStep()
            step += 1
            if step % 50 == 0:
                num_vehs = len(traci.vehicle.getIDList())
                print(f"[Paso {step}] Vehículos: {num_vehs}")
            await asyncio.sleep(0.01)

    except KeyboardInterrupt:
        print("\n[Stop]")
    finally:
        for agent in agentes.values():
            if agent.is_alive():
                await agent.stop()
        for artifact in artefactos_sensores.values():
            if artifact.is_alive():
                await artifact.stop()
        for artifact in artefactos_semaforos.values():
            if artifact.is_alive():
                await artifact.stop()
        traci.close()
        print("[Fin]")


if __name__ == "__main__":
    spade.run(main())
