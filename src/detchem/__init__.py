"""py-detchem: run and analyse DETCHEM simulations from Python.

Public API is imported from submodules, for example::

    from detchem.channel import Channel
    from detchem.batch import Batch
    from detchem.equil import Equil
    from detchem.utils import run_multiple
    from detchem.config import link_binaries
"""

from detchem.config import link_binaries

__all__ = ["link_binaries"]
