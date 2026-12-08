## Trip readout for a recorded pass

Every frame in a pass carries a *trip* field in its header. When a channel crosses
its alarm threshold downhole the sonde stamps that channel's reference into the
field; on quiet frames the field is blank. Which reference gets stamped depends on
the firmware build running on the tool, so it is sometimes the channel's name and
sometimes the four-character sonde code for the same channel.

Add `trip_readout(layout, frames)` to `sonde/decode.py`.

* Return a list of `(depth, channel_name, value)` tuples -- one per frame whose
  trip field is non-blank, in frame order.
* `channel_name` is the channel's name, even on frames that stamped the code.
* `value` is that channel's reading in that frame, calibrated exactly as
  `decode_frame` reports it.
* A trip field naming nothing in the layout raises `KeyError`.
