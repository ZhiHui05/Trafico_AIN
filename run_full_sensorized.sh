#!/bin/bash

# ============================================================================
# Script de Inicio: Sistema Multi-Agente de Control de Cruces (Full Sensorized)
# ============================================================================
# 
# Uso: ./run_full_sensorized.sh [puerto]
# Ejemplo: ./run_full_sensorized.sh 8813
#
# Este script ejecuta el sistema de agentes en una terminal limpia
# ============================================================================

set -e

# Configuración
SUMO_ROOT="$HOME/ain/sumo" #Adaptar la ruta 
EXAMPLES_DIR="$SUMO_ROOT/examples" #Adaptar la ruta
VENV_PATH="$SUMO_ROOT/.venv"
PORT="${1:-8813}"

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}"
echo "============================================================"
echo "  SISTEMA DE CONTROL MULTI-AGENTE - FULL SENSORIZED"
echo "============================================================"
echo -e "${NC}"

# Verificar que el venv existe
if [ ! -d "$VENV_PATH" ]; then
    echo -e "${RED}✗ Error: Virtual environment no encontrado en $VENV_PATH${NC}"
    exit 1
fi

# Activar virtual environment
echo -e "${YELLOW}[1/3] Activando virtual environment...${NC}"
source "$VENV_PATH/bin/activate"
echo -e "${GREEN}✓ Entorno activado${NC}"

# Verificar que los archivos necesarios existen
echo -e "${YELLOW}[2/3] Validando archivos...${NC}"

if [ ! -f "$EXAMPLES_DIR/full_sensorized_controller.py" ]; then
    echo -e "${RED}✗ Falta: full_sensorized_controller.py${NC}"
    exit 1
fi

if [ ! -f "$EXAMPLES_DIR/traffic_controller.asl" ]; then
    echo -e "${RED}✗ Falta: traffic_controller.asl${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Archivos validados${NC}"

# Ejecutar el sistema
echo -e "${YELLOW}[3/3] Iniciando sistema de agentes (Puerto: $PORT)...${NC}"
echo ""
echo -e "${BLUE}───────────────────────────────────────────────────────${NC}"
echo -e "${BLUE}Instrucciones:${NC}"
echo "  1. Asegurar que el Dashboard está en marcha"
echo "  2. Seleccionar: full_sensorized"
echo "  3. Marcar: 'Enable External Connection'"
echo "  4. Hacer clic en Start"
echo ""
echo -e "${YELLOW}Presiona Ctrl+C en esta terminal para detener${NC}"
echo -e "${BLUE}───────────────────────────────────────────────────────${NC}"
echo ""

cd "$EXAMPLES_DIR"
python full_sensorized_controller.py "$PORT"

echo ""
echo -e "${GREEN}✓ Sistema finalizado${NC}"
