"""Seal strings taken from a charge's face, coal, draw, and purifier beds."""


def charge_seal(charge):
    chunks = []
    face = charge.face
    chunks.append(face.bench)
    chunks.append(str(face.mouth))
    chunks.append(str(face.heat))
    coal = charge.coal
    chunks.append(coal.seam)
    chunks.append(str(coal.mesh))
    chunks.append("%.3f" % coal.slack)
    for bit in coal.slack_bits:
        chunks.append(bit)
    draw = charge.draw
    chunks.append(str(draw.hour))
    chunks.append(draw.color)
    chunks.append(str(draw.clinker))
    for bed in charge.beds:
        chunks.append(bed.name)
        chunks.append(bed.liquor)
        chunks.append(str(bed.hours))
    return "/".join(chunks)
