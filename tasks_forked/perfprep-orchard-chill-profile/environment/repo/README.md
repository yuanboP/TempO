# grovekeep

District orchard keeping.

    from grovekeep import CatalogueLink, GroveSession
    from grovekeep import fixtures
    from grovekeep.plans import spray_plan

    session = GroveSession(CatalogueLink(fixtures.demo_store()), fixtures.demo_blocks(24))
    for row in spray_plan(session):
        print(row["block"], row["passes"])

Run the tests with:

    python3 -m unittest discover -t . -s tests
