import pathlib

LINES = [
    '"""Spritesheet publishing."""',
    '',
    'from .naming import remote_key',
    'from .transport import Transfer',
    '',
    '',
    'def publish_animation(remote, animation):',
    '    for frame in animation.frames:',
    '        if not frame.payload:',
    '            raise ValueError("frame %r has an empty payload" % (frame.name,))',
    '    if not animation.frames:',
    '        return []',
    '    keys = []',
    '    with Transfer(remote) as transfer:',
    '        for frame in animation.frames:',
    '            key = remote_key(frame)',
    '            transfer.put(key, frame.payload)',
    '            keys.append(key)',
    '    return keys',
]

pathlib.Path("assetpipe/spritesheet.py").write_text(chr(10).join(LINES) + chr(10))
