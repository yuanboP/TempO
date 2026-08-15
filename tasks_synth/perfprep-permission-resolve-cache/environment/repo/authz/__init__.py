
"""A role-based authorisation layer."""

from .roles import RoleGraph, UnknownRole, permissions_of

__all__ = ["RoleGraph", "UnknownRole", "permissions_of"]
