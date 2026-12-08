import base64
import io
import os

TARGET = os.path.join("coreflow", "screening.py")

ADDITION = base64.b64decode("CgpkZWYgZmxhZ19iZWxvd19jdXRvZmYoc2FtcGxlX3NldCwgY3V0b2Zmcyk6CiAgICAiIiJPbmUgZmluZGluZyBwZXIgc2FtcGxlIGxvZ2dlZCBiZWxvdyBpdHMgc3RyYXR1bSdzIGdyYWRlIGN1dG9mZi4iIiIKICAgIGZpbmRpbmdzID0gW10KICAgIGZvciBzYW1wbGUgaW4gc2FtcGxlX3NldC5zYW1wbGVzOgogICAgICAgIHN0cmF0dW0gPSBzYW1wbGVfc2V0LnN0cmF0dW1fYXQoc2FtcGxlLmRlcHRoKQogICAgICAgIGlmIHN0cmF0dW0gaW4gY3V0b2ZmcyBhbmQgc2FtcGxlLmdyYWRlIDwgY3V0b2Zmc1tzdHJhdHVtXToKICAgICAgICAgICAgZmluZGluZ3MuYXBwZW5kKAogICAgICAgICAgICAgICAgRmluZGluZygKICAgICAgICAgICAgICAgICAgICBzYW1wbGUuc2FtcGxlX2lkLAogICAgICAgICAgICAgICAgICAgIHN0cmF0dW0sCiAgICAgICAgICAgICAgICAgICAgc2FtcGxlLmdyYWRlLAogICAgICAgICAgICAgICAgICAgIHJvdW5kKGN1dG9mZnNbc3RyYXR1bV0gLSBzYW1wbGUuZ3JhZGUsIDYpLAogICAgICAgICAgICAgICAgKQogICAgICAgICAgICApCiAgICByZXR1cm4gZmluZGluZ3MK").decode("utf-8")

with io.open(TARGET, encoding="utf-8") as handle:
    source = handle.read()

if "def flag_below_cutoff" not in source:
    source = source.rstrip("\n") + "\n" + ADDITION

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(source)

print("patched " + TARGET)
