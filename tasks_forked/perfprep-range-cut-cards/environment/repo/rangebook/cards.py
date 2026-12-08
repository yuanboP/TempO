"""Cut-card layout for a recorded brand."""


def absent_card(code):
    return {"code": code, "present": False}


def card_for(record, code):
    if record is None:
        return absent_card(code)
    return {
        "code": code,
        "present": True,
        "iron": record["iron"],
        "position": record["position"],
        "earmarks": [dict(m) for m in record["earmarks"]],
        "owner": record["owner"],
        "ranch": record["ranch"],
    }
