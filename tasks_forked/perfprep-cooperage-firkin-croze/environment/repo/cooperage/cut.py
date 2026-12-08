from cooperage.jig import dress_jig


def groove_depth(stave_thickness):
    depth = stave_thickness - 2
    if depth < 1:
        return 1
    return depth


def cut_croze(cask, chime_inset):
    """Cut a croze for any cask and chime inset, including sizes with no bench method."""
    jig = dress_jig(cask.bilge, chime_inset)
    jig.set_depth(groove_depth(cask.stave_thickness))
    return jig.cut(cask)
