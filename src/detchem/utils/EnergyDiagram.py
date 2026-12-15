from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass
from fractions import Fraction
from typing import List, Tuple, Literal

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from matplotlib.figure import Figure

from detchem.SpeciesDatabase.SpeciesDatabase import (
    SpeciesDatabase,
)

DEFAULT_TEMPERATURE = 298.15
EV_PER_J_MOL = 96485.33212

BAR_WIDTH = 0.2
TS_WIDTH = 0.2
COLUMN_GAP = 0.2

FONTSIZE = 12
FONTSIZE_STATES = 12
FONTSIZE_TS = 10


@dataclass
class TransitionState:
    name: str
    label: str
    transitionState: str


@dataclass
class SpeciesState:
    name: str
    species: dict[str, float | int]


EnergyState = TransitionState | SpeciesState
EnergyColumns = List[List[EnergyState]]
Connection = Tuple[str, str]
Connections = List[Connection]
MechanismEntry = (
    tuple[SpeciesDatabase, SurfaceMechanism]
    | tuple[SpeciesDatabase, SurfaceMechanism, str]
)


def _format_species_math(name: str) -> str:
    parts = re.split(r"(\d+)", name)
    return "".join(
        rf"_{{{part}}}" if part.isdigit() else rf"\mathrm{{{part}}}"
        for part in parts
        if part
    )


def _format_stoich_label(inventory: dict[str, float | int]) -> str:
    parts = []
    for spec, count in inventory.items():
        frac = Fraction(count).limit_denominator()
        species = _format_species_math(spec)
        if frac == 1:
            parts.append(species)
        elif frac.denominator == 1:
            parts.append(rf"{frac.numerator}{species}")
        else:
            parts.append(rf"\frac{{{frac.numerator}}}{{{frac.denominator}}}{species}")
    return "$" + "+".join(parts) + "$"


def _stoich_without_site(
    stoich: dict[str, float | int],
    surface_site: str,
) -> dict[str, float]:
    return {spec: abs(float(coeff)) for spec, coeff in stoich.items() if spec != surface_site}


def _missing_stoich_species(
    inventory: dict[str, float | int],
    required: dict[str, float],
) -> list[str]:
    missing = []
    for spec, nu in required.items():
        amount = float(inventory.get(spec, 0.0))
        if nu > 0.0 and amount <= 0.0:
            missing.append(spec)
    return missing


def _coverage_legend(theta: dict[str, float], spec_db: SpeciesDatabase) -> str:
    if not theta or (theta.get(spec_db.surface_site, 0.0) == 1.0):
        return "zero coverage limit"

    return ", ".join(
        rf"${value:g}\;\mathrm{{ML}}\;{_format_species_math(name)}$"
        for name, value in theta.items()
    )


def _normalize_mechanism_entry(
    entry: MechanismEntry,
) -> tuple[SpeciesDatabase, SurfaceMechanism, str | None]:
    if len(entry) == 2:
        return entry[0], entry[1], None
    if len(entry) == 3:
        return entry[0], entry[1], entry[2]
    raise ValueError(
        "Each mechanisms entry must be (spec_db, mech_db) or (spec_db, mech_db, label)."
    )


def _resolve_mechanisms(
    spec_db: SpeciesDatabase | None,
    mech_db: SurfaceMechanism | None,
    mechanisms: list[MechanismEntry] | None,
) -> list[tuple[SpeciesDatabase, SurfaceMechanism, str | None]]:
    if mechanisms is not None and (spec_db is not None or mech_db is not None):
        raise ValueError("Pass either spec_db/mech_db or mechanisms, not both.")
    if mechanisms is None:
        if spec_db is None or mech_db is None:
            raise ValueError("Provide spec_db and mech_db, or a non-empty mechanisms list.")
        return [(spec_db, mech_db, None)]
    if not mechanisms:
        raise ValueError("mechanisms must contain at least one entry.")
    return [_normalize_mechanism_entry(entry) for entry in mechanisms]


