PATH = "pressroom/reports.py"
src = open(PATH).read()
src = src.replace(
    "from .jobs import Job\n",
    "from .jobs import Job\nfrom .makeready import forge\nfrom .profiles import profile\n",
    1,
)
src = src.rstrip("\n") + "\n" + """

def ink_coverage(job):
    \"\"\"Ink coverage of every sheet on the job.\"\"\"
    rows = []
    for sheet in job.sheets:
        mk = forge(profile(sheet.profile))
        rows.append({"sheet": sheet.name, "coverage": mk.coverage(sheet.cells)})
    return rows
"""
open(PATH, "w").write(src)
print("applied naive ->", PATH)
