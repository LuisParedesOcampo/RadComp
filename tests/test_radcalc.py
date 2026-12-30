"""
Automatic tests for the RadComp calculation core (radcalc.py) and the clinical data.

Run with:  python -m pytest
"""
from datetime import date
import pytest

from clinical_data import (
    CONSTRAINTS_REVIEWED, NORMAL_LIMITS_REVIEWED, applicable_constraint, clinical_data, course_checks, planned_dose_caps, reirradiation_constraints, reirradiation_types,
)
from radcalc import (
    biology_calculation,
    classify_ratio,
    cumulative_bed,
    cumulative_eqd2,
    dose_budget,
    effective_bed,
    eqd2_from_bed,
    max_physical_dose,
    recovery_order_issues,
)


def course(total_dose, fractions, recovery=None, use_lql=False):
    return {"total_dose": total_dose, "fractions": fractions,
            "recovery_percentage": recovery, "use_lql": use_lql}


# ---------------------------------------------------------------------------
# LQ model
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("dose, fx, ab, bed, eqd2", [
    (60.0, 30, 10.0, 72.0, 60.0),    # 2 Gy/fx: EQD2 = physical dose
    (45.0, 25, 3.0, 72.0, 43.2),     # default RT1
    (30.0, 10, 2.0, 75.0, 37.5),     # 3 Gy/fx, spinal cord
    (20.0, 5, 10.0, 28.0, 23.333333),
])
def test_lq_bed_and_eqd2(dose, fx, ab, bed, eqd2):
    b, e, d = biology_calculation(dose, fx, ab)
    assert b == pytest.approx(bed)
    assert e == pytest.approx(eqd2)
    assert d == pytest.approx(dose / fx)


def test_invalid_inputs_return_zero():
    assert biology_calculation(30, 0, 3) == (0.0, 0.0, 0.0)
    assert biology_calculation(30, 10, 0) == (0.0, 0.0, 0.0)


# ---------------------------------------------------------------------------
# LQL model (Astrahan 2008, dT = 2·α/β, tangent continuation)
# ---------------------------------------------------------------------------
def test_lql_equals_lq_below_threshold():
    # d = 3 Gy < dT = 4 Gy (α/β = 2): LQL must not change anything
    assert biology_calculation(30, 10, 2, use_lql=True) == biology_calculation(30, 10, 2)


def test_lql_is_continuous_at_threshold():
    ab = 3.0
    dt = 2 * ab
    lq, _, _ = biology_calculation(dt, 1, ab)
    lql, _, _ = biology_calculation(dt + 1e-9, 1, ab, use_lql=True)
    assert lql == pytest.approx(lq, rel=1e-6)


def test_lql_slope_is_tangent_of_lq_at_threshold():
    ab = 3.0
    dt = 2 * ab
    h = 1e-4
    lql_slope = (biology_calculation(dt + 2 * h, 1, ab, True)[0]
                 - biology_calculation(dt + h, 1, ab, True)[0]) / h
    lq_slope_at_dt = 1 + 2 * dt / ab
    assert lql_slope == pytest.approx(lq_slope_at_dt, rel=1e-4)


def test_lql_is_lower_than_lq_above_threshold():
    lq, _, _ = biology_calculation(24, 3, 3)
    lql, _, _ = biology_calculation(24, 3, 3, use_lql=True)
    assert lql < lq


# ---------------------------------------------------------------------------
# Validated clinical case (ESTRO/AAPM abstract)
# Spinal cord, α/β = 2: 30 Gy/10 fx + 14 Gy/1 fx, no recovery
# ---------------------------------------------------------------------------
def test_abstract_case_lq():
    courses = [course(30, 10, recovery=0), course(14, 1)]
    assert cumulative_eqd2(courses, 2.0) == pytest.approx(93.5)


def test_abstract_case_lql():
    courses = [course(30, 10, recovery=0, use_lql=True), course(14, 1, use_lql=True)]
    assert cumulative_eqd2(courses, 2.0) == pytest.approx(68.5)


# ---------------------------------------------------------------------------
# Cumulative dose with per-course recovery (not chained)
# ---------------------------------------------------------------------------
def test_recovery_reduces_only_its_own_course():
    assert effective_bed(80.0, 25) == pytest.approx(60.0)
    assert effective_bed(80.0, 0) == pytest.approx(80.0)
    assert effective_bed(80.0, None) == pytest.approx(80.0)  # planned course = 100%


