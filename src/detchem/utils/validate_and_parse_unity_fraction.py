import math
from detchem.custom_types import UnityFraction, NumericalUnityFraction


def validate_and_parse_unity_fraction(fractions: UnityFraction) -> NumericalUnityFraction:
    """
    Helper function to validate if mass_fractions, mole_fractions or surface_coverages sum to unity
    and if all values are between 0 and 1.
    :param fractions:
    :return: A dictionary of parsed numerical fractions.
    """
    total_fraction = 0.0
    parsed_fractions: NumericalUnityFraction = {}
    filler_species: str | None = None

    for spec, fraction in fractions.items():
        if isinstance(fraction, str):
            if fraction.strip() == "*":
                if filler_species is not None:
                    raise ValueError("Only one filler species ('*') is allowed.")
                filler_species = spec
                continue
            else:
                # Try to convert string to numerical
                try:
                    val = float(fraction)
                except ValueError:
                    raise ValueError(f"Cannot parse fraction '{fraction}' for species '{spec}' to float.")
        else:
            # Handle float/int
            val = float(fraction)

        # Validate bounds
        if not (-1e-8 <= val <= (1.0 + 1e-8)):
            raise ValueError(f"Fraction for '{spec}' is {val}, but must be between 0 and 1.")

        parsed_fractions[spec] = val
        total_fraction += val

    # Calculate filler species remainder if one was specified
    if filler_species is not None:
        filler_val = 1.0 - total_fraction
        if filler_val < 0.0 and not math.isclose(filler_val, 0.0, abs_tol=1e-9):
            raise ValueError(f"Total fraction before filler is {total_fraction}, which exceeds 1.0.")

        # Snap very tiny negative floats to 0 due to floating point inaccuracies
        filler_val = max(0.0, filler_val)
        parsed_fractions[filler_species] = filler_val
        total_fraction += filler_val

    # Validate final sum
    if math.isclose(total_fraction, 1.0, rel_tol=1e-6):
        return parsed_fractions
    else:
        raise ValueError(f"Total fraction {total_fraction} does not sum to 1. Check input fractions.")
