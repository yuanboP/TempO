"""Ringing-office toolkit for a bird observatory.

The observatory keeps its own record of every encounter (a bird caught,
ringed, re-trapped or found) and lodges those records with the national
ringing registry over a :class:`~aviary.link.RegistryLink`.
"""

from .link import Consignment, LinkError, RegistryLink
from .schemes import SPECIES, SchemeError, check_entry
from .station import Station

__all__ = [
    "Consignment",
    "LinkError",
    "RegistryLink",
    "SPECIES",
    "SchemeError",
    "check_entry",
    "Station",
]

__version__ = "3.4.1"
