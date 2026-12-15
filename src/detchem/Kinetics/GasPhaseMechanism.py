from typing import List, overload

from detchem.SpeciesDatabase.SpeciesDatabase import SpeciesDatabase


class GasPhaseReactionEntry:
    def __init__(self):
        return

class GasPhaseMechanism:
    def __init__(self, species_database: SpeciesDatabase):
        """
        :param species_database: SpeciesDatabase instance containing all species information
        """
        self.reactions: List[GasPhaseReactionEntry] = []
        self.species_database = species_database

    def init_from_mechanism_file_path(self, mechanism_file_path: str, allow_thermodynamic_inconsistencies: bool = False):
        with open(mechanism_file_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.init_from_mechanism_file_content(
            mechanism_file_content=content,
            allow_thermodynamic_inconsistencies=allow_thermodynamic_inconsistencies,
        )

    def init_from_mechanism_file_content(self, mechanism_file_content: str, allow_thermodynamic_inconsistencies: bool = False):
        lines = mechanism_file_content.splitlines()