def _validate_ts_topology(
    nodes: dict[str, dict],
    incoming: dict[str, list[str]],
    outgoing: dict[str, list[str]],
    spec_db: SpeciesDatabase,
    mech_db: SurfaceMechanism,
) -> None:
    for name, node in nodes.items():
        if not isinstance(node["state"], TransitionState):
            continue
        preds = incoming[name]
        if len(preds) == 0:
            raise ValueError(
                f"Transition state '{name}' has no incoming connection; "
                "TS energy is predecessor energy plus the reaction barrier."
            )
        if len(preds) > 1:
            raise ValueError(
                f"Transition state '{name}' has multiple incoming connections "
                f"({preds}); predecessor energy is ambiguous."
            )

        rxn = mech_db.get_reaction_from_equation(node["state"].transitionState)
        reactants = _stoich_without_site(rxn.reactants(), spec_db.surface_site)
        products = _stoich_without_site(rxn.products(), spec_db.surface_site)
        neighbor_checks = (
            (incoming[name], reactants, "reactants"),
            (outgoing[name], products, "products"),
        )
        for neighbor_names, required, side in neighbor_checks:
            for neighbor_name in neighbor_names:
                neighbor = nodes[neighbor_name]["state"]
                if not isinstance(neighbor, SpeciesState):
                    continue
                missing = _missing_stoich_species(neighbor.species, required)
                if missing:
                    raise ValueError(
                        f"Transition state '{name}' is connected to SpeciesState '{neighbor_name}' "
                        f"which does not contain the reaction {side} {missing} "
                        f"(required {side}: {sorted(required)}). "
                        "The TS equation may be the reverse of the diagram direction."
                    )


def _species_energy(
    state: SpeciesState,
    theta: dict[str, float],
    spec_db: SpeciesDatabase,
    T: float,
    delta_H: bool,
) -> float:
    energy = 0.0
    for spec_name, coeff in state.species.items():
        spec = spec_db.get_species(spec_name)
        energy += coeff * (spec.get_hf(T) if delta_H else spec.get_gf(T))
        for influencer, epsilon in spec.coverage_dep_hf.items():
            energy += coeff * epsilon * theta.get(influencer, 0.0)
    return float(energy)


def _compute_zero_j(
    columns: EnergyColumns,
    incoming: dict[str, list[str]],
    spec_db: SpeciesDatabase,
    mech_db: SurfaceMechanism,
    T: float,
    delta_H: bool,
) -> dict[str, float]:
    zero_j: dict[str, float] = {}
    for column in columns:
        species_first = sorted(column, key=lambda s: 0 if isinstance(s, SpeciesState) else 1)
        for state in species_first:
            if isinstance(state, SpeciesState):
                zero_j[state.name] = _species_energy(state, {}, spec_db, T, delta_H)
                continue
            pred_name = incoming[state.name][0]
            if pred_name not in zero_j:
                raise ValueError(
                    f"Predecessor '{pred_name}' of transition state '{state.name}' "
                    "has no energy yet; incoming edges must come from earlier columns."
                )
            rxn = mech_db.get_reaction_from_equation(state.transitionState)
            barrier = (
                rxn.get_activation_enthalpy()
                if delta_H
                else rxn.get_activation_gibbs_energy(T)
            )
            zero_j[state.name] = zero_j[pred_name] + float(barrier)
    return zero_j


