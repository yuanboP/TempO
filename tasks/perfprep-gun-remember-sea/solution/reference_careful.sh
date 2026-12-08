#!/bin/sh
set -eu
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
"$SCRIPT_DIR/reference_naive.sh"
python3 - <<'PY'
from pathlib import Path
import base64, gzip
path = Path('sea.js')
source = path.read_text()
start = source.index("  if(typeof CryptoJS")
end = source.index("\n  function buildRemember", start)
provider = gzip.decompress(base64.b64decode('H4sIAAAAAAACA61WTW/aQBC991dsT15LxEqipqpAPRBCWzVqg0o/DhGHtT3AJsa2dhcThPjvnfX6GxOctBz42t2Z9968mTUhfE7fyrWrArB3RC1FtCEhbMhYiEhQ6w+4ZCS2sYrIOmQJ4wFzA7DsAdm/ISRhgkzHQ/KR7PYD/D1fh57iUUj4Ko6EmgieMAU0YcEao+MGQgSotQiJyeiYfbewpdbD5tHqka/Tu+9OzIQEmr7XQ9g9sgvZCvrEGo9upkM8oH/6o7VI9J+Ts8ur99a+R+YskNAj95bki9Ca2RrcvgXg2g2490/4qhFeDi8BwefbNoAMpE4bMyk3kfBb0fl8AVJRa/plmEbuEQi9yAfhmE86VYKHizKIbTtqCSHNs9Alk8ss9DPUBdtgbL23JDgcT88+j77V2GBWbRXca/lgvhpmyK1giH5xYhFFc3RNgSNH2COSBapHPBYELvMeM2zaZ3hmxSXgqWMAT5FHWJPr25tPl1YFMx7gCVxzJRFrQ51H2B4RpzxFc0GK0JpB/wgYvaaBcAWC6RyyTy7O8WXkxTB5LVFXTN8jVxeXhYQGnrtVIH9G10zC+3fZWoZuzkMulzSTqiJjKv4gV59xURW/i9gLCDVi0HJ387gS67IDUfrC6ociTxBQU+iJQeAgNnqfgYCnRjdmZ5047UJcQGlP7jUTRW+eNZStYpI4DTMoOwzfN50v0zIij3TL/fkME+qA7csXM3s/yKz/whpp1ao1WoGUbAEmm4F/okvqI7jCurPJNYaDYh+xacPuD7LEjFPnPxvYWKldntwJaASEzzAq/NbDuZtaZpqXduqslYHUVS03pY4SaCVoHajdWUyPKW9ZgisNmw63VxoPc6Ic5lu7wsWobhGUJ3hmEUQuC+7cB/CUk14DEc4P9YOFfrRKOUqqHzF+8VB9GArBthSHXAa2XpbmLdi5HtlVRJvXFY5ebFaevMa35cDk8RKEgidVat7o/51OUzM65QmW1lPNvyvB9vYri4a3bVY0H2qTvYh9om6l4vncFSCjIAHa5N5gbB6FKhwGh3K50VOzSi+o6+HV+1xl652FmR2Uvb3t9KKn8iKTQvkD/HHA0KmH1TbcEU/qIPNZ2WykOGzSg2fsG8MI25YH4FsvN8FfuWoh48ULAAA=')).decode()
path.write_text(source[:start] + provider + source[end:])
PY
rm -f lib/cryptography.js
