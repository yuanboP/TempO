from millyard.bench import Bench


def test_bench_hands_back_the_same_program():
    bench = Bench()
    first = bench.program_for("clear and dry")
    second = bench.program_for("clear and dry")
    assert first is second


def test_bench_reports_what_it_holds():
    bench = Bench(["clear", "long"])
    assert bench.loaded() == ("clear", "long")
    assert len(bench) == 2
    bench.forget("clear")
    assert bench.loaded() == ("long",)


def test_fields_of():
    assert Bench().fields_of("clear and long") == ("knots", "length_ft")
