import io

PATH = "apiary/filing.py"
OLD_IMPORT = "from .records import harvest_record, inspection_record, treatment_record"
NEW_IMPORT = (
    "from .records import (\n"
    "    harvest_record,\n"
    "    inspection_record,\n"
    "    relocation_record,\n"
    "    treatment_record,\n"
    ")"
)

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

assert OLD_IMPORT in source, "unexpected filing.py"
source = source.replace(OLD_IMPORT, NEW_IMPORT, 1)

FEATURE = '''
def file_relocations(gateway, relocations):
    """Lodge every hive movement that has not been lodged yet."""
    pending = [move for move in relocations if move.receipt is None]
    records = [relocation_record(move) for move in pending]
    receipts = gateway.submit_batch(records)
    lodged = {}
    for move, receipt in zip(pending, receipts):
        move.receipt = receipt.reference
        lodged[move.ref] = receipt.reference
    return lodged
'''.lstrip("\n")

if not source.endswith("\n"):
    source += "\n"
source += "\n" + FEATURE

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("patched " + PATH)
