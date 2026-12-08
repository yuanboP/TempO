"""Shared assemblies for the test suite."""

from liftplan.crates import Crate


def sample_assembly():
    """A skid holding two sub-crates, one of which holds a third."""
    root = Crate("skid-a", tare_kg=40.0)
    root.pack("dunnage", 10.0)

    motor = root.stow(Crate("motor-box", tare_kg=60.0))
    motor.pack("stator", 220.0)
    motor.pack("rotor", 120.0)

    spares = root.stow(Crate("spares", tare_kg=25.0))
    spares.pack("seals", 5.0)

    tools = spares.stow(Crate("tool-tray", tare_kg=8.0))
    tools.pack("wrenches", 12.0)
    return root
