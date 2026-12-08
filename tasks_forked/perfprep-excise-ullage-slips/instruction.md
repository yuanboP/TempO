Add `ullage_slips(bond)` to `excise/slips.py`.

A bonded vault issues one ullage slip per cask on a sealed bond, in the
same order the casks stand on the bond. Each slip carries that cask's
mark, spirit, and litres, and carries the dip mark of the bond the cask
is sealed under so a warehouseman can refuse a slip written against
another vault quarter.

Keep `UllageSlip` and `slip_for_loose_cask` as they are. Existing tests
must keep passing.
