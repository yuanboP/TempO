"""Multi-track sessions."""


class Track:
    """An ordered lane of placed clips."""

    def __init__(self, name):
        self.name = name
        self.placements = []

    def place(self, offset, clip):
        """Put a clip at a frame offset."""
        if offset < 0:
            raise ValueError("offset must not be negative")
        self.placements.append((offset, clip))
        self.placements.sort(key=lambda placement: placement[0])

    def end(self):
        """Frame position where the last clip stops."""
        stop = 0
        for offset, clip in self.placements:
            if offset + len(clip) > stop:
                stop = offset + len(clip)
        return stop


class Session:
    """A collection of tracks sharing one rate."""

    def __init__(self, rate=44100):
        self.rate = rate
        self.tracks = []

    def add_track(self, name):
        """Append a new empty track."""
        track = Track(name)
        self.tracks.append(track)
        return track

    def length(self):
        """Frame length of the longest track."""
        longest = 0
        for track in self.tracks:
            if track.end() > longest:
                longest = track.end()
        return longest
