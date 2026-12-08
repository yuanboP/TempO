from cordage.types import ProofTicket


def proof_coil(walk, alley_id, coil):
    berth = walk.berth_named(alley_id)
    jenny = walk.jenny_for(berth)
    return jenny.proof(coil)


def certify_break(walk, alley_id, coil):
    ticket = proof_coil(walk, alley_id, coil)
    return ticket.held


def ticket_load(ticket):
    if not isinstance(ticket, ProofTicket):
        raise TypeError("expected a ProofTicket")
    return ticket.load_kn
