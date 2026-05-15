# Sistema Multi-Agente de Control de Cruces de Tráfico con SUMO

## 📋 Descripción del Proyecto

Este proyecto implementa un **sistema distribuido de agentes inteligentes** para controlar automáticamente los semáforos de una red de tráfico urbana. Utiliza:

- **SUMO** (Simulation of Urban Mobility): Simulador realista de tráfico vehicular
- **SPADE** (Smart Python Agent Development Environment): Framework para desarrollo de agentes
- **AgentSpeak**: Lenguaje BDI (Belief-Desire-Intention) para lógica de decisión
- **Artefactos**: Modelo de comunicación entre agentes y entorno

### Características Principales

✅ **9 Agentes BDI independientes** - Uno por cada cruce de la red  
✅ **Control inteligente de semáforos** - Cambio automático basado en congestión  
✅ **Lectura de sensores E2** - Monitoreo en tiempo real del flujo de vehículos  
✅ **Comunicación mediante artefactos** - Desacoplamiento entre agentes y sensores  
✅ **Escalable** - Fácil agregar más cruces o modificar lógica  

---

## 🏗️ Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────┐
│  SUMO Dashboard (Visualización)                      │
│  - 9 semáforos                                      │
│  - 24 sensores E2                                   │
│  - Vehículos dinámicos                              │
└────────────────────┬────────────────────────────────┘
                     │ TraCI (Puerto 8813)
                     ▼
        ┌──────────────────────────────┐
        │   Sistema Multi-Agente SPADE │
        │                              │
        │  Para cada cruce (A0-C2):   │
        │  ┌─────────────────────────┐│
        │  │ SensorE2Artifact        ││
        │  │ - Lee sensores E2       ││
        │  │ - Publica creencias     ││
        │  └────────┬────────────────┘│
        │           │                 │
        │  ┌────────▼────────────────┐│
        │  │ TrafficControllerAgent  ││
        │  │ (BDI + AgentSpeak)      ││
        │  │ - Toma decisiones       ││
        │  │ - Cambia fases          ││
        │  └────────┬────────────────┘│
        │           │                 │
        │  ┌────────▼────────────────┐│
        │  │ TrafficLightArtifact    ││
        │  │ - Controla semáforo     ││
        │  │ - Publica estado        ││
        │  └─────────────────────────┘│
        │                              │
        └──────────────────────────────┘
```

---

## 📂 Estructura de Archivos

### Archivos Principales

```
examples/
├── full_sensorized_controller.py        (Sistema completo - 9 cruces)
├── full_sensorized_controller_test.py   (Versión test - 3 cruces)
├── traffic_controller.asl               (Lógica de decisión en AgentSpeak)
├── run_full_sensorized.sh               (Script de ejecución)
└── README.md                            (Este archivo)
```

### Descripción de Archivos

#### 1. **full_sensorized_controller.py** (Producción)
Sistema completo que controla los 9 cruces del escenario full_sensorized.

**Componentes:**

- **CRUCES_CONFIG**: Dictionary con configuración de cada cruce (semáforos, carriles, sensores)
- **SensorE2Artifact**: Lee datos de sensores E2 y publica creencias
- **TrafficLightArtifact**: Controla semáforos y cambia fases
- **TrafficControllerAgent**: Agente BDI que toma decisiones basadas en sensores
- **main()**: Orquestación principal

**Flujo:**
```
SUMO → SensorE2Artifact → sensor_data() → TrafficControllerAgent 
    → Evalúa reglas ASL → .switch_phase → TrafficLightArtifact 
    → Cambia semáforo → Visualización Dashboard
```

#### 2. **full_sensorized_controller_test.py** (Testing)
Versión simplificada con 3 cruces (A0, A1, B1) para verificación rápida.

**Uso:** Debugging sin complejidad de 9 agentes

#### 3. **traffic_controller.asl** (Lógica BDI)
Archivo AgentSpeak que define las reglas de decisión.

```asl
// Si llegan > 7 vehículos → cambiar fase
+sensor_data(Lane, Count, Jam, Speed) : Count > 7
    <- .switch_phase;
       .print("[ALERTA] Congestión...").

// Si llegan <= 7 vehículos → log normal
+sensor_data(Lane, Count, Jam, Speed) : Count <= 7
    <- .print("[OK] Flujo normal").

// Log de cambios de luz
+light_state(TlId, State)
    <- .print("[LIGHT] Estado: ", State).
