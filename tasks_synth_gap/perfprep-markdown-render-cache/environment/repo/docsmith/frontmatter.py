"""Front matter handling for page sources."""


def split(source):
    """Split leading front matter from a page; returns (meta, body)."""
    if not source.startswith("---\n"):
        return {}, source
    end = source.find("\n---\n", 4)
    if end < 0:
        return {}, source
    meta = {}
    for line in source[4:end].splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta, source[end + 5:]
