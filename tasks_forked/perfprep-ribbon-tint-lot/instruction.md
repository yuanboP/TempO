Add `tint_ribbon(liquor, fibre, metres)` to `dyehouse.vats`.

The function dyes a measured length of ribbon in the given liquor and
returns a `RibbonLot`. The lot's `fibre` and `metres` must match the
arguments. The lot's `shade` must be the shade that
`sample_swatch(liquor, fibre)` reports for the same liquor and fibre.
The lot's `liquor_key` must equal `liquor.key()`.

`metres` must be a positive number. Raise `ValueError` when it is not.

Callers tint one lot or several lots, including several lots from the
same liquor and lots from different liquors.

Import it as:

    from dyehouse.recipes import INDIGO
    from dyehouse.vats import tint_ribbon

    lot = tint_ribbon(INDIGO, "silk", 12.0)
