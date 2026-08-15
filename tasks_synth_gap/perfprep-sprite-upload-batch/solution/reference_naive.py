import pathlib

LINES = [
    '"""Spritesheet publishing."""',
    '',
    'from .uploads import upload',
    '',
    '',
    'def publish_animation(remote, animation):',
    '    for frame in animation.frames:',
    '        if not frame.payload:',
    '            raise ValueError("frame %r has an empty payload" % (frame.name,))',
    '    keys = []',
    '    for frame in animation.frames:',
    '        keys.append(upload(remote, frame).key)',
    '    return keys',
]

pathlib.Path("assetpipe/spritesheet.py").write_text(chr(10).join(LINES) + chr(10))
