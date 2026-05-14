// ============================================================================
// LÓGICA DE CONTROL DE TRÁFICO - AgentSpeak
// ============================================================================

// Cuando llega dato de sensor con CONGESTIÓN (Count > 7)
+sensor_data(Lane, Count, Jam, Speed) : Count > 7
    <- .switch_phase;
       .print("[ALERTA] Congestión en ", Lane, " (", Count, " veh)").

// Cuando llega dato de sensor NORMAL (Count <= 7)
+sensor_data(Lane, Count, Jam, Speed) : Count <= 7
    <- .print("[OK] ", Lane, " (", Count, " veh)").

// Cuando llega cambio de luz
+light_state(TlId, State)
    <- .print("[LIGHT] ", TlId, "=", State).