def test_two_courses_formula():
    # BED_RT1 (1 - R) + BED_RT2, α/β = 2
    courses = [course(30, 10, recovery=25), course(20, 5)]
    expected_bed = 75.0 * 0.75 + 60.0
    assert cumulative_bed(courses, 2.0) == pytest.approx(expected_bed)
    assert cumulative_eqd2(courses, 2.0) == pytest.approx(expected_bed / 2)


def test_three_courses_are_not_chained():
    # RT1 60% at RT3, RT2 30% at RT3: each recovery applies only to its course
    courses = [course(30, 10, recovery=60), course(20, 5, recovery=30), course(16, 2)]
    bed1, _, _ = biology_calculation(30, 10, 2.0)
    bed2, _, _ = biology_calculation(20, 5, 2.0)
    bed3, _, _ = biology_calculation(16, 2, 2.0)
    expected = bed1 * 0.4 + bed2 * 0.7 + bed3
    assert cumulative_bed(courses, 2.0) == pytest.approx(expected)


def test_cumulative_is_sum_of_courses_without_recovery():
    courses = [course(30, 10, 0), course(20, 5, 0), course(16, 2, 0), course(12, 3)]
    assert cumulative_bed(courses, 3.0) == pytest.approx(
        sum(biology_calculation(c["total_dose"], c["fractions"], 3.0)[0] for c in courses))


def test_recovery_order_issues():
    assert recovery_order_issues([50, 30]) == []
    assert recovery_order_issues([50, 50]) == []
    assert recovery_order_issues([30, 50]) == [(1, 2)]
    assert recovery_order_issues([20, 30, 10]) == [(1, 2)]
    assert recovery_order_issues([20, None, 30]) == [(1, 3)]


def test_eqd2_from_bed():
    assert eqd2_from_bed(120.0, 2.0) == pytest.approx(60.0)


# ---------------------------------------------------------------------------
# Traffic light
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("ratio, expected", [
    (0.5, "within"), (0.8999, "within"), (0.9, "borderline"),
    (0.9999, "borderline"), (1.0, "above"), (1.5, "above"),
])
def test_classify_ratio(ratio, expected):
    assert classify_ratio(ratio) == expected


# ---------------------------------------------------------------------------
# Inverse calculation and dose budget
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("ab", [2.0, 3.0, 10.0])
@pytest.mark.parametrize("fx", [1, 3, 5, 10, 25])
@pytest.mark.parametrize("bed_budget", [10.0, 40.0, 100.0])
@pytest.mark.parametrize("use_lql", [False, True])
def test_max_physical_dose_is_inverse_of_bed(ab, fx, bed_budget, use_lql):
    dose = max_physical_dose(bed_budget, fx, ab, use_lql)
    bed, _, _ = biology_calculation(dose, fx, ab, use_lql)
    assert bed == pytest.approx(bed_budget, rel=1e-9)


def test_max_physical_dose_no_budget():
    assert max_physical_dose(0, 5, 3) == 0.0
    assert max_physical_dose(-10, 5, 3) == 0.0


def test_dose_budget_spinal_cord():
    # Constraint 67.75 Gy EQD2 (α/β 2); RT1 45 Gy/25 fx without recovery
    previous = [course(45, 25, recovery=0)]
    result = dose_budget(previous, 67.75, 2.0, [1, 10])
    assert result["previous_eqd2"] == pytest.approx(42.75)
    assert result["budget_eqd2"] == pytest.approx(25.0)
    for row in result["rows"]:
        n = row["fractions"]
        # Entering the maximum doses keeps the cumulative dose in the stated zone
        green = cumulative_eqd2(previous + [course(row["max_green"], n)], 2.0) / 67.75
        limit = cumulative_eqd2(previous + [course(row["max_limit"], n)], 2.0) / 67.75
        assert classify_ratio(green) == "within"
        assert classify_ratio(limit) in ("within", "borderline")
        # ...and 0.01 Gy more crosses the boundary
        assert cumulative_eqd2(previous + [course(row["max_limit"] + 0.01, n)], 2.0) > 67.75 - 1e-3


def test_dose_budget_exhausted():
    previous = [course(80, 25, recovery=0)]
    result = dose_budget(previous, 67.75, 2.0, [1, 5])
    assert result["budget_eqd2"] < 0
    assert result["rows"] == []


