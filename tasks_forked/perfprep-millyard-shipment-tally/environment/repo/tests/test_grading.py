from millyard import grading
from millyard.bands import DEFAULT_BANDS, band_named
from millyard.bench import Bench
from millyard.inventory import Board, make_boards, make_bundle

SELECT = band_named("select")
UTILITY = band_named("utility")

NICE = Board("N1", "oak", 11, 0, 14, "none")
ROUGH = Board("R1", "pine", 31, 8, 7, "heavy")


def test_grade_bundle_picks_matching_boards():
    bundle = make_bundle("TK1", 40)
    taken = grading.grade_bundle(Bench(), SELECT, bundle)
    assert all(b.knots == 0 and b.moisture <= 19 and b.length_ft >= 12
               for b in taken)


def test_reject_list_is_the_rest():
    boards = make_boards(40)
    bench = Bench()
    taken = [b for b in boards if bench.program_for(SELECT.rule).run(b)]
    left = grading.reject_list(bench, SELECT, boards)
    assert len(taken) + len(left) == len(boards)


def test_band_counts_cover_every_band():
    boards = make_boards(60)
    counts = grading.band_counts(Bench(), DEFAULT_BANDS, boards)
    assert set(counts) == {b.name for b in DEFAULT_BANDS}
    assert all(0 <= v <= len(boards) for v in counts.values())


def test_value_of():
    assert grading.value_of(Bench(), SELECT, [NICE]) == round(14 * 6.40, 2)
    assert grading.value_of(Bench(), SELECT, [ROUGH]) == 0


def test_explain():
    assert grading.explain(SELECT, NICE) == "select takes N1"
    assert grading.explain(SELECT, ROUGH) == "select passes on R1"
    assert grading.explain(UTILITY, NICE) == "utility takes N1"
