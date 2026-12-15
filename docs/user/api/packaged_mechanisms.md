# Packaged Mechanisms

Technical API reference for loading and listing packaged mechanisms.

## Overview

Packaged mechanisms ship with py-detchem and are loaded by catalog ID via `SurfaceMechanism.list` / `SurfaceMechanism.load`. This page is the technical loading / catalog surface; publications and narrative live under the Utils guide.

## Public API

Use the public `SurfaceMechanism` factory methods (do not import internal catalog helpers):

| Symbol | Role |
| --- | --- |
| `SurfaceMechanism.list()` | Sorted tuple of catalog IDs |
| `SurfaceMechanism.load(name)` | Fully wired mechanism + species database + `metadata` |
| `mech.metadata` | `SurfaceMechanismMetadata` after `load` |
| `mech.as_surface_dict()` | `{surface_name: mech}` for drivers that expect a mapping |

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

ids = SurfaceMechanism.list()
mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
```

### Shipped catalog IDs

| Catalog ID |
| --- |
| `CH4_O2_Pt_1996` |
| `CH4_reforming_Ni_2015` |
| `CH4_reforming_Rh_2013` |
| `CO_Methanation_over_Ni` |
| `H2_O2_Pd_1996` |
| `NH3_Ni_2011` |

Discover the live set with `SurfaceMechanism.list()` (directory-backed; stays in sync with the package).

## Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `load.name` | `str` | *(required)* | Catalog ID of the pack to load. |
| `metadata.id` | `str` | *(from pack)* | Same as the catalog ID. |
| `metadata.surface_name` | `str` | *(from pack)* | Surface label used by drivers / `as_surface_dict`. |
| `metadata.surface_site` | `str` | *(from pack)* | Vacant-site species name in thermdata. |
| `metadata.surface_site_density` | `float` | *(from pack)* | Site density (mol/cm²). |
| `metadata.author` | `str` | *(from pack)* | Citation author string. |
| `metadata.doi` | `str` | *(from pack)* | DOI of the source publication. |

Each pack’s `manifest.toml` supplies the metadata fields above (`surface_name`, `surface_site`, `surface_site_density`, `author`, `doi`) plus optional file-name keys for thermdata / moldata / mechanism content.

## Running

```python
from detchem.Kinetics.SurfaceMechanism import SurfaceMechanism

for name in SurfaceMechanism.list():
    print(name)

mech = SurfaceMechanism.load("CO_Methanation_over_Ni")
spec_db = mech.species_database
print(mech.metadata.doi)
surfaces = mech.as_surface_dict()
```

## Related

- [Packaged Mechanisms](../utils/packaged_mechanisms.md) — catalog narrative and publications
- [SurfaceMechanism](surface_mechanism.md) — full mechanism API
- [SpeciesDatabase](species_database.md)