def energy_diagram(
    columns: EnergyColumns,
    connections: Connections,
    spec_db: SpeciesDatabase | None = None,
    mech_db: SurfaceMechanism | None = None,
    T: float = DEFAULT_TEMPERATURE,
    delta_H: bool = False,
    normalize_to: str | None = None,
    unit: Literal["kJ/mol", "eV"] = "kJ/mol",
    coverages: List[dict[str, float]] | None = None,
    title: str | None = None,
    show_energy_labels: bool = True,
    mechanisms: list[MechanismEntry] | None = None,
) -> Figure:
    """
    Generate an energy diagram for a given set of states and connections.

    Parameters:
    - columns: List of columns; each column is a list of SpeciesState and/or TransitionState
      that share the same x position.
    - connections: List of (from_name, to_name) edges between named states.
    - spec_db: SpeciesDatabase for a single-mechanism plot. Mutually exclusive with
      ``mechanisms``.
    - mech_db: SurfaceMechanism for a single-mechanism plot. Mutually exclusive with
      ``mechanisms``.
    - T: Temperature in Kelvin.
    - delta_H: If True, plot enthalpies; otherwise Gibbs energies.
    - normalize_to: State name to shift to zero using its θ=0 energy from the first
      mechanism. Defaults to the first state in column 0. The same absolute offset is
      applied to every mechanism overlay.
    - unit: Display unit, 'kJ/mol' or 'eV'.
    - title: Figure title.
    - coverages: Optional list of coverage dictionaries. One overlay per entry when a
      single mechanism is used. SpeciesStates include n_i Σ_j ε_{ij} θ_j; TransitionStates
      stay at θ=0. The first entry is a solid line; later entries are dashed and colored.
      None or empty means a single θ=0 overlay. Cannot combine multiple coverages with
      multiple mechanisms.
    - mechanisms: Optional list of ``(spec_db, mech_db)`` or ``(spec_db, mech_db, label)``
      entries that share ``columns`` / ``connections``. Overlays use identical x positions
      (no horizontal offset). First entry is solid; later entries are dashed/colored and
      include transition-state bars. Mutually exclusive with ``spec_db`` / ``mech_db``.

    Returns:
    - A matplotlib Figure with the energy diagram.
    """
    if not columns:
        raise ValueError("columns must contain at least one column.")
    if unit not in ("kJ/mol", "eV"):
        raise ValueError(f"Unsupported unit '{unit}'. Use 'kJ/mol' or 'eV'.")

    mech_list = _resolve_mechanisms(spec_db, mech_db, mechanisms)
    theta_list = coverages if coverages else [{}]
    multi_mechanism = len(mech_list) > 1
    multi_coverage = len(theta_list) > 1
    if multi_mechanism and multi_coverage:
        raise ValueError(
            "Cannot combine multiple mechanisms with multiple coverages. "
            "Use either one mechanism with several coverages, or several mechanisms "
            "with a single coverage."
        )

    nodes: dict[str, dict] = {}
    incoming: dict[str, list[str]] = {}
    outgoing: dict[str, list[str]] = {}
    for col_idx, column in enumerate(columns):
        n_stack = len(column)
        for stack_idx, state in enumerate(column):
            if state.name in nodes:
                raise ValueError(f"Duplicate state name '{state.name}'.")
            x_left = col_idx * (BAR_WIDTH + COLUMN_GAP)
            if isinstance(state, TransitionState):
                pad = (BAR_WIDTH - TS_WIDTH) / 2.0
                x_start, x_end = x_left + pad, x_left + pad + TS_WIDTH
            else:
                x_start, x_end = x_left, x_left + BAR_WIDTH
            if n_stack > 1:
                dx = (stack_idx - (n_stack - 1) / 2.0) * (BAR_WIDTH * 0.35)
                x_start += dx
                x_end += dx
            nodes[state.name] = {
                "state": state,
                "col": col_idx,
                "x_start": x_start,
                "x_end": x_end,
            }
            incoming[state.name] = []
            outgoing[state.name] = []

    for source_name, target_name in connections:
        if source_name not in nodes:
            raise ValueError(f"Connection source '{source_name}' is not a defined state.")
        if target_name not in nodes:
            raise ValueError(f"Connection target '{target_name}' is not a defined state.")
        source_col = nodes[source_name]["col"]
        target_col = nodes[target_name]["col"]
        if source_col >= target_col:
            raise ValueError(
                f"Connection '{source_name}' -> '{target_name}' must go from an earlier column "
                f"to a later column (got {source_col} -> {target_col})."
            )
        incoming[target_name].append(source_name)
        outgoing[source_name].append(target_name)

    if normalize_to is None:
        if not columns[0]:
            raise ValueError("The first column must contain at least one state.")
        normalize_to = columns[0][0].name

    scale = EV_PER_J_MOL if unit == "eV" else 1000.0
    overlay_y: list[dict[str, float]] = []
    overlay_meta: list[dict] = []
    offset: float | None = None

    for mech_idx, (mech_spec_db, mech_mech_db, mech_label) in enumerate(mech_list):
        _validate_ts_topology(nodes, incoming, outgoing, mech_spec_db, mech_mech_db)
        zero_j = _compute_zero_j(
            columns, incoming, mech_spec_db, mech_mech_db, T, delta_H
        )
        if normalize_to not in zero_j:
            raise ValueError(f"normalize_to state '{normalize_to}' is not a defined state.")
        if offset is None:
            offset = zero_j[normalize_to]

        for theta in theta_list:
            y_by_name: dict[str, float] = {}
            for name, node in nodes.items():
                state = node["state"]
                if isinstance(state, SpeciesState):
                    energy_j = _species_energy(state, theta, mech_spec_db, T, delta_H)
                else:
                    energy_j = zero_j[name]
                y_by_name[name] = (energy_j - offset) / scale
            overlay_y.append(y_by_name)
            if multi_mechanism:
                legend = mech_label or f"mechanism {mech_idx + 1}"
            else:
                legend = _coverage_legend(theta, mech_spec_db)
            overlay_meta.append(
                {
                    "legend": legend,
                    # coverage overlays: only the first theta draws TS bars
                    # mechanism overlays: every mechanism draws TS (barriers differ)
                    "skip_ts_if_not_first": not multi_mechanism,
                }
            )

    n_cols = len(columns)
    fig, ax = plt.subplots()
    y_values = [y for overlay in overlay_y for y in overlay.values()]
    energy_span = max(y_values) - min(y_values)
    y_offset = (energy_span * 0.04) if energy_span > 0 else 0.5

    t = np.linspace(0.0, 1.0, 60)
    omt = 1.0 - t
    cmap = plt.colormaps["tab10"]

    for i, (y_by_name, meta) in enumerate(zip(overlay_y, overlay_meta)):
        first_overlay = i == 0
        linestyle = "-" if first_overlay else (0, (3, 1, 1, 1))
        overlay_color = "black" if first_overlay else cmap(i - 1)
        legend = meta["legend"]
        labeled = False

        for node in nodes.values():
            state = node["state"]
            is_ts = isinstance(state, TransitionState)
            if is_ts and (not first_overlay) and meta["skip_ts_if_not_first"]:
                continue
            energy = y_by_name[state.name]
            x_start, x_end = node["x_start"], node["x_end"]
            if first_overlay:
                color = "darkred" if is_ts else "black"
            else:
                color = overlay_color
            ax.hlines(
                energy,
                x_start,
                x_end,
                colors=color,
                linewidth=2.5 if is_ts else 3,
                linestyles=linestyle,
                zorder=2,
                label=legend if not labeled else None,
            )
            labeled = True

        for source_name, target_name in connections:
            src, tgt = nodes[source_name], nodes[target_name]
            x0, y0 = src["x_end"], y_by_name[source_name]
            x1, y1 = tgt["x_start"], y_by_name[target_name]
            xm = (x0 + x1) / 2.0
            xs = omt**3 * x0 + 3 * omt**2 * t * xm + 3 * omt * t**2 * xm + t**3 * x1
            ys = omt**3 * y0 + 3 * omt**2 * t * y0 + 3 * omt * t**2 * y1 + t**3 * y1
            ax.plot(
                xs,
                ys,
                color="black" if first_overlay else overlay_color,
                linewidth=2,
                linestyle=linestyle,
                zorder=1,
            )

    for node in nodes.values():
        state = node["state"]
        is_ts = isinstance(state, TransitionState)
        ys = [overlay[state.name] for overlay in overlay_y]
        y_lo, y_hi = min(ys), max(ys)
        others = [
            overlay[other["state"].name]
            for other in nodes.values()
            if other["col"] == node["col"] and other["state"].name != state.name
            for overlay in overlay_y
        ]
        nearest_above = min((y for y in others if y > y_hi), default=None)
        nearest_below = max((y for y in others if y < y_lo), default=None)
        gap_above = (nearest_above - y_hi) if nearest_above is not None else float("inf")
        gap_below = (y_lo - nearest_below) if nearest_below is not None else float("inf")
        if gap_above == gap_below:
            place_above = (y_hi + y_lo) / 2.0 <= (max(y_values) + min(y_values)) / 2.0
        else:
            place_above = gap_above >= gap_below

        x_mid = (node["x_start"] + node["x_end"]) / 2.0
        color = "darkred" if is_ts else "black"
        label = state.label if is_ts else _format_stoich_label(state.species)
        energy_value = overlay_y[0][state.name]

        if show_energy_labels:
            if is_ts:
                ax.text(
                    x_mid,
                    y_hi + (y_offset * 0.3),
                    f"{energy_value:.2f}",
                    ha="center",
                    va="bottom",
                    fontsize=FONTSIZE_TS,
                    color=color,
                )
            else:
                ax.text(
                    x_mid,
                    y_lo - (y_offset * 0.5),
                    f"{energy_value:.2f}",
                    ha="center",
                    va="top",
                    fontsize=FONTSIZE_TS,
                    color=color,
                )

        if place_above:
            pad = y_offset * (2 if is_ts and show_energy_labels else 0.6)
            ax.text(
                x_mid,
                y_hi + pad,
                label,
                ha="center",
                va="bottom",
                rotation=90 if not is_ts else 0,
                fontsize=FONTSIZE_STATES,
                color=color,
            )
        else:
            pad = y_offset * (1.8 if (not is_ts) and show_energy_labels else 0.8)
            ax.text(
                x_mid,
                y_lo - pad,
                label,
                ha="center",
                va="top",
                rotation=90 if not is_ts else 0,
                fontsize=FONTSIZE_STATES,
                color=color,
            )

    x_min = 0.0
    x_max = (n_cols - 1) * (BAR_WIDTH + COLUMN_GAP) + BAR_WIDTH
    if delta_H:
        ax.set_ylabel(rf"$\Delta H^\circ ({T}\,\mathrm{{K}})$ / {unit}", fontsize=FONTSIZE)
    else:
        ax.set_ylabel(rf"$\mu^\circ ({T}\,\mathrm{{K}})$ / {unit}", fontsize=FONTSIZE)
    if title:
        ax.set_title(title, fontsize=FONTSIZE, pad=20)

    ax.yaxis.set_minor_locator(ticker.AutoMinorLocator(n=2))
    ax.tick_params(axis="y", which="major", labelsize=FONTSIZE, length=6, width=1.2, direction="in")
    ax.tick_params(axis="y", which="minor", length=3, width=0.8, direction="in")
    ax.set_xticks([])

    y_padding = (max(y_values) - min(y_values)) * 0.1 if max(y_values) > min(y_values) else 0.5
    ax.set_ylim(min(y_values) - y_padding * 3, max(y_values) + y_padding * 3)
    x_padding = (x_max - x_min) * 0.05
    ax.set_xlim(x_min - x_padding, x_max + x_padding)
    if multi_mechanism or multi_coverage:
        ax.legend(fontsize=FONTSIZE, loc="best", frameon=False)
    fig.tight_layout()
    return fig