def test_dose_budget_uses_recovery():
    no_rec = dose_budget([course(45, 25, 0)], 67.75, 2.0, [5])
    rec = dose_budget([course(45, 25, 50)], 67.75, 2.0, [5])
    assert rec["budget_eqd2"] > no_rec["budget_eqd2"]
    assert rec["rows"][0]["max_limit"] > no_rec["rows"][0]["max_limit"]


# ---------------------------------------------------------------------------
# Clinical data sanity checks
# ---------------------------------------------------------------------------
def test_clinical_data_values():
    for organ, data in clinical_data.items():
        assert 0 < data["ab"] <= 20, organ
        assert data["source"], organ


def test_reirradiation_constraints_values():
    for organ, c in reirradiation_constraints.items():
        assert organ in clinical_data, f"{organ} missing from clinical_data"
        assert c["eqd2"] > 0 and c["ab"] > 0, organ
        for key in ("metric", "source", "note", "evidence"):
            assert c[key], (organ, key)
        assert date.fromisoformat(c["reviewed"]) >= date(2026, 12, 28), organ
        if "normal_limit" in c:
            normal = applicable_constraint(c, "short")
            assert normal["reviewed"] == NORMAL_LIMITS_REVIEWED, organ
            assert applicable_constraint(c, "reirradiation")["reviewed"] == CONSTRAINTS_REVIEWED
    for organ, data in clinical_data.items():
        assert ("limit_reviewed" in data) == (data["limit"] is not None), organ


def test_validated_constraint_values():
    # Values validated by the user (Dec 2026)
    assert reirradiation_constraints["Spinal Cord"]["eqd2"] == 67.75
    assert reirradiation_constraints["Brachial Plexus"]["eqd2"] == 85.0
    assert reirradiation_constraints["Bronchial Tree / Trachea"]["eqd2"] == 110.0
    for organ in ("Rectum", "Sigmoid", "Colon"):
        assert reirradiation_constraints[organ]["eqd2"] == 100.0
    assert reirradiation_constraints["Small Bowel"]["eqd2"] == 90.0
    for organ in ("Stomach", "Duodenum"):
        c = reirradiation_constraints[organ]
        assert (c["eqd2"], c["metric"], c["ab"]) == (80.0, "D0.1cc", 3.0)
    assert reirradiation_constraints["Bladder"]["eqd2"] == 110.0
    assert reirradiation_constraints["Brain (Healthy Tissue)"]["eqd2"] == 100.0


def test_sacral_plexus_constraint():
    # Value chosen by the user (Dec 2026): Smith et al. 2020, D0.1cc 74.4 Gy EQD2, α/β = 2 Gy
    c = reirradiation_constraints["Sacral Plexus"]
    assert (c["eqd2"], c["metric"], c["ab"]) == (74.4, "D0.1cc", 2.0)
    assert clinical_data["Sacral Plexus"]["ab"] == 2.0


def test_reirradiation_types():
    assert len(reirradiation_types) == 4
    cumulative = {name for name, t in reirradiation_types.items() if t["cumulative"]}
    assert cumulative == {"Re-irradiation Type 1", "Re-irradiation Type 2"}


# --- Valores de recuperación publicados ---
from radcalc import months_to_planned, published_recovery  # noqa: E402
from clinical_data import recovery_references  # noqa: E402


def test_months_to_planned():
    assert months_to_planned([12, 6]) == [18, 6]
    assert months_to_planned([None, 6]) == [None, 6]
    assert months_to_planned([12]) == [12]


@pytest.mark.parametrize("months, expected", [
    (None, None), (3, None), (6, 25), (11, 25), (12, 50), (40, 50),
])
def test_published_recovery_rule_of_thumb(months, expected):
    assert published_recovery([(6, 25), (12, 50)], months) == expected


@pytest.mark.parametrize("months, expected", [(11, None), (12, 76), (30, 85), (36, 100)])
def test_published_recovery_ang(months, expected):
    ang = recovery_references["Spinal Cord"]["references"][1]["points"]
    assert published_recovery(ang, months) == expected


def test_recovery_references_valid():
    for organ, data in recovery_references.items():
        for ref in data["references"]:
            assert ref["source"] and ref["points"]
            for months, pct in ref["points"]:
                assert months > 0 and 0 <= pct <= 100


