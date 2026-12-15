import os
from types import SimpleNamespace

SIMULATION_DIR = os.environ.get("TMPDIR", ".simulations")
ERROR_LOG_FILENAME = "error.log"
MAX_WORKERS = os.cpu_count() or 1

STDOUT_FILE_NAME = "stdout.log"
STDERR_FILE_NAME = "stderr.log"

# Centralized physical constants (SI Units)
Constants = SimpleNamespace(
    R = 8.314462618, # Ideal gas constant in J/(mol*K)
    T_std = 298.15, # Standard temperature in K
    k_b = 1.380649e-23, # Boltzmann constant in J/K
    h = 6.62607015e-34,  # Planck constant in J*s
    atm = 101325.0  # Standard atmospheric pressure in Pa
)
