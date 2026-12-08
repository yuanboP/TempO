from cooperage.cut import groove_depth


def recroze_after_scorch(cooperage, cask, chime_inset):
    """Recut a scorched croze on an already-raised cask."""
    jig = cooperage.rack.take(cask.bilge)
    try:
        jig.set_chime(chime_inset)
        jig.set_depth(groove_depth(cask.stave_thickness))
        return jig.cut(cask)
    finally:
        cooperage.rack.give(jig)