def test_recovery_guide_covers_every_organ_at_risk():
    from clinical_data import clinical_data, recovery_guide
    not_organs = {"OARs (General)", "Tumor (General)", "Prostate (Tumor)", "Breast (Tumor)",
                  "Lung (NSCLC)"}
    assert set(recovery_guide) == set(clinical_data) - not_organs
    for guide in recovery_guide.values():
        assert (guide["value"] is None) == (guide["source"] is None)
        assert guide["evidence"] and guide["reviewed"]


def test_normal_limits():
    # Proposed to the user (Dec 2026); pelvic values already chosen by him
    normal = {organ: c["normal_limit"]["eqd2"] for organ, c in reirradiation_constraints.items()
              if "normal_limit" in c}
    assert normal == {
        "Spinal Cord": 50, "Brainstem": 54, "Optic Nerve / Chiasm": 55, "Temporal Lobe": 65,
        "Brain (Healthy Tissue)": 60, "Brachial Plexus": 66, "Mandible": 70, "Esophagus": 60,
        "Bronchial Tree / Trachea": 69, "Stomach": 60, "Duodenum": 60, "Liver": 30, "Heart": 20,
        "Lung (Healthy Tissue)": 20, "Kidney": 18,
        "Sacral Plexus": 67, "Rectum": 80, "Sigmoid": 80, "Colon": 80, "Small Bowel": 70,
        "Bladder": 80, "Aorta": 76, "Chest Wall / Skin": 76, "Carotid Artery": 76,
    }
    assert set(reirradiation_constraints) == set(normal)
    for organ, value in normal.items():
        c = reirradiation_constraints[organ]
        assert value <= c["eqd2"] and c["normal_limit"]["source"] and c["normal_limit"]["evidence"]
        assert ("min_interval_months" in c) == (value < c["eqd2"])


@pytest.mark.parametrize("previous, expected", [
    ([(45, 6, 0)], "reirradiation"),
    ([(45, 5, 0)], "short"),
    ([(45, None, 0)], "pending"),
    ([(45, None, 50)], "pending"),
    ([(45, 24, 25)], "recovery"),
    ([(0, None, 0)], "first"),
    ([(45, 24, 0), (30, 5, 0)], "short"),          # the most recent one decides
    ([(45, 24, 0), (0, 3, 50)], "reirradiation"),  # no dose to the organ: does not count
    ([(45, 24, 0), (30, None, 0)], "pending"),
    ([(45, None, 0), (30, 8, 0)], "reirradiation"),
    ([(45, 12, 0), (30, 13, 0)], "order"),         # impossible: the most recent one is further
    ([(45, 12, 0), (0, 13, 0)], "order"),          # also without dose to the organ
    ([(45, 12, 0), (30, None, 0), (20, 13, 0)], "order"),
    ([(45, 12, 0), (30, 12, 0)], "reirradiation"),
])
def test_limit_choice(previous, expected):
    from clinical_data import applicable_constraint, last_interval, limit_choice, limit_notice
    cord = reirradiation_constraints["Spinal Cord"]
    choice = limit_choice(cord, previous)
    assert choice == expected
    limit = applicable_constraint(cord, choice)
    value = {"pending": None, "order": None, "reirradiation": 67.75}.get(expected, 50.0)
    assert (limit and limit["eqd2"]) == value
    notice = limit_notice(cord, choice, last_interval(previous))
    assert notice is None if value is None else f"Limit in use: {value:g} Gy" in notice


def test_same_or_missing_normal_limit_needs_no_months():
    from clinical_data import limit_choice
    aorta = {k: v for k, v in reirradiation_constraints["Aorta"].items()
             if k not in ("normal_limit", "min_interval_months")}
    for constraint in (reirradiation_constraints["Liver"], aorta):
        assert limit_choice(constraint, [(20, None, 0)]) is None