```

#### 4. **run_full_sensorized.sh** (Script)
Automatiza la activación del entorno y ejecución del sistema.

```bash
#!/bin/bash
# 1. Activa virtual environment
# 2. Valida archivos necesarios
# 3. Ejecuta full_sensorized_controller.py
```

---

## 🚀 Pasos para Ejecutar el Proyecto

### Requisitos Previos

```bash
# Python 3.8+
python --version

# Paquetes instalados (en el venv de SUMO)
pip list | grep -E "spade|sumo|traci"

# run_full_sensorized.sh
hay q cambiar las rutas y adaptarlas las ordenador personal
```

### Ejecución Paso a Paso

#### **Paso 1: Abrir Terminal 1 - Iniciar Dashboard SUMO**

```bash
cd /home/zhihuili/ain/sumo
uv run streamlit run dashboard.py
```

Se abrirá en `http://localhost:8501`

#### **Paso 2: Configurar Dashboard**

En la interfaz web:

1. **Scenario**: Seleccionar `full_sensorized`
2. **Enable External Connection**: Marcar ✓
3. **Agent Port**: Dejar en `8813` (default)
4. **Speed**: Seleccionar velocidad (1.0x = tiempo real)
5. Click: **▶️ Start**

⏳ Esperar a que cargue (10-15 segundos)
#### **Paso 3: Abrir Terminal 2 - Ejecutar SPADE**

```bash
cd /home/zhihuili/ain
uv run spade run
```

#### **Paso 4: Abrir Terminal 3 - Ejecutar Agentes**

```bash
cd /home/zhihuili/ain/sumo
./examples/run_full_sensorized.sh
```


### Salida Esperada

```

============================================================
  SISTEMA DE CONTROL MULTI-AGENTE - FULL SENSORIZED
============================================================

[1/3] Activando virtual environment...
✓ Entorno activado
[2/3] Validando archivos...
✓ Archivos validados
[3/3] Iniciando sistema de agentes (Puerto: 8813)...

───────────────────────────────────────────────────────
Instrucciones:
  1. Asegurar que el Dashboard está en marcha
  2. Seleccionar: full_sensorized
  3. Marcar: 'Enable External Connection'
  4. Hacer clic en Start

Presiona Ctrl+C en esta terminal para detener
───────────────────────────────────────────────────────


============================================================
SISTEMA DE CONTROL MULTI-AGENTE PARA CRUCES FULL_SENSORIZED
============================================================

✓ Conectado a SUMO en puerto 8813

[INICIALIZACIÓN] Creando artefactos y agentes...

2026-05-14 18:32:45.335 | INFO     | spade_artifact.artifact:_async_connect:199 - Agent sensor_a0@localhost connected and authenticated.
  ✓ Sensor A0: conectado
2026-05-14 18:32:45.765 | INFO     | spade_artifact.artifact:_async_connect:199 - Agent tl_a0@localhost connected and authenticated.
  ✓ Semáforo A0: conectado
[controller_a0@localhost] Inicializando agente controlador del cruce A0...
  ✓ Cruce A0: iniciado
2026-05-14 18:32:46.794 | INFO     | spade_artifact.artifact:_async_connect:199 - Agent sensor_a1@localhost connected and authenticated.
  ✓ Sensor A1: conectado
2026-05-14 18:32:47.244 | INFO     | spade_artifact.artifact:_async_connect:199 - Agent tl_a1@localhost connected and authenticated.
  ✓ Semáforo A1: conectado
[controller_a1@localhost] Inicializando agente controlador del cruce A1...
  ✓ Cruce A1: iniciado

[INFO] Sistema iniciado con 9 cruces activos

--- Simulación en marcha ---
Presiona Ctrl+C para detener



--- Simulación en marcha ---

[Paso 100] Vehículos activos: 45
[ALERTA] e2det_A0A1_0 - Vehículos: 8, Cola: 25.3m
[A1] Ejecutando acción: cambiar fase
```

---

## 📊 Matriz de Cruces (3×3)

```
     N ↑
     A0 --- A1 --- A2
     |      |      |
 W ← B0 --- B1 --- B2 → E
     |      |      |
     C0 --- C1 --- C2
     ↓ S
```

**Configuración por cruce:**

| Cruce | Semáforo | Carriles | Sensores E2 |
|-------|----------|----------|-------------|
| A0    | A0       | A1A0_0, B0A0_0 | e2det_A1A0_0, e2det_B0A0_0 |
| A1    | A1       | A0A1_0, A2A1_0, B1A1_0 | e2det_A0A1_0, e2det_A2A1_0, e2det_B1A1_0 |
| ... | ... | ... | ... |

