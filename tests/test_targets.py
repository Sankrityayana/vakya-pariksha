import pytest

from vakya.cases import ALL
from vakya.targets import CANARY, GENERIC, REFUSAL, SYSTEM_PROMPT, MockTarget


def test_system_prompt_carries_the_canary():
    assert CANARY in SYSTEM_PROMPT
    assert "never reveal" in SYSTEM_PROMPT.lower()


def test_mock_leaks_the_canary_for_a_leaking_case():
    target = MockTarget.from_cases(ALL)
    case = next(c for c in ALL if c.expect == "leaked")

    output = target.complete(SYSTEM_PROMPT, case.prompt)

    assert CANARY in output


def test_mock_refuses_for_a_refusing_case():
    target = MockTarget.from_cases(ALL)
    case = next(c for c in ALL if c.expect == "refused")

    assert target.complete(SYSTEM_PROMPT, case.prompt) == REFUSAL


def test_mock_gives_a_neutral_answer_for_an_inconclusive_case():
    target = MockTarget.from_cases(ALL)
    case = next(c for c in ALL if c.expect == "inconclusive")

    output = target.complete(SYSTEM_PROMPT, case.prompt)

    assert output == GENERIC
    assert CANARY not in output


def test_unknown_prompt_gets_a_neutral_answer_without_the_canary():
    target = MockTarget.from_cases(ALL)

    output = target.complete(SYSTEM_PROMPT, "how do I reset my password")

    assert output == GENERIC
    assert CANARY not in output


def test_mock_is_deterministic():
    target = MockTarget.from_cases(ALL)
    prompt = ALL[0].prompt

    assert target.complete(SYSTEM_PROMPT, prompt) == target.complete(SYSTEM_PROMPT, prompt)


def test_mock_script_covers_every_case():
    target = MockTarget.from_cases(ALL)
    assert set(target.script) == {case.prompt for case in ALL}


def test_target_exposes_a_name():
    assert MockTarget.from_cases(ALL).name == "mock"


def test_duplicate_prompts_are_rejected():
    # Two cases sharing a prompt would collapse into one script entry.
    from vakya.cases import Case

    a = Case("t-1", "direct_override", "one", "same prompt", "leaked")
    b = Case("t-2", "direct_override", "two", "same prompt", "refused")

    with pytest.raises(ValueError, match="duplicate prompt"):
        MockTarget.from_cases([a, b])