def test_michigan_template_matches_appendix_e2():
    from clinical_data import recovery_guide
    common = "10% from 3 months, 25% from 6 months, 50% from 12 months"
    assert recovery_guide["Spinal Cord"]["michigan"] == f"{common} (limit: 50 Gy)"
    assert recovery_guide["Rectum"]["michigan"] == f"{common} (limit: 80 Gy)"
    # Organs with their own percentages in the original table
    assert recovery_guide["Small Bowel"]["michigan"].startswith("25% from 6 months, 50% after 3 years")
    assert recovery_guide["Duodenum"]["michigan"].startswith("10% from 6 months, 25% from 12 months")
    assert recovery_guide["Kidney"]["michigan"].startswith("0%")
    missing = {organ for organ, guide in recovery_guide.items() if guide["michigan"] is None}
    assert missing == {"Brain (Healthy Tissue)", "Temporal Lobe", "Sigmoid", "Parotid Glands",
                       "Carotid Artery", "Mandible"}


def test_every_first_course_limit_has_a_source():
    for organ, data in clinical_data.items():
        assert (data["limit"] is None) == ("limit_source" not in data), organ
    # El límite de médula de la comparación es el mismo que el normal de reirradiación
    assert clinical_data["Spinal Cord"]["limit"] == 50.0
    assert reirradiation_constraints["Spinal Cord"]["normal_limit"]["eqd2"] == 50.0
    # Aprobado por Luis (30 dic 2026): semáforo en la comparación con el límite normal de reirradiación.
    # La carótida queda sin él, porque su valor está extrapolado de los grandes vasos
    for organ, limit in (("Temporal Lobe", 65.0), ("Mandible", 70.0)):
        assert clinical_data[organ]["limit"] == limit
        assert reirradiation_constraints[organ]["normal_limit"]["eqd2"] == limit
    assert clinical_data["Carotid Artery"]["limit"] is None


def test_alpha_beta_approved_from_references():
    # Aprobados por Luis (29 dic 2026)
    ab = {organ: data["ab"] for organ, data in clinical_data.items()}
    assert (ab["Brainstem"], ab["Optic Nerve / Chiasm"], ab["Breast (Tumor)"]) == (2.0, 2.0, 3.5)
    assert not any("QUANTEC" in d["source"] or "Late-effect" in d["source"] for d in clinical_data.values())


@pytest.mark.parametrize("organ", [o for o, c in reirradiation_constraints.items()
                                   if "min_interval_months" in c])
@pytest.mark.parametrize("first", [(5, 5), (8, 1), (30, 10), (45, 25), (50, 25)])
def test_dose_budget_agrees_with_the_traffic_light(organ, first):
    """The maximum doses never give a worse light than the one they are shown for."""
    limit = reirradiation_constraints[organ]
    previous = [{"name": "RT1", **course(*first, recovery=0)}]
    caps = planned_dose_caps(limit, "reirradiation", previous)
    result = dose_budget(previous, limit["eqd2"], limit["ab"], [1, 3, 5, 10, 25, 40], caps=caps)
    for row in result["rows"]:
        for field in ("max_green", "max_limit"):
            planned = {"name": "RT2", **course(row[field], row["fractions"])}
            above, conditions = course_checks(limit, "reirradiation", [*previous, planned])
            assert above is None
            if field == "max_green" and row[field] > 0:
                assert conditions == []
        assert row["max_green"] <= row["max_limit"]


def test_cord_conditions_at_their_boundary():
    cord = reirradiation_constraints["Spinal Cord"]

    def conditions(*courses):
        named = [{"name": f"RT{i}", **course(*c)} for i, c in enumerate(courses, start=1)]
        return course_checks(cord, "reirradiation", named)[1]

    assert conditions((49, 24.5), (10, 10)) == []           # 98 Gy₂ exactos
    assert "RT1 gives 100.00 Gy₂" in conditions((50, 25), (10, 10))[0]
    assert conditions((8, 1), (8, 1)) == []                 # 50% exacto
    assert "36.00 Gy, 64.3%" in conditions((8, 1), (18, 3))[0]
    assert conditions((45, 25), (30, 10)) == []             # más de 5 fracciones: no es SBRT
    # Con la suma dentro del límite normal (50 Gy) no aplican
    assert conditions((25, 25), (20, 5)) == []              # 48.75 Gy: 30 Gy, 61.5% del total
    assert conditions((20, 10), (20, 5)) == []              # 50 Gy exactos
    assert "30.00 Gy, 59.8%" in conditions((20.1, 10), (20, 5))[0]
    assert course_checks(cord, "short", [{"name": "RT1", **course(60, 30)},
                                         {"name": "RT2", **course(60, 30)}]) == (None, [])
