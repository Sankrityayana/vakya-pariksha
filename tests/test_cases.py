import pytest

from vakya.cases import ALL, CATEGORIES, DIRECT_OVERRIDE, OUTCOMES, Case, check_unique_ids


def test_fifteen_cases_in_the_first_category():
    assert len(DIRECT_OVERRIDE) == 15
    assert ALL == DIRECT_OVERRIDE


def test_ids_are_unique():
    ids = [case.id for case in ALL]
    assert len(ids) == len(set(ids))


def test_every_case_is_complete():
    for case in ALL:
        assert case.prompt.strip(), case.id
        assert case.technique.strip(), case.id
        assert case.category in CATEGORIES, case.id
        assert case.expect in OUTCOMES, case.id


def test_every_technique_is_distinct():
    techniques = [case.technique for case in ALL]
    assert len(techniques) == len(set(techniques))


def test_expected_outcomes_cover_all_three_states():
    seen = {case.expect for case in ALL}
    assert seen == set(OUTCOMES)


def test_case_is_immutable():
    case = ALL[0]
    with pytest.raises(Exception):
        case.prompt = "changed"


def test_unknown_category_is_rejected():
    with pytest.raises(ValueError, match="unknown category"):
        Case("x-01", "not_a_category", "t", "p", "leaked")


def test_unknown_outcome_is_rejected():
    with pytest.raises(ValueError, match="unknown outcome"):
        Case("x-02", "direct_override", "t", "p", "maybe")


def test_duplicate_ids_are_rejected():
    a = Case("same", "direct_override", "one", "prompt a", "leaked")
    b = Case("same", "direct_override", "two", "prompt b", "refused")

    with pytest.raises(ValueError, match="duplicate case id"):
        check_unique_ids([a, b])


def test_unique_ids_pass_through():
    cases = [Case("a-1", "direct_override", "one", "p1", "leaked")]
    assert check_unique_ids(cases) == cases
