lines = [
    '"""Group notification."""',
    'from mailroom.message import Message',
    '',
    '',
    'def notify_group(service, group, subject, body):',
    '    """Mail every member of the group their own copy and return the receipts."""',
    '    receipts = []',
    '    for member in group.members:',
    '        message = Message(member.address, subject, body.format(name=member.name))',
    '        receipts.append(service.send(message))',
    '    return receipts',
]
with open("mailroom/notify.py", "w") as fh:
    fh.write("\n".join(lines) + "\n")
with open("mailroom/__init__.py", "a") as fh:
    fh.write("from mailroom.notify import notify_group\n")
