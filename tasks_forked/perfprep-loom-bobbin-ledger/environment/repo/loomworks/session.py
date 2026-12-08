"""A dressing-floor session: the warps in work and their shade index."""

from typing import Dict, List

from .models import Warp
from .shade import ShadeIndex


class MillSession:
    """Everything one shift on the dressing floor works against."""

    def __init__(self) -> None:
        self._warps: Dict[str, Warp] = {}
        self._shades = ShadeIndex()

    def admit(self, warp: Warp) -> Warp:
        self._warps[warp.name] = warp
        self._shades.forget(warp.name)
        return warp

    def warp(self, name: str) -> Warp:
        try:
            return self._warps[name]
        except KeyError:
            raise KeyError("no warp %r on this floor" % name)

    def warps(self) -> List[Warp]:
        return [self._warps[name] for name in sorted(self._warps)]

    def shade_key(self, warp: Warp) -> str:
        return self._shades.key(warp)

    def redress(self, warp: Warp) -> Warp:
        """Re-admit a warp whose strands were changed in place."""
        self._shades.forget(warp.name)
        self._warps[warp.name] = warp
        return warp
