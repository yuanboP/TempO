# loomworks

Drafting and cloth simulation for multi-shaft floor looms.

A `Draft` carries a threading (which shaft each warp end is heddled on), a
tie-up (which shafts each treadle raises) and a treadling (which treadle is
pressed for each pick). `weave_cloth` renders the cloth: one row per pick,
`True` where the warp end rides above the weft.

    from loomworks import Draft, weave_cloth

    draft = Draft("2/2 twill", (0, 1, 2, 3) * 2,
                  [{t, (t + 1) % 4} for t in range(4)], (0, 1, 2, 3))
    for row in weave_cloth(draft):
        print("".join("#" if up else "." for up in row))

Run the tests with `python3 -m unittest discover`.
