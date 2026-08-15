Add group notification to mailroom.

Create a new module mailroom/notify.py containing a function
notify_group(service, group, subject, body), where service is a
mailroom.service.MailService and group is a mailroom.groups.Group.

Behaviour to implement exactly:
  * Every member of the group receives their own message, addressed only to that
    member's address, with the given subject and with the body produced by
    body.format(name=member.name).
  * Deliveries happen in the group's member order, and the function returns the
    resulting receipts as a list in that same order. Members with duplicate
    addresses each still get their own message.
  * An empty group delivers nothing and returns [].
  * Each delivered payload must be byte-for-byte identical to what
    MailService.send would deliver for the equivalent Message, and addresses are
    validated the same way, so a malformed member address raises
    mailroom.message.InvalidAddress.

Also re-export notify_group from mailroom/__init__.py.
