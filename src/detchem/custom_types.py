from dataclasses import dataclass
from typing import Dict, TypedDict, Literal, Optional, TypeVar, Generic
from enum import Enum

from detchem.lib.parse_csv import ParseCSVParams
from detchem.drivers.utils.OutputResources import OutputResources, Logs

type Stoichiometry = Dict[str, float | int]  # {species_name: stoichiometric_coefficient}
type UnityFraction = Dict[str, float | Literal["*"]] # {species_name: fraction_value} for mole_fractions, mass_fractions, or coverage_fractions; "*" indicates unknown fraction
type NumericalUnityFraction = Dict[str, float]  # {species_name: fraction_value} for mole_fractions, mass_fractions, or coverage_fractions

class TransportData(TypedDict):
    geometry_index: Literal[1,2,3] # 1: linear, 2: nonlinear, 3: spherical
    lennard_jones_potential_well_depth: float # epsilon/k_B in K
    lennard_jones_collision_diameter: float # sigma in Angstroms
    dipole_moment: float # mu in Debye
    polarizability: float # alpha in cubic Angstroms
    rotational_relaxation_collision_number: float # Z_rot at 298K
    comment: str | None

class SimulationStatus(Enum):
    """Enumeration of possible simulation outcomes."""
    SUCCESS = "SUCCESS"
    LICENSE_FAIL = "LICENSE_FAIL"
    DRIVER_ERROR = "DRIVER_ERROR"
    TIMEOUT = "TIMEOUT"
    MISSING_OUTPUT = "MISSING_OUTPUT"
    POSTPROCESS_FAIL = "POSTPROCESS_FAIL"
    CRASH = "CRASH"
    CACHE_ERROR = "CACHE_ERROR"


TParameters = TypeVar("TParameters")
TOutput = TypeVar("TOutput", bound=OutputResources)
@dataclass
class SimulationResult(Generic[TOutput]):
  success: bool
  status: SimulationStatus
  directory: str
  logs: Logs
  error_message: Optional[str] = None
  _output: Optional[TOutput] = None

  @property
  def output(self) -> TOutput:
    if self._output is None:
        raise RuntimeError(
            f"Simulation failed ({self.status.value}): {self.error_message}"
        )
    if not self.success:
        print(f"Simulation failed ({self.status.value}): {self.error_message}")
        print("Trying to return partial results.")
    return self._output

type ResourceDefinitions = dict[str, ParseCSVParams]

