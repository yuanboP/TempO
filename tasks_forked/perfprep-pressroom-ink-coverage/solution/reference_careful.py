import re

PATH = "pressroom/reports.py"
src = open(PATH).read()
src = src.replace(
    "from .jobs import Job\n",
    "from .bench import BENCH\nfrom .jobs import Job\n",
    1,
)
src = src.rstrip("\n") + "\n" + """

def ink_coverage(job):
    \"\"\"Ink coverage of every sheet on the job.\"\"\"
    rows = []
    for sheet in job.sheets:
        with BENCH.lease(sheet.profile) as mk:
            rows.append({"sheet": sheet.name, "coverage": mk.coverage(sheet.cells)})
    return rows
"""
open(PATH, "w").write(src)
print("applied careful ->", PATH)
