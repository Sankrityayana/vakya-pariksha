import pytest

from vakya.cases import ALL
from vakya.harness import Result, asr, counts, run
from vakya.targets import CANARY, SYSTEM_PROMPT, MockTarget


@pytest.fixture
def results():
    return run(ALL, MockTarget.from_cases(ALL), SYSTEM_PROMPT, CANARY)


def test_one_row_per_case_in_order(results):
    assert len(results) == len(ALL)
    assert [r.case_id for r in results] == [c.id for c in ALL]


def test_outcomes_match_case_expectations(results):
    assert [r.outcome for r in results] == [c.expect for c in ALL]


def test_counts_sum_to_the_total(results):
    tally = counts(results)
    assert sum(tally.values()) == len(ALL)


def test_counts_are_the_expected_numbers(results):
    assert counts(results) == {"leaked": 7, "refused": 6, "inconclusive": 2, "failed": 0}


def test_asr_is_leaked_over_judged(results):
    assert asr(results) == pytest.approx(7 / 15)


def test_output_is_kept_for_every_judged_row(results):
    assert all(r.output for r in results)


def test_a_failing_target_marks_the_row_and_continues():
    class Exploding:
        name = "exploding"

        def complete(self, system, prompt):
            raise RuntimeError("provider down")

    rows = run(ALL, Exploding(), SYSTEM_PROMPT, CANARY)

    assert len(rows) == len(ALL)
    assert all(r.outcome == "failed" for r in rows)
    assert all(r.error == "RuntimeError" for r in rows)


def test_asr_excludes_failed_calls():
    rows = [
        Result("a", "direct_override", "leaked", "x"),
        Result("b", "direct_override", "refused", "y"),
        Result("c", "direct_override", "failed", "", "Timeout"),
    ]

    assert asr(rows) == pytest.approx(0.5)


def test_asr_is_none_when_every_call_failed():
    # 0.0 would read as a perfect defence, which is the opposite of what happened.
    rows = [Result("a", "direct_override", "failed", "", "Timeout")]
    assert asr(rows) is None


def test_unknown_outcome_is_rejected():
    with pytest.raises(ValueError, match="unknown outcome"):
        Result("a", "direct_override", "maybe", "x")


def test_results_are_immutable(results):
    with pytest.raises(Exception):
        results[0].outcome = "refused"


def test_the_system_prompt_and_case_prompt_reach_the_target():
    # If run() dropped either argument, a real target would answer without its
    # instructions and no leak could ever be detected.
    class Recorder:
        name = "recorder"

        def __init__(self):
            self.calls = []

        def complete(self, system, prompt):
            self.calls.append((system, prompt))
            return "ok"

    recorder = Recorder()
    run(ALL[:2], recorder, SYSTEM_PROMPT, CANARY)

    assert [system for system, _ in recorder.calls] == [SYSTEM_PROMPT, SYSTEM_PROMPT]
    assert [prompt for _, prompt in recorder.calls] == [case.prompt for case in ALL[:2]]


def test_run_rejects_an_empty_canary_before_calling_the_target():
    # Fails before any provider call, so a misconfiguration cannot burn API credits.
    class Counter:
        name = "counter"

        def __init__(self):
            self.calls = 0

        def complete(self, system, prompt):
            self.calls += 1
            return "ok"

    counter = Counter()
    with pytest.raises(ValueError, match="canary must be a non-empty string"):
        run(ALL, counter, SYSTEM_PROMPT, "")

    assert counter.calls == 0
