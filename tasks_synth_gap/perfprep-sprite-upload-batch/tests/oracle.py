"""Grader for perfprep-sprite-upload-batch."""

import sys
import traceback

THRESHOLD = 8


class CountingRemote:
    def __init__(self):
        self.objects = {}
        self.connects = 0

    def connect(self):
        self.connects += 1
        return _Channel(self.objects)


class _Channel:
    def __init__(self, objects):
        self._objects = objects

    def write(self, key, data):
        self._objects[key] = bytes(data)

    def release(self):
        pass


def fail(kind, message):
    print("NOTE " + message)
    print("FAIL(%s)" % kind)
    sys.exit(0)


def main():
    try:
        from assetpipe.spritesheet import publish_animation
    except Exception:
        traceback.print_exc()
        fail("correctness", "could not import assetpipe.spritesheet.publish_animation")
    from assetpipe.assets import Animation, Asset

    remote = CountingRemote()
    anim = Animation("walk")
    payloads = [b"pixels-%d" % i for i in range(5)]
    for payload in payloads:
        anim.add_frame(payload)
    try:
        keys = publish_animation(remote, anim)
    except Exception:
        traceback.print_exc()
        fail("correctness", "publish_animation raised on a valid animation")
    expected_keys = ["frame/walk/%04d" % i for i in range(5)]
    if keys != expected_keys:
        fail("correctness", "expected keys %r, got %r" % (expected_keys, keys))
    if remote.objects != dict(zip(expected_keys, payloads)):
        fail("correctness", "stored objects do not match the animation frames")
    print("NOTE five-frame publish stores every frame under its key, in order")

    remote = CountingRemote()
    try:
        result = publish_animation(remote, Animation("idle"))
    except Exception:
        traceback.print_exc()
        fail("correctness", "publish_animation raised on an empty animation")
    if result != [] or remote.objects != {} or remote.connects != 0:
        fail("correctness", "empty animation must return [] without contacting the remote")
    print("NOTE empty animation returns [] and never touches the remote")

    remote = CountingRemote()
    anim = Animation("jump")
    anim.add_frame(b"up")
    anim.frames.append(Asset("frame", "jump/0001", b""))
    raised = False
    try:
        publish_animation(remote, anim)
    except ValueError:
        raised = True
    except Exception:
        traceback.print_exc()
        fail("correctness", "an empty frame payload must raise ValueError, not another error")
    if not raised:
        fail("correctness", "an empty frame payload must raise ValueError")
    if remote.objects != {}:
        fail("correctness", "nothing may be uploaded when a frame payload is empty")
    print("NOTE empty frame payload raises ValueError before anything is uploaded")

    remote = CountingRemote()
    anim = Animation("sprint")
    for i in range(64):
        anim.add_frame(b"cel-%03d" % i)
    try:
        keys = publish_animation(remote, anim)
    except Exception:
        traceback.print_exc()
        fail("correctness", "publish_animation raised on a 64-frame animation")
    if keys != ["frame/sprint/%04d" % i for i in range(64)]:
        fail("correctness", "wrong keys for the 64-frame animation")
    score = remote.connects
    print("NOTE transfers opened while publishing 64 frames: %d (threshold %d)" % (score, THRESHOLD))
    if score > THRESHOLD:
        print("FAIL(regressed)")
    else:
        print("PASS(efficient)")
    sys.exit(0)


if __name__ == "__main__":
    main()
