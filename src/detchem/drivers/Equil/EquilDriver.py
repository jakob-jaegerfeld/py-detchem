"""DETCHEMEQUIL driver and TypedDict parameter schema.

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

Canonical Python field names only (``T``, ``const``, ``molefracs``, …). DETCHEM
aliases such as ``temperature`` / ``pressure`` / ``TEMPRATURES`` are handled at
parse/render time if needed.

Note: do not enable ``from __future__ import annotations`` here — TypedDict
needs runtime ``NotRequired`` forms for ``__optional_keys__``.
"""

from typing import Literal, NotRequired, TypedDict, Generator, Tuple

from detchem.custom_types import SimulationResult, UnityFraction
from detchem.drivers.DetchemDriver import DetchemDriver
from detchem.drivers.Equil.render_equil import parameters_to_application_nodes
from detchem.drivers.utils.OutputResources import OutputResources
from detchem.lib.detchem_node import stringify_detchem_node
from detchem.lib.parse_csv import IParsedCSV, ParseCSVParams, ParseCSVParamsWithPath


class EquilOutput(OutputResources):
    csv_definitions: dict[str, ParseCSVParams] = {
        "equil.plt": {
            'delimiter': r'\s+',
            'skiprows': [0, 1],
        },
    }
    @property
    def equil(self) -> IParsedCSV:
        key = "equil.plt"
        parse_csv_defintion: ParseCSVParamsWithPath = self._add_path_csv_definition(key, self.csv_definitions[key])
        return self._load_csv(key, parse_csv_defintion)

    def __repr__(self) -> str:
        return f"ChannelOutput(available={list(["self.available_outputs"])})"


type EquilResult = SimulationResult[EquilOutput]

EquilConstToken = Literal["p", "V", "T", "S", "H"]

# ``from`` is a Python keyword; functional form keeps the DETCHEM range token names.
# Values may be bare floats or unit-bearing strings (e.g. ``100[degC]``).
EquilTRange = TypedDict(
    "EquilTRange",
    {"from": float | str, "to": float | str, "step": float | str},
)


class EquilCondensed(TypedDict):
    """One line in ``<CONDENSED>``: species name and density (kg/m³)."""

    species: str
    density: float | str


class EquilParameters(TypedDict):
    """Python model of ``equil.inp`` ``<EQUIL>`` content.

    Nested keys mirror DETCHEMEQUIL tags/members from SCHEMA. Omit optional
    fields to let the renderer skip them (DETCHEM defaults apply).

    Mutual exclusions / constraints:

    - Temperature: set either a scalar ``T`` (float) **or** a ``<T>`` sweep/list
      as ``T`` = ``EquilTRange`` / ``list[float]`` — one form only (not both a
      scalar and a range/list in the same input).
    - Composition: provide ``molefracs`` **or** ``massfracs``, not both.
    - ``const``: exactly two held properties from ``{p, V, T, S, H}``. Do not
      combine ``T`` and ``H``. Examples use ``p T`` and ``V T``.

    Numeric fields may be ``float`` or unit-bearing strings (e.g. ``1 [L]``,
    ``1013.25[hPa]``) as used in the example corpus.
    """

    species: list[str]
    const: list[EquilConstToken]
    T: NotRequired[float | EquilTRange | list[float]]
    p: NotRequired[float | str]
    V: NotRequired[float | str]
    atol: NotRequired[float | str]
    rtol: NotRequired[float | str]
    Ttol: NotRequired[float | str]
    condensed: NotRequired[list[EquilCondensed]]
    molefracs: NotRequired[UnityFraction]
    massfracs: NotRequired[UnityFraction]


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