if __name__ == "__main__":
    thermdata_string = open("fixtures/energydiagram/thermdata").read()
    mechanism_string = open("fixtures/energydiagram/NOH2mech").read()
    site_density = 2.09e-9  # mol/cm^2

    spec_db = SpeciesDatabase(surface_site="Pd(s)")
    spec_db.init_from_thermdata(thermdata_string)
    mech_db = SurfaceMechanism(species_database=spec_db, surface_site_density=site_density)
    mech_db.init_from_mechanism_file_content(
        mechanism_string, allow_thermodynamic_inconsistencies=True
    )

    no_dissoc = "NO(s)   +Pd(s)   >N(s)    +O(s)               "
    n2o_path = "NO(s)   +N(s)    >N2O(s)  +Pd(s)              "
    no2_path = "NO(s)   +O(s)    >NO2(s)  +Pd(s)              "

    columns: EnergyColumns = [
        [SpeciesState("A", {"NO(s)": 2, "Pd(s)": 1})],
        [TransitionState("TS1", "TS", no_dissoc)],
        [SpeciesState("B", {"NO(s)":1, "N(s)": 1, "O(s)": 1})],
        [
            TransitionState("TS2", "TS", n2o_path),
            TransitionState("TS3", "TS", no2_path),
        ],
        [
            SpeciesState("C", {"N2O(s)": 0.5, "O(s)": 0.5}),
            SpeciesState("D", {"NO2(s)": 0.5, "N(s)": 0.5}),
        ],
    ]

    connections: Connections = [
        ("A", "TS1"),
        ("TS1", "B"),
        ("B", "TS2"),
        ("B", "TS3"),
        ("TS2", "C"),
        ("TS3", "D"),
    ]

    fig = energy_diagram(
        columns=columns,
        connections=connections,
        spec_db=spec_db,
        mech_db=mech_db,
        delta_H=True,
        coverages= [
            {'Pd(s)': 1},
            {'NO(s)': 0.5, 'CO(s)': 0.5},
        ]
    )


    no_ads = "NO      +Pd(s)   >NO(s)                       "
    co_ads = "CO      +Pd(s)   >CO(s)                       "
    o2_ads = "O2      +Pd(s)   +Pd(s)   >O(s)    +O(s)      "

    no_dissoc = "NO(s)   +Pd(s)   >N(s)    +O(s)               "
    co_oxid = "CO(s)   +O(s)    >CO2(s)  +Pd(s)              "

    n_recomb = "N(s)    +N(s)    >N2(s)   +Pd(s)              "
    n2o_to_N2_dissociation = "N2O(s)  +Pd(s)   >N2(s)   +O(s)               "

    n2_des = "N2(s)   >Pd(s)   +N2                          "
    co2_des = "CO2(s)  >Pd(s)   +CO2                         "



    columns_NO: EnergyColumns = [
        [SpeciesState("A1", {"NO": 1, "CO": 1})],
        [SpeciesState("A2", {"CO(s)": 1, "NO": 1})],
        [SpeciesState("A3", {"CO(s)": 1, "NO(s)": 1})],
        [TransitionState("TS3", "", no_dissoc)],
        [SpeciesState("A4", {"CO(s)": 1, "N(s)": 1, "O(s)": 1})],
        [TransitionState("TS4", "", co_oxid)],
        [SpeciesState("A5", {"CO2(s)": 1, "N(s)": 1})],
        [TransitionState("TS5", "", n_recomb)],
        [SpeciesState("A6", {"CO2(s)": 1, "N2(s)": 0.5})],
        [TransitionState("TS6", "", co2_des)],
        [SpeciesState("A7", {"CO2": 1, "N2(s)": 1})],
        [TransitionState("TS7", "", n2_des)],
        [SpeciesState("A8", {"CO2": 1, "N2": 1})],
    ]

    connections_NO: Connections = [
        ("A1", "A2"),
        ("A2", "A3"),
        ("A3", "TS3"),
        ("TS3", "A4"),
        ("A4", "TS4"),
        ("TS4", "A5"),
        ("A5", "TS5"),
        ("TS5", "A6"),
        ("A6", "TS6"),
        ("TS6", "A7"),
        ("A7", "TS7"),
        ("TS7", "A8")
    ]

    fig2 = energy_diagram(
        columns=columns_NO,
        connections=connections_NO,
        spec_db=spec_db,
        mech_db=mech_db,
        T=473.15,
        delta_H=False,
        coverages= [
            {'Pd(s)': 1},
            {'NO(s)': 0.5, 'CO(s)': 0.5},
        ],
        show_energy_labels=True
    )
    fig2.savefig("energy_diagram_NO_CO.png", dpi=300, bbox_inches="tight", transparent=False)


    columns_N2: EnergyColumns = [
        [SpeciesState("A1a", {"N(s)": 2, "O(s)": 1}), SpeciesState("A1b", {"N2O(s)": 1})],
        [TransitionState("TS1", "", n_recomb), TransitionState("TS2", "", n2o_to_N2_dissociation)],
        [SpeciesState("A2", {"N2(s)": 1, "O(s)": 1})],
    ]
    connections_N2 = [
        ("A1a", "TS1"),
        ("A1b", "TS2"),
        ("TS1", "A2"),
        ("TS2", "A2"),
    ]

    fig3 = energy_diagram(
        columns=columns_N2,
        connections=connections_N2,
        spec_db=spec_db,
        mech_db=mech_db,
        T=498.15,
        delta_H=False,
        coverages= [
            {'Pd(s)': 1},
        ],
        show_energy_labels=True
    )

    spec_db_alt = deepcopy(spec_db)
    mech_db_alt = deepcopy(mech_db)
    mech_db_alt.get_reaction_from_equation(n_recomb).kinetics["Ea"] *= 1.25
    mech_db_alt.get_reaction_from_equation(n2o_to_N2_dissociation).kinetics["Ea"] *= 0.75

    fig4 = energy_diagram(
        columns=columns_N2,
        connections=connections_N2,
        mechanisms=[
            (spec_db, mech_db, "base"),
            (spec_db_alt, mech_db_alt, "scaled Ea"),
        ],
        T=498.15,
        delta_H=False,
        show_energy_labels=True,
        title="Multi-mechanism overlay",
    )
    fig4.savefig("energy_diagram_multi_mech.png", dpi=300, bbox_inches="tight", transparent=False)

    plt.show()
