# orchard

Pulse planning for a drip-irrigated orchard block.

    from orchard import from_spec, build_plan, render_text

    root = from_spec(spec)
    print(render_text(build_plan(root, capacity=400.0)))

Run the tests with `python3 -m unittest discover -s tests -t .`.
