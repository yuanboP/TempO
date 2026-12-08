# Veil pin guide

Add `pin_veil_guide(style_name, size_cm)` to `millinery.atelier` and export it from that module.

The function returns a `VeilGuide` with three fields:

- `style` — the style name that was passed in
- `size_cm` — the crown size that was passed in
- `pins` — a list of `(angle_deg, height_cm)` pairs around the crown

Read pin count and drop from `VEIL_ROWS` in `millinery.styles`:

| style    | pins | drop from the tip |
|----------|------|-------------------|
| mourning | 8    | 1.5 cm            |
| garden   | 6    | 2.0 cm            |
| riding   | 10   | 1.0 cm            |

`height_cm` is that style's `crown_height_cm` minus the drop.
`angle_deg` values are equally spaced on `[0, 360)`, starting at `0` and stepping clockwise by `360 / count`.

Unknown style names raise `ValueError`. A `size_cm` outside the range the workroom will turn a last for raises `ValueError`.

After `pin_veil_guide` returns, a later `block_crown` or `set_brim` on the same size must report no leftover pins or chalk from the veil job. The `pins` list on the returned guide must still hold its positions after those later jobs. The style catalogue must be unchanged.
