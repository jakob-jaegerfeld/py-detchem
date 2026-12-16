"""DETCHEMCSTR driver.

Prefer constructing parameters via TypedDict call syntax for IDE autocomplete::

    Cstr(
        parameters=CstrParameters(
            INITIAL=CstrInitial(T=1200.0, MOLEFRAC={"NO2": 0.1, "N2": "*"}),
            INLET=CstrInlet(T=1200.0, Vflux=0.01, MOLEFRAC={"NO2": 0.1, "N2": "*"}),
            time=100.0,
            **{"p/Pa": 100000.0},
            volume=1.0,
            surface=1.0,
            isothermal=False,
            surface_model=SurfaceModelParameters(chemsurf=ChemsurfParams(time=1.0)),
        ),
        species_database=species_db,
    )

Canonical Python field names match SCHEMA primary keys. DETCHEM spaced aliases
are handled at render time if needed.
"""

from detchem.custom_types import SimulationResult
from detchem.drivers.Cstr.CstrOutput import CstrOutput
from detchem.drivers.Cstr.CstrParameters import (
    CstrCascadeParams,
    CstrInitial,
    CstrInlet,
    CstrParameters,
)
from detchem.drivers.Cstr.render_cstr import (
    ensure_default_cstr_params,
    parameters_to_application_nodes,
)
from detchem.drivers.DetchemDriver import MECHANISM_FILE_NAME, DetchemDriver
from detchem.drivers.shared.render_surface_model import ensure_default_surface_model
from detchem.drivers.shared.surface_model import ChemsurfParams, SurfaceModelParameters
from detchem.lib.detchem_node import stringify_detchem_node

type CstrResult = SimulationResult[CstrOutput]


class Cstr(DetchemDriver[CstrParameters, CstrOutput]):
    """Run DETCHEMCSTR simulations (single tank or optional ``<CASCADE>``)."""

    binary_name = "cstr"
    parameters_type = CstrParameters
    output_resources_class = CstrOutput

    def _parse_input_file(self, parameters: str) -> CstrParameters:
        raise NotImplementedError("Cstr input-file parsing is not implemented yet.")

    def _get_resource_definitions(self):
        raise NotImplementedError(
            "Cstr uses CstrOutput.csv_definitions; _get_resource_definitions is unused."
        )

    def _render_application_file(self) -> tuple[str, str]:
        """Serialize ``self.parameters`` into ``cstr.inp``."""
        params = ensure_default_surface_model(
            self.parameters, inject=bool(self.surface)
        )
        params = ensure_default_cstr_params(params)
        body = stringify_detchem_node(parameters_to_application_nodes(params))
        content = (
            "{include species.inp}\n"
            + "{include "
            + MECHANISM_FILE_NAME
            + "}\n"
            + body
            + "\n"
        )
        return "cstr.inp", content


__all__ = [
    "ChemsurfParams",
    "Cstr",
    "CstrCascadeParams",
    "CstrInitial",
    "CstrInlet",
    "CstrOutput",
    "CstrParameters",
    "CstrResult",
    "SurfaceModelParameters",
]
