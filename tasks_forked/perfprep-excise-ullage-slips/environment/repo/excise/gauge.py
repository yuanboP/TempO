"""Fold a company of casks into a dip mark."""

import hashlib


def dip_seal(casks):
    """Walk each cask and fold its gauge fields into a dip mark."""
    chunks = []
    for cask in casks:
        chunks.append(cask.mark)
        chunks.append(cask.spirit)
        chunks.append(str(cask.strength))
        chunks.append("%.3f" % cask.litres)
        chunks.append(str(cask.floor))
        chunks.append(cask.stack)
        chunks.append(cask.stave_brand)
        chunks.append(cask.head_paint)
        chunks.append(cask.bung_seal)
        for ch in cask.bung_seal:
            chunks.append("%02x" % ord(ch))
    material = "/".join(chunks)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()
