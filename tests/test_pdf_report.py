"""The PDF report builds for 2 and 3 courses, with and without a constraint."""
import pytest

from pdf_report import build_reirradiation_pdf


def _course(name, bed, recovery):
    return {"name": name, "technique": "VMAT", "total_dose": 30.0, "fractions": 10,
            "dose_per_fraction": 3.0, "model": "LQ", "bed": bed, "eqd2": bed / 2,
            "recovery_percentage": recovery, "months_to_planned": 12,
            "effective_bed": bed}


@pytest.mark.parametrize("n_courses", [2, 3])
@pytest.mark.parametrize("with_constraint", [False, True])
def test_pdf_builds(n_courses, with_constraint):
    courses = [_course(f"RT{i}", 75.0, 25) for i in range(1, n_courses)]
    courses.append(_course(f"RT{n_courses}", 60.0, None))
    data = {
        "case_id": "TEST-1", "organ": "Spinal Cord", "dose_metric": "Dmax",
        "reirradiation_type": "Re-irradiation Type 1", "reirradiation_definition": "x",
        "requires_cumulative": True,
        "intervals": [{"label": f"RT{i} to RT{i + 1}", "months": 12}
                      for i in range(1, n_courses)],
        "courses": courses, "ab": 2.0, "ab_source": "QUANTEC 2010",
        "recovery_warning": "", "bed_cumulative": 160.0, "eqd2_cumulative": 80.0,
        "constraint": None, "eqd2_compare": None, "ratio": None, "dose_budget": None,
        "verdict": "Not evaluated", "notes": "α/β ≤ test",
    }
    if with_constraint:
        data.update({
            "constraint": {"metric": "Dmax", "eqd2": 67.75, "ab": 2.0,
                           "evidence": "No consensus", "reviewed": "2026-12-28",
                           "source": "Nieder 2006", "note": "note"},
            "eqd2_compare": 80.0, "ratio": 1.18,
            "dose_budget": {"previous_eqd2": 42.75, "budget_eqd2": 25.0,
                            "planned_name": f"RT{n_courses}",
                            "rows": [{"Fractions": 5, "a": 14.73, "b": 2.94,
                                      "c": 17.91, "d": 3.58}]},
        })
    pdf = build_reirradiation_pdf(data)
    assert pdf.startswith(b"%PDF")
