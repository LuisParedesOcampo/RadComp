"""Save / load of a case as JSON (case_io.py)."""
import json

import pytest

from case_io import CaseError, build_case, parse_case
from clinical_data import clinical_data, reirradiation_types

TYPE = list(reirradiation_types)[0]


def _reirr_state():
    return {
        "ab_Spinal Cord": 2.0,
        "dose_a": 30.0, "frac_a": 10, "lql_a": False,
        "dose_b": 20.0, "frac_b": 5,
        "dose_3": 14.0, "frac_3": 1, "lql_3": True,
        "recovery_1": 50, "recovery_2": 25,
        "reirradiation_type": TYPE,
        "case_id": "CASE-01", "months_1_of_3": 12, "months_2_of_3": None,
        "dose_metric_Spinal Cord": "Dmax", "clinical_notes": "Note",
        "technique_1": "3D-CRT", "technique_2": "VMAT", "technique_3": "SBRT",
    }


def test_roundtrip_reirradiation():
    state = _reirr_state()
    text = build_case(state, "Re-irradiation", "Spinal Cord", 3)
    data = json.loads(text)
    assert data["format"] == "radcomp-case" and data["version"] == 1
    assert data["courses"][2] == {"total_dose": 14.0, "fractions": 1, "lql": True,
                                  "technique": "SBRT"}
    loaded = parse_case(text, clinical_data, reirradiation_types)
    assert loaded["mode"] == "Re-irradiation"
    assert loaded["organ"] == "Spinal Cord"
    assert loaded["n_courses"] == 3
    assert loaded["lql_b"] is False  # no guardado = False
    for key, value in state.items():
        if key == "lql_b":
            continue
        assert loaded[key] == value, key


def test_roundtrip_comparison_uses_defaults():
    text = build_case({"ab_Rectum": 3.0}, "Standard Comparison", "Rectum", 2,
                      defaults={"dose_a": 45.0, "frac_a": 25, "dose_b": 30.0, "frac_b": 10})
    loaded = parse_case(text, clinical_data, reirradiation_types)
    assert loaded["n_schedules"] == 2
    assert loaded["dose_a"] == 45.0 and loaded["frac_b"] == 10
    assert "recovery_1" not in loaded


def _case(**changes):
    data = json.loads(build_case(_reirr_state(), "Re-irradiation", "Spinal Cord", 3))
    data.update(changes)
    return json.dumps(data)


@pytest.mark.parametrize("raw, message", [
    ("not json", "not valid JSON"),
    ('{"a": 1}', "not a RadComp case"),
    (_case(version=99), "Unsupported case version"),
    (_case(organ="Spleen"), "Unknown organ"),
    (_case(mode="Other"), "Unknown calculation mode"),
    (_case(courses=[]), "2 to 6 courses"),
    (_case(alpha_beta=50), "Alpha/beta must be ≤ 20.0"),
    (_case(recovery_percentages=[50]), "must have 2 values"),
    (_case(recovery_percentages=[50, 120]), "Recovery of RT2 must be ≤ 100"),
    (_case(reirradiation_type="Type 9"), "Unknown re-irradiation classification"),
])
def test_invalid_cases(raw, message):
    with pytest.raises(CaseError, match=message):
        parse_case(raw, clinical_data, reirradiation_types)


def test_invalid_course_values():
    data = json.loads(_case())
    data["courses"][0]["fractions"] = 2.5
    data["courses"][1]["total_dose"] = "abc"
    with pytest.raises(CaseError) as exc:
        parse_case(json.dumps(data), clinical_data, reirradiation_types)
    assert "Course 1 fractions must be a whole number" in str(exc.value)
    assert "Course 2 total dose must be a number" in str(exc.value)


def test_months_of_older_files():
    data = json.loads(build_case(_reirr_state(), "Re-irradiation", "Spinal Cord", 3))
    assert data["months_to_planned"] == [12, None]
    # Older files: intervals between consecutive courses, in the report
    del data["months_to_planned"]
    data["interval_at_least_12_months"] = True
    data["report"]["intervals_months"] = [12, 6]
    loaded = parse_case(json.dumps(data), clinical_data, reirradiation_types)
    assert (loaded["months_1_of_3"], loaded["months_2_of_3"]) == (18, 6)
    data["report"]["intervals_months"] = [12, None]
    loaded = parse_case(json.dumps(data), clinical_data, reirradiation_types)
    assert (loaded["months_1_of_3"], loaded["months_2_of_3"]) == (None, None)
