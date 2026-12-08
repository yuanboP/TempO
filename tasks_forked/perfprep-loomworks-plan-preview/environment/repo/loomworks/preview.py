"""Read-only views of what a plan would do to a frame."""

from . import registry


def describe_spec(frame, spec):
    """Return a one-line description of ``spec`` against ``frame``."""
    strand = registry.strand_for(frame, spec.handle)
    handle = registry.normalize_handle(spec.handle)
    if strand is None:
        return "%s: unmounted" % handle
    return "%s: mounted at %d, tension %d" % (handle, strand.position, strand.tension)
