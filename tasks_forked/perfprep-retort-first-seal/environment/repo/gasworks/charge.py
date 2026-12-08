"""Retort charges as they arrive at the yard desk."""


class RetortFace:
    def __init__(self, bench, mouth, heat):
        self.bench = bench
        self.mouth = int(mouth)
        self.heat = int(heat)


class CoalLot:
    def __init__(self, seam, mesh, slack, slack_bits=None):
        self.seam = seam
        self.mesh = int(mesh)
        self.slack = float(slack)
        self.slack_bits = list(slack_bits or ())


class DrawSlip:
    def __init__(self, hour, color, clinker):
        self.hour = int(hour)
        self.color = color
        self.clinker = int(clinker)


class Bed:
    def __init__(self, name, liquor, hours):
        self.name = name
        self.liquor = liquor
        self.hours = int(hours)


class Charge:
    def __init__(self, face, coal, draw, beds):
        self.face = face
        self.coal = coal
        self.draw = draw
        self.beds = list(beds)

    def __repr__(self):
        return "Charge(%r, heat=%s)" % (self.coal.seam, self.face.heat)
