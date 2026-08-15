
"""The format pipeline."""


def to_formats(service, upload, formats):
    """Decode once and emit one raster per format."""
    with service.session() as decoder:
        raster = decoder.decode(upload)
        return {name: decoder.scale(raster, size) for name, size in formats}


def preview(service, upload):
    """The one preview size the pipeline emits."""
    return to_formats(service, upload, [("preview", 320)])["preview"]
