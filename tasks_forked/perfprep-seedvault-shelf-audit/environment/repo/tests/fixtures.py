"""Shared fixtures for the vaultgrid test suite."""

from vaultgrid import policy as policy_mod

GENERA = ["ZEA", "ORY", "TRI", "HOR", "SOL", "AVE"]
REGIONS = ["KE", "PE", "IN", "ET", "MX", "TR"]

POLICY_DOCUMENT = {
    "name": "svalbard-2029",
    "rules": [
        {"label": "andean-potato", "pattern": "SOL-*-PE-**",
         "vault": "V-COLD-1", "capacity": 400},
        {"label": "east-africa-maize", "pattern": "ZEA-*-KE-**",
         "vault": "V-COLD-2", "capacity": 300},
        {"label": "anatolian-wheat", "pattern": "TRI-*-TR-**",
         "vault": "V-DRY-1", "capacity": 250},
        {"label": "barley-any", "pattern": "HOR-**",
         "vault": "V-DRY-2", "capacity": 200},
        {"label": "indian-rice", "pattern": "ORY-*-IN-**",
         "vault": "V-COLD-3", "capacity": 350},
        {"label": "oats-wide", "pattern": "AVE-*-*-**",
         "vault": "V-AMBIENT", "capacity": 500},
    ],
}


def build_policy():
    return policy_mod.Policy.from_mapping(POLICY_DOCUMENT)


def accession_run(count):
    """Deterministic accession codes, a mix of claimed and unclaimed."""
    codes = []
    for index in range(count):
        genus = GENERA[index % len(GENERA)]
        region = REGIONS[(index * 5) % len(REGIONS)]
        year = 2011 + (index % 9)
        codes.append("%s-%d-%s-%04d" % (genus, year, region, index))
    return codes
