"""DETCHEMEQUIL driver.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete::

    Equil(
        parameters=EquilParameters(
            species=["H2", "O2", "OH", "H2O", "H", "O", "H2O2", "CH4", "CO2", "CO", "N2"],
            const=["p", "T"],
            T=1000.0,
            condensed=[EquilCondensed(species="C", density=2260.0)],
            molefracs={"CH4": 0.15, "O2": 0.15, "N2": "*"},
            atol=1.0e-20,
            rtol=1.0e-6,
            Ttol=0.1,
        ),
        species_database=species_db,
    )

Canonical Python field names match SCHEMA primary keys. DETCHEM spaced aliases
are handled at render time if needed.
"""

from typing import Generator, Tuple

from detchem.custom_types import SimulationResult
from detchem.drivers.DetchemDriver import DetchemDriver
from detchem.drivers.Equil.EquilOutput import EquilOutput
from detchem.drivers.Equil.EquilParameters import (
    EquilCondensed,
    EquilConstToken,
    EquilParameters,
    EquilTRange,
)
from detchem.drivers.Equil.render_equil import parameters_to_application_nodes
from detchem.lib.detchem_node import stringify_detchem_node

type EquilResult = SimulationResult[EquilOutput]


class Equil(DetchemDriver[EquilParameters, EquilOutput]):
    """Run and post-process DETCHEMEQUIL simulations.

    Parameters
    ----------
    parameters:
        TypedDict (or plain dict) describing ``equil.inp`` ``<EQUIL>`` content.
        Prefer ``EquilParameters(...)`` / nested TypedDict constructors for
        IDE autocomplete.
    validate_parameters:
        When ``True`` (default), validate ``parameters`` against
        ``EquilParameters``. Set ``False`` to pass custom / unmodeled keys
        through to ``_render_application_file``.
    """

    binary_name = "equil"
    parameters_type = EquilParameters
    output_resources_class = EquilOutput

    def _parse_input_file(self, parameters: str) -> EquilParameters:
        raise NotImplementedError("Parsing equil.inp / simulation dirs is not implemented yet.")

    def _get_resource_definitions(self):
        return {}

    def _render_application_file(self) -> tuple[str, str]:
        """Serialize ``self.parameters`` into ``equil.inp``."""
        body = stringify_detchem_node(parameters_to_application_nodes(self.parameters))
        return "equil.inp", body + "\n"

    def render_input_files(self) -> Generator[Tuple[str, str], None, None]:
        yield self._render_application_file()
        yield self._render_species_file()
        yield self._render_thermdata()


__all__ = [
    "Equil",
    "EquilCondensed",
    "EquilConstToken",
    "EquilOutput",
    "EquilParameters",
    "EquilResult",
    "EquilTRange",
]
