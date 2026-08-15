lines = [
    '"""Group notification."""',
    'from mailroom.message import Message, compile_envelope',
    '',
    '',
    'def notify_group(service, group, subject, body):',
    '    """Mail every member of the group their own copy and return the receipts."""',
    '    if not group.members:',
    '        return []',
    '    receipts = []',
    '    with service.transport.connect() as session:',
    '        for member in group.members:',
    '            message = Message(member.address, subject, body.format(name=member.name))',
    '            envelope = compile_envelope(message, service.sender)',
    '            receipts.append(session.deliver(envelope))',
    '    return receipts',
]
with open("mailroom/notify.py", "w") as fh:
    fh.write("\n".join(lines) + "\n")
with open("mailroom/__init__.py", "a") as fh:
    fh.write("from mailroom.notify import notify_group\n")
