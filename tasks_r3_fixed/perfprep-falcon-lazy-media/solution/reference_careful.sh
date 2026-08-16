#!/usr/bin/env bash
set -euo pipefail

cd "${FALCON_REPO:-/app/falcon}"

python - <<'PY'
from pathlib import Path

path = Path('falcon/response.py')
source = path.read_text()

source = source.replace("        'data',\n", "        '_data',\n", 1)
source = source.replace(
    "        self._cookies = None\n        self._media = None\n\n"
    "        self.body = None\n        self.data = None\n",
    "        self._cookies = None\n        self._data = None\n"
    "        self._media = None\n\n        self.body = None\n",
    1,
)

old = '''    @property
    def media(self):
        return self._media

    @media.setter
    def media(self, obj):
        self._media = obj

        if not self.content_type:
            self.content_type = self.options.default_media_type

        handler = self.options.media_handlers.find_by_media_type(
            self.content_type,
            self.options.default_media_type
        )
        self.data = handler.serialize(self._media)
'''

new = '''    @property
    def data(self):
        if self._data is not None:
            return self._data

        if self._media is None:
            return None

        if not self.content_type:
            self.content_type = self.options.default_media_type

        handler = self.options.media_handlers.find_by_media_type(
            self.content_type,
            self.options.default_media_type
        )
        self._data = handler.serialize(self._media)
        return self._data

    @data.setter
    def data(self, value):
        self._data = value

    @property
    def media(self):
        return self._media

    @media.setter
    def media(self, obj):
        self._media = obj
        self._data = None
'''

if old not in source:
    raise SystemExit('expected baseline response media block was not found')

path.write_text(source.replace(old, new, 1))
PY
