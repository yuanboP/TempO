
"""How blobs are held on disk."""


def pack(data):
    """Run-length pack a blob."""
    out = bytearray()
    i = 0
    while i < len(data):
        byte = data[i]
        run = 1
        while i + run < len(data) and data[i + run] == byte and run < 255:
            run += 1
        out.append(run)
        out.append(byte)
        i += run
    return bytes(out)


def unpack(packed):
    """Undo pack()."""
    out = bytearray()
    for i in range(0, len(packed), 2):
        out.extend([packed[i + 1]] * packed[i])
    return bytes(out)