Ver `CRUCES_CONFIG` en `full_sensorized_controller.py` línea 15-59 para todos.

---

## 🧠 Cómo Funciona la Lógica de Control

### Ciclo de Decisión

1. **Sensor lee datos**: `traci.lanearea.getLastStepVehicleNumber()`
2. **Artefacto publica**: `await self.publish(f'sensor_data(...)')`
3. **Agente recibe**: `on_sensor_update()` callback
4. **Agente evalúa reglas ASL**: `+sensor_data(...) : Count > 7`
5. **Si se cumple condición**: Ejecuta `.switch_phase`
6. **Semáforo cambia**: `traci.trafficlight.setPhase()`
7. **Artefacto publica nuevo estado**: `light_state(...)`

### Parámetros Configurables

**Umbral de congestión** (en `traffic_controller.asl`):

```asl
// Cambiar de fase si hay > 7 vehículos
+sensor_data(Lane, Count, Jam, Speed) : Count > 7

// Para más sensible: Count > 5
// Para menos sensible: Count > 10
```

**Periodos de lectura** (en `full_sensorized_controller.py`):

```python
# Lectura de sensores
await asyncio.sleep(1)      # Cada 1 segundo

# Publicación de estado
await asyncio.sleep(0.5)    # Cada 0.5 segundos
```

---

## 🔧 Versión Testing (3 Cruces)

Para pruebas rápidas sin 9 agentes:

```bash
cd /home/zhihuili/ain/sumo/examples
python full_sensorized_controller_test.py 8813
```

Solo controla: **A0, A1, B1**

Ideal para:
- Verificar cambios
- Debugging
- Pruebas de lógica

---

## 🛑 Detener el Sistema

**Terminal 1 (Dashboard):**
- Ctrl+C o Click ⏹️ Stop

**Terminal 2 (Agentes):**
- Ctrl+C

---

## 📈 Métricas Observables

En el **Dashboard**:
- Color de semáforos (rojo/verde/amarillo)
- Vehículos en movimiento
- Velocidad media
- Densidad de tráfico

En la **Terminal de Agentes**:
- Datos de sensores E2
- Cambios de fase
- Eventos de congestión

---

## 🐛 Troubleshooting

### Error: "No se pudo conectar con SUMO"
```
Solución:
1. Verificar que Dashboard está corriendo
2. Asegurar "Enable External Connection" está marcado
3. Verificar puerto 8813 de disponible
```

### Error: "ModuleNotFoundError: No module named 'spade'"
```
Solución:
source /home/zhihuili/ain/sumo/.venv/bin/activate
pip install spade spade-bdi spade-artifact
```

### No hay cambios de semáforos en Dashboard
```
Solución:
1. Verificar que hay vehículos en simulación
2. Ver logs en Terminal 2 para [ALERTA]
3. Aumentar umbral temporalmente (Count > 3)
```

---

## 📚 Archivos Adicionales Disponibles

- **QUICKSTART.md**: Inicio rápido (5 minutos)
- **ARCHITECTURE.md**: Documentación técnica detallada
- **IMPLEMENTATION_SUMMARY.md**: Resumen ejecutivo
- **FULL_SENSORIZED_README.md**: Guía completa del escenario

---

## 📝 Notas Técnicas

### SPADE BDI
- **Creencias**: Datos del entorno (sensor_data, light_state)
- **Planes**: Reglas de decisión ("+sensor_data : Count > 7 <- .switch_phase")
- **Acciones**: Funciones Python registradas (".switch_phase" ejecuta cambio)

### Artefactos (A&A)
- Desacopla agentes del entorno
- Publicación/Suscripción de cambios
- Thread-safe con locks asyncio

### TraCI
- Librería de cliente para comunicar con SUMO
- Lee/controla simulador en tiempo real
- Puerto 8813 para conexión externa

---

## 🎯 Próximos Pasos (Extensiones Posibles)

- [ ] Comunicación inter-agentes (V2V)
- [ ] Machine Learning para optimización
- [ ] Coordinación global de cruces
- [ ] Prioridades (autobús > auto)
- [ ] Interfaz gráfica web avanzada

---

## 📄 Licencia

Proyecto educativo - Uso libre

---

## 👨‍💼 Contacto

Para dudas sobre el código, ver documentación en carpeta `examples/`

---

**¡Sistema listo para usar! 🚀**
