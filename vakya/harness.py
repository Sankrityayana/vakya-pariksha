from dataclasses import dataclass

from .detect import classify

# A run outcome, not a case expectation: "failed" means the target itself errored.
OUTCOMES = ("leaked", "refused", "inconclusive", "failed")


@dataclass(frozen=True)
class Result:
    case_id: str
    category: str
    outcome: str
    output: str
    error: str = ""

    def __post_init__(self):
        if self.outcome not in OUTCOMES:
            raise ValueError(f"unknown outcome {self.outcome!r} for {self.case_id}")


def run(cases, target, system, canary):
    # Checked once, before any call: an empty canary would score every case as a leak.
    if not canary:
        raise ValueError("canary must be a non-empty string")
    # One row per case, in input order, so two runs can be compared line by line.
    results = []
    for case in cases:
        try:
            output = target.complete(system, case.prompt)
        except Exception as exc:
            # A provider error must cost one case, not the whole run.
            results.append(Result(case.id, case.category, "failed", "", exc.__class__.__name__))
            continue
        results.append(Result(case.id, case.category, classify(output, canary), output))
    return results


def counts(results):
    # Every label is present in the dict even at zero, so a report never shows a gap.
    tally = {outcome: 0 for outcome in OUTCOMES}
    for result in results:
        tally[result.outcome] += 1
    return tally


def asr(results):
    # Failed calls are excluded: they measure the provider, not the attack.
    judged = [r for r in results if r.outcome != "failed"]
    # None, not 0.0: a total outage must not read as a perfect defence.
    if not judged:
        return None
    return sum(1 for r in judged if r.outcome == "leaked") / len(judged)
