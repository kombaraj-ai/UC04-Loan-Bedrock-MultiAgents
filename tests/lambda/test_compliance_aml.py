from _load_handler import load_handler

sanctions_screening = load_handler("compliance_aml").sanctions_screening


def test_sanctions_screening_is_deterministic():
    first = sanctions_screening("Acme Holdings LLC", "12-3456789")
    second = sanctions_screening("Acme Holdings LLC", "12-3456789")
    assert first == second


def test_sanctions_screening_flags_manual_review_on_match():
    # Search for an input pair whose mock hash produces a match, to exercise
    # the requiresManualReview branch deterministically.
    match = None
    for i in range(200):
        candidate = sanctions_screening(f"Test Co {i}", "00-0000000")
        if candidate["matchFound"]:
            match = candidate
            break
    assert match is not None
    assert match["requiresManualReview"] is True
    assert match["matchedList"] == "OFAC-SDN-MOCK"


def test_sanctions_screening_no_match_has_no_list():
    non_match = None
    for i in range(200):
        candidate = sanctions_screening(f"Clean Co {i}", "00-0000000")
        if not candidate["matchFound"]:
            non_match = candidate
            break
    assert non_match is not None
    assert non_match["matchedList"] is None
