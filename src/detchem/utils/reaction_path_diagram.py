import graphviz
import numpy as np
from scipy.sparse import coo_matrix, dok_matrix, triu

from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism
from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase

def reaction_path_diagram(
    element: str,
    rates: dict[str, float | int],
    spec_db: SpeciesDatabase,
    mech_db: SurfaceMechanism,
    threshold: float | None = 1e-3,
    scale: float | None = None,
) -> graphviz.Digraph:
    """Build an element-flux reaction path diagram.

    Rates are treated as non-negative one-way rates of progress. Forward and reverse
    directions should be supplied as separate equation keys when both matter.

    Displayed edge labels are net element fluxes divided by ``scale``. When ``scale``
    is None or <= 0, the maximum |net flux| is used (largest edge label = 1).
    ``threshold`` is a fraction of that scale; edges below it are dropped.

    Returns a ``graphviz.Digraph``. Callers control display and export, e.g.
    notebook cell output, ``dot.render(...)``, or ``dot.view()``.
    """
    element_containing_species = {
        spec_name: spec
        for spec_name, spec in spec_db.species.items()
        if spec.elements.get(element, 0) > 0
    }
    num_species = len(element_containing_species)
    species_to_index = {spec: idx for idx, spec in enumerate(element_containing_species.keys())}
    index_to_species = {idx: spec for spec, idx in species_to_index.items()}

    # 1. One-way element fluxes between species (Cantera reactant→product pairing)
    connections = dok_matrix((num_species, num_species), dtype=np.float64)

    for rxn_equation, rate in rates.items():
        omega = abs(float(rate))
        if omega == 0.0:
            continue

        rxn = mech_db.get_reaction_from_equation(rxn_equation)
        reactants_stoich = rxn.reactants()  # negative stoich
        products_stoich = rxn.products()  # positive stoich

        product_atoms: list[tuple[str, float]] = []
        n_product = 0.0
        for p_spec, p_stoich in products_stoich.items():
            n_element = spec_db.get_species(p_spec).elements.get(element, 0)
            if n_element == 0:
                continue
            contrib = float(n_element) * abs(float(p_stoich))
            n_product += contrib
            product_atoms.append((p_spec, contrib))
        if n_product <= 0.0:
            continue

        for r_spec, r_stoich in reactants_stoich.items():
            n_element = spec_db.get_species(r_spec).elements.get(element, 0)
            if n_element == 0:
                continue
            atoms_from_reactant = float(n_element) * abs(float(r_stoich))
            r_idx = species_to_index[r_spec]
            for p_spec, contrib in product_atoms:
                if r_spec == p_spec:
                    continue
                p_idx = species_to_index[p_spec]
                connections[r_idx, p_idx] += omega * atoms_from_reactant * contrib / n_product

    # 2. Net fluxes (upper triangle; sign encodes direction)
    gross_csr = connections.tocsr()
    net_fluxes = triu(gross_csr - gross_csr.T, k=1).tocoo()

    if net_fluxes.nnz == 0:
        raise ValueError(f"No net {element} fluxes found for the given rates.")

    # 3. Scale: max |net flux| unless an explicit positive scale is given
    max_net = float(np.max(np.abs(net_fluxes.data)))

    if scale is None or scale <= 0.0:
        flux_scale = max_net
    else:
        flux_scale = float(scale)

    # 4. Drop edges below relative threshold
    if threshold is not None:
        keep = np.abs(net_fluxes.data) / flux_scale >= threshold
        net_fluxes = coo_matrix(
            (net_fluxes.data[keep], (net_fluxes.row[keep], net_fluxes.col[keep])),
            shape=net_fluxes.shape,
        )

    if net_fluxes.nnz == 0:
        raise ValueError(
            f"All net {element} fluxes were below the relative threshold {threshold}."
        )

    # 5. Graphviz diagram with scaled labels (largest edge = 1 when scale is auto)
    relevant_species_indexes = set(net_fluxes.row).union(set(net_fluxes.col))
    dot = graphviz.Digraph(
        "reaction_path_diagram",
        comment="Reaction Path Diagram",
        format="png",
    )
    dot.attr('edge', fontname='Helvetica')
    dot.attr('node', fontname='Helvetica')

    for idx in relevant_species_indexes:
        dot.node(str(idx), index_to_species[idx])

    for i, j, flux in zip(net_fluxes.row, net_fluxes.col, net_fluxes.data):
        scaled = abs(float(flux)) / flux_scale
        src, dst = (str(i), str(j)) if flux > 0 else (str(j), str(i))
        penwidth = max(scaled, 0.05) * 10.0
        dot.edge(
            src,
            dst,
            label=f" {scaled:.3g}",
            penwidth=str(penwidth),
            color="blue",
        )

    return dot


# if __name__ == "__main__":
#     from pathlib import Path
#
#     fixture_dir = Path(__file__).resolve().parent / "fixtures" / "reaction_path_diagram"
#     thermdata_string = (fixture_dir / "thermdata").read_text()
#     spec_db = SpeciesDatabase(surface_site="Pd(s)")
#     spec_db.init_from_thermdata(thermdata_string)
#
#     mechanism_string = (fixture_dir / "NOH2mech").read_text()
#     mech_db = SurfaceReactionMechanismDatabase(
#         species_database=spec_db, surface_site_density=2.0e-9
#     )
#     mech_db.init_from_mechanism_file_content(mechanism_string, allow_thermodynamic_inconsistencies=True)
#
#     rate_file = open('fixtures/reaction_path_diagram/rates.txt', 'r').read()
#     integrated_rates = integrate_channel_rates(
#         rate_file, Fcatgeo=20.2091, radius=6.219626e-04, mech_db=mech_db
#     )
#
#     # Smoke rates (mol/s-scale placeholders): net N path NO(s)→N(s)/N2O(s)→N2(s)
#     reaction_path_diagram(
#         element="N",
#         rates=integrated_rates,
#         spec_db=spec_db,
#         mech_db=mech_db,
#     )
