# DETCHEM fundamentals (concepts)

Manual Chapter 2 — **physics and numerics**, not input syntax. Use this when interpreting mechanism files, thermdata, or washcoat options. Input grammar is in the other [_shared](./README.md) pages.

## Species and phases

- **Species** have concentration **c**; gas species have molar mass **M**.
- **Gas phase** Sg: mole fractions **Xᵢ**, mass fractions **Yᵢ**, ideal gas **ρ = p M̄ / (R T)**.
- **Third bodies M**: effective **c_M = Σ α_M,i c_i**; collision efficiencies α (manual §2.1.3).
- **Surface species** Ss: coverages **θᵢ = cᵢ σᵢ / Γ** with site density **Γ**; **Σ θᵢ = 1** per surface type; empty sites are a species.

## Thermochemistry (links to thermdata)

- Enthalpy-centric for near-isobaric systems; **cp** from NASA **Cp/R** polynomial (eq. 2.13); **H°** and **S°** from integration (eq. 2.16–2.17).
- **moldata** supplies Lennard-Jones **σ, ε** and related data for **Chapman–Enskog** transport (diffusion, viscosity, conductivity) in §2.1.2.

## Reaction kinetics

- Stoichiometry **νᵢ**; rates **dcᵢ/dt = νᵢ k Π c^ν̃** with modified Arrhenius **k = A T^β exp(−E_a/(RT))** (eq. 2.55).
- **Elementary** reactions: orders match stoichiometry; **K_c = k_f / k_r** at equilibrium.
- **Gas** Rg; **surface** R_s with optional coverage factor **f_k({θ})** (eq. 2.73–2.74) and **sticking** forms (eq. 2.75–2.77).
- **Fall-off**: Lindemann **k_0, k_∞**, reduced pressure **p_r**, blending **F**; **Troe** and **SRI** forms (§2.2.3); **log-p interpolation** (eq. 2.71) for tabulated rates.

## Washcoat (links to surface-models.md)

- **Detailed model**: solve **∂j/∂r − γ ṡ = 0** with effective diffusion **D_eff** (slab/cylinder/sphere; §2.3.2).
- **Effectiveness factor η**: ratio of diffusion-limited to intrinsic rate; slab **η = tanh(φ)/φ** with Thiele modulus **φ** (§2.3.3).
- **D_eff** models: Knudsen, molecular, mixed, random pore (§2.3.4).

For file formats and tags, see [data-files.md](./data-files.md), [species-and-mechanism.md](./species-and-mechanism.md), and [surface-models.md](./surface-models.md).
