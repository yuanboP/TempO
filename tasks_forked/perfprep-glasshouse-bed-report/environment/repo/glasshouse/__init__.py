"""Control software for a heated glasshouse range.

Beds are watered through valve manifolds. Each manifold speaks a framed
protocol over its own address and has to be calibrated before it will accept
traffic.
"""

__all__ = ["controller", "estate", "link", "manifolds", "pool", "readings", "schedules"]

__version__ = "2.6.1"
