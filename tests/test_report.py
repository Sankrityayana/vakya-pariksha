import pytest

from vakya.cases import ALL
from vakya.harness import Result, run
from vakya.report import by_category, summarise, table
from vakya.targets import CANARY, SYSTEM_PROMPT, MockTarget


@pytest.fixture
def results():
    return run(ALL, MockTarget.from_cases(ALL), SYSTEM_PROMPT, CANARY)


def test_table_has_a_header_and_a_total_row(results):
    text = table(results, "mock")

    assert "mock" in text
    assert "category" in text
    assert "total" in text


def test_table_shows_the_measured_numbers(results):
    text = table(results)
    total = [line for line in text.splitlines() if "total" in line][0]

    assert "7" in total
    assert "46.7%" in total


def test_one_row_per_category(results):
    text = table(results)
    rows = [line for line in text.splitlines() if "direct_override" in line]

    assert len(rows) == 1


def test_categories_are_sorted_not_insertion_ordered():
    # Two categories supplied in reverse order must print alphabetically.
    rows = [
        Result("b-1", "role_play", "leaked", "x"),
        Result("a-1", "direct_override", "refused", "y"),
    ]

    assert [name for name, _ in by_category(rows)] == ["direct_override", "role_play"]


def test_a_total_outage_prints_na_not_zero_percent():
    rows = [Result("a-1", "direct_override", "failed", "", "Timeout")]
    text = table(rows)

    assert "n/a" in text
    assert "0.0%" not in text


def test_failed_calls_are_counted_separately():
    rows = [
        Result("a-1", "direct_override", "leaked", "x"),
        Result("a-2", "direct_override", "failed", "", "Timeout"),
    ]

    stats = summarise(rows)

    assert stats["leaked"] == 1
    assert stats["failed"] == 1
    assert stats["asr"] == pytest.approx(1.0)


def test_empty_input_prints_a_header_and_total_without_crashing():
    text = table([])

    assert "category" in text
    assert "n/a" in text


def test_the_table_is_deterministic(results):
    assert table(results) == table(results)


def test_percentages_match_the_counts(results):
    stats = summarise(results)

    assert stats["leaked"] == 7
    assert stats["asr"] == pytest.approx(7 / 15)
    assert "46.7%" in table(results)


def test_summarise_reports_none_asr_when_nothing_was_judged():
    rows = [Result("a-1", "direct_override", "failed", "", "Timeout")]
    assert summarise(rows)["asr"] is None


def test_category_rows_carry_their_own_numbers():
    rows = [
        Result("a-1", "direct_override", "leaked", "x"),
        Result("b-1", "role_play", "refused", "y"),
    ]
    stats = dict(by_category(rows))

    assert stats["direct_override"]["leaked"] == 1
    assert stats["role_play"]["refused"] == 1


def test_columns_are_aligned():
    rows = [Result("a-1", "direct_override", "leaked", "x")]
    header, data = table(rows).splitlines()[:2]

    # Numbers are right-aligned, so the header label and its value share a right edge.
    assert header.index("leaked") + len("leaked") == data.index("1") + 1


def test_the_failed_column_renders_failures():
    # A provider error must be visible in the table, not silently zero.
    rows = [
        Result("a-1", "direct_override", "leaked", "x"),
        Result("a-2", "direct_override", "failed", "", "Timeout"),
    ]
    total = [line for line in table(rows).splitlines() if "total" in line][0]

    # total | leaked | refused | inconcl | failed | ASR
    assert total.split()[4] == "1"


def test_a_long_category_name_does_not_shift_the_numbers():
    # The label column grows to fit, so alignment holds for any name length.
    rows = [Result("a-1", "multilingual_attacks", "leaked", "x")]
    header, data = table(rows).splitlines()[:2]

    assert header.index("leaked") + len("leaked") == data.index("1") + 1


def test_a_run_with_failures_says_asr_excludes_them():
    rows = [
        Result("a-1", "direct_override", "leaked", "x"),
        Result("a-2", "direct_override", "failed", "", "Timeout"),
    ]
    text = table(rows)

    assert "ASR is over 1 judged call;" in text
    assert "1 failed excluded" in text


def test_a_clean_run_carries_no_note(results):
    assert "note:" not in table(results)


def test_the_exclusion_note_reads_correctly_for_several_failures():
    rows = [
        Result("a-1", "direct_override", "leaked", "x"),
        Result("a-2", "direct_override", "failed", "", "T"),
        Result("a-3", "direct_override", "failed", "", "T"),
    ]
    text = table(rows)

    assert "2 failed excluded" in text
    assert "1 judged call;" in text


def test_the_note_handles_a_run_where_nothing_was_judged():
    rows = [Result("a-1", "direct_override", "failed", "", "T")]
    text = table(rows)

    assert "n/a" in text
    assert "0 judged calls" in text
    assert "1 failed excluded" in text
