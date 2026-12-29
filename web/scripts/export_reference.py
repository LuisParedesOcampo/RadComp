"""
Exports what the web app takes from the Python version of RadComp:

- src/data/clinical-data.json   organs, constraints and texts, from clinical_data.py
- tests/fixtures/radcalc.json   results of the calculation core (radcalc.py)
- tests/fixtures/app.json       values displayed by the Streamlit app (main.py) and
                                the texts of its PDF report (pdf_report.py)

The web tests compare the TypeScript results with these files.

    python web/scripts/export_reference.py           # regenerate
    python web/scripts/export_reference.py --check   # fail if they are out of date
"""
import json
import logging
import multiprocessing
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
ROOT = WEB.parent
sys.path.insert(0, str(ROOT))

import clinical_data as cd  # noqa: E402
import pdf_report  # noqa: E402
import radcalc as rc  # noqa: E402
from case_io import build_case, months_key  # noqa: E402

VERDICTS = {
    "Within the limit in use (model-based)": "within",
    "Borderline cumulative dose – caution advised": "borderline",
    "Above the limit in use – high risk": "above",
    "Planned course above the normal limit – high risk": "above",
    "Conditions of the limit not met – caution advised": "borderline",
}
BUDGET_FX = [1, 3, 5, 10, 15, 25]


class Rng:
    """Only uses random(), whose sequence is stable across Python versions."""

    def __init__(self, seed):
        self._random = random.Random(seed).random

    def pick(self, items):
        return items[int(self._random() * len(items))]

    def between(self, low, high, decimals=2):
        return round(low + self._random() * (high - low), decimals)


def clinical():
    return {
        "organs": cd.clinical_data,
        "constraints": cd.reirradiation_constraints,
        "types": cd.reirradiation_types,
        "recoveryReferences": cd.recovery_references,
        "recoveryNoConsensus": cd.RECOVERY_NO_CONSENSUS,
        "recoveryConstraintCaution": cd.RECOVERY_CONSTRAINT_CAUTION,
        "recoveryGuide": cd.recovery_guide,
        "recoveryGuideNotice": cd.RECOVERY_GUIDE_NOTICE,
        "recoveryGuideTitle": cd.RECOVERY_GUIDE_TITLE,
        "michiganNotice": cd.MICHIGAN_NOTICE,
        "shortIntervalNote": cd.SHORT_INTERVAL_NOTE,
        "intervalPending": cd.INTERVAL_PENDING,
        "meanDoseNotice": cd.MEAN_DOSE_NOTICE,
    }


def random_courses(rng, max_dose):
    n = rng.pick([2, 2, 2, 3, 3, 4, 5, 6])
    courses = []
    for i in range(n):
        fractions = rng.pick([1, 2, 3, 5, 5, 8, 10, 15, 20, 25, 30])
        top = max_dose if fractions >= 10 else max_dose / 2
        courses.append({
            "total_dose": rng.between(0.5, top, rng.pick([0, 1, 2])),
            "fractions": fractions,
            "use_lql": rng.pick([False, True]),
            "recovery_percentage": None if i == n - 1 else rng.pick([0, 0, 10, 25, 50, 75, 100]),
        })
    return courses


def core():
    rng = Rng(20261224)
    ratios = [0.5, 1.5, 2.0, 2.1, 3.0, 4.0, 10.0, 20.0]
    bed, inverse, cases = [], [], []
    for _ in range(600):
        args = [rng.between(0, 90), rng.pick([1, 2, 3, 5, 8, 10, 15, 25, 35]),
                rng.pick(ratios), rng.pick([False, True])]
        bed.append({"args": args, "result": rc.biology_calculation(*args)})
        args = [rng.between(-10, 250), *args[1:]]
        inverse.append({"args": args, "result": rc.max_physical_dose(*args)})
    for _ in range(400):
        courses = random_courses(rng, 60)
        ab, limit = rng.pick(ratios), rng.pick([67.75, 74.4, 95.0, 110.0, 130.0])
        eqd2 = rc.cumulative_eqd2(courses, ab)
        cases.append({
            "courses": courses, "ab": ab, "limit": limit,
            "bed": rc.cumulative_bed(courses, ab), "eqd2": eqd2,
            "class": rc.classify_ratio(eqd2 / limit),
            "orderIssues": rc.recovery_order_issues(
                [c["recovery_percentage"] for c in courses[:-1]]),
            "budget": rc.dose_budget(courses[:-1], limit, ab, BUDGET_FX, courses[-1]["use_lql"]),
        })
    # Rounding: random values plus exact ties (x.125, x.25...), which Python rounds to even
    numbers = [rng.between(0, 300, 6) for _ in range(300)] + [i / 8 for i in range(1, 80)]
    return {
        "bed": bed, "maxDose": inverse, "cases": cases,
        "format": [{"value": v, "f1": f"{v:.1f}", "f2": f"{v:.2f}"} for v in numbers],
    }


def random_months(rng, n):
    """Months to the planned course: mostly complete and in order, as a person enters them."""
    months = [rng.pick([1, 3, 5, 6, 9, 12, 18, 30, 60]) for _ in range(n)]
    if rng.pick([True, True, True, True, False]):
        months.sort(reverse=True)
    if rng.pick([True, False, False, False]):
        months[rng.pick(range(n))] = None
    return months


def app_inputs():
    rng = Rng(7)
    types = list(cd.reirradiation_types)
    inputs = [
        # Case of the validated abstract, without and with LQL
        {"organ": "Spinal Cord", "ab": 2.0, "type": types[0], "months": [12],
         "courses": [{"total_dose": 30.0, "fractions": 10, "use_lql": False, "recovery_percentage": 0},
                     {"total_dose": 14.0, "fractions": 1, "use_lql": lql, "recovery_percentage": None}]}
        for lql in (False, True)
    ]
    for organ, data in cd.clinical_data.items():
        for k in range(5):
            courses = random_courses(rng, 60 if k % 2 else 40)
            inputs.append({
                "organ": organ,
                "ab": data["ab"] if k < 3 else rng.between(0.5, 12, 1),
                "type": types[k % 2] if k < 4 else rng.pick(types),
                "months": random_months(rng, len(courses) - 1),
                "courses": courses,
            })
    # Planned dose at the maximum given by the dose budget: borderline, next to the limit
    for organ, limit in cd.reirradiation_constraints.items():
        dose = 45.0 if limit["eqd2"] > 50 else 15.0  # must leave some budget (liver: 30 Gy mean)
        first = {"total_dose": dose, "fractions": 25, "use_lql": False, "recovery_percentage": 0}
        budget = rc.dose_budget([first], limit["eqd2"], limit["ab"], [5])
        planned = {"total_dose": budget["rows"][0]["max_limit"], "fractions": 5,
                   "use_lql": False, "recovery_percentage": None}
        inputs.append({"organ": organ, "ab": cd.clinical_data[organ]["ab"], "type": types[0],
                       "months": [12], "courses": [first, planned]})
    # What the sum does not show: the planned course on its own and the conditions of the cord limit
    for organ, first, planned in [
        ("Esophagus", (5, 5), (80, 40)), ("Small Bowel", (5, 5), (75, 38)),
        ("Brain (Healthy Tissue)", (5, 5), (70, 35)), ("Spinal Cord", (5, 5), (56, 28)),
        ("Spinal Cord", (60, 30), (5, 5)), ("Spinal Cord", (8, 1), (18, 3)),
        ("Spinal Cord", (8, 1), (8, 1)), ("Spinal Cord", (45, 25), (10, 1)),
        ("Spinal Cord", (20, 5), (20, 5)), ("Spinal Cord", (45, 25), (10, 10)),
        ("Spinal Cord", (25, 25), (20, 5)), ("Spinal Cord", (49.5, 25), (0, 1)),
    ]:
        inputs.append({"organ": organ, "ab": cd.clinical_data[organ]["ab"], "type": types[0],
                       "months": [14], "courses": [
                           {"total_dose": float(dose), "fractions": fractions, "use_lql": True,
                            "recovery_percentage": recovery}
                           for (dose, fractions), recovery in ((first, 0), (planned, None))]})
    return inputs


def add_report_fields(inputs):
    for i, case in enumerate(inputs):
        case["case_id"] = f"case-{i:03}" if i % 4 else ""
        case["notes"] = ["", "Recovery of 25% agreed.\nReviewed.", "Año ≥ 1, α/β “late” – ok"][i % 3]
        case["techniques"] = [["", "VMAT", "SBRT"][(i + k) % 3] for k in range(len(case["courses"]))]
        case["metric"] = "D2cc" if i % 5 == 0 else ""
    return inputs


def record_report(data):
    """Texts of the PDF report, in order: titles, paragraphs and table cells."""
    from fpdf.table import Row
    texts = []
    original = pdf_report._section, pdf_report._paragraph, Row.cell

    def section(pdf, title):
        texts.append(pdf_report._txt(title))
        original[0](pdf, title)

    def paragraph(pdf, text, *args, **kwargs):
        texts.append(pdf_report._txt(text))
        original[1](pdf, text, *args, **kwargs)

    def cell(row, text="", *args, **kwargs):
        texts.append(text)
        return original[2](row, text, *args, **kwargs)

    pdf_report._section, pdf_report._paragraph, Row.cell = section, paragraph, cell
    try:
        pdf_report.build_reirradiation_pdf(data)
    finally:
        pdf_report._section, pdf_report._paragraph, Row.cell = original
    return texts


def session_state(case):
    state = {"organ": case["organ"], f"ab_{case['organ']}": case["ab"],
             "n_courses": len(case["courses"]), "reirradiation_type": case["type"]}
    for i, course in enumerate(case["courses"], start=1):
        suffix = {1: "a", 2: "b"}.get(i, str(i))
        state[f"dose_{suffix}"] = float(course["total_dose"])
        state[f"frac_{suffix}"] = course["fractions"]
        state[f"lql_{suffix}"] = course["use_lql"]
        if course["recovery_percentage"] is not None:
            state[f"recovery_{i}"] = course["recovery_percentage"]
    for i, months in enumerate(case["months"], start=1):
        state[months_key(i, len(case["courses"]))] = months
    for i, technique in enumerate(case.get("techniques", []), start=1):
        state[f"technique_{i}"] = technique
    if case.get("metric"):
        state[f"dose_metric_{case['organ']}"] = case["metric"]
    state["case_id"] = case.get("case_id", "")
    state["clinical_notes"] = case.get("notes", "")
    return state


def comparison_inputs():
    rng = Rng(11)
    inputs = []
    for organ, data in cd.clinical_data.items():
        for ab in (data["ab"], rng.between(0.5, 12, 1)):
            schedules = [{k: c[k] for k in ("total_dose", "fractions", "use_lql")}
                         for c in random_courses(rng, 70)]
            inputs.append({"organ": organ, "ab": ab, "schedules": schedules})
    return inputs


def comparison_state(case):
    state = {"mode": "Standard Comparison", "organ": case["organ"],
             f"ab_{case['organ']}": case["ab"], "n_schedules": len(case["schedules"])}
    for i, schedule in enumerate(case["schedules"], start=1):
        suffix = {1: "a", 2: "b"}.get(i, str(i))
        state[f"dose_{suffix}"] = float(schedule["total_dose"])
        state[f"frac_{suffix}"] = schedule["fractions"]
        state[f"lql_{suffix}"] = schedule["use_lql"]
    return state


def open_app(state):
    """Runs the real Streamlit app with the given values."""
    logging.disable(logging.WARNING)
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "main.py"), default_timeout=60)
    at.secrets["GOOGLE_ANALYTICS_ID"] = ""
    for key, value in state.items():
        at.session_state[key] = value
    at.run()
    if at.exception:
        raise RuntimeError(f"{state}: {at.exception}")
    return at


def displayed_metrics(at):
    return [[m.label, m.value, m.delta] for m in at.metric]


def offered_lql(at, count):
    return [i for i in range(1, count + 1)
            if any(c.key == f"lql_{ {1: 'a', 2: 'b'}.get(i, i)}" for c in at.checkbox)]


def run_comparison(case):
    """What the app displays in Standard Comparison mode."""
    at = open_app(comparison_state(case))
    return {
        "input": case,
        "metrics": displayed_metrics(at),
        "lqlOffered": offered_lql(at, len(case["schedules"])),
        "limit": next(c.value for c in at.sidebar.caption if "uggested" in c.value),
    }


def run_app(case):
    """What the app displays in Re-irradiation mode, and the texts of its PDF report."""
    # The app calls this function with the values on screen when the PDF is available
    reports = []
    build = pdf_report.build_reirradiation_pdf
    pdf_report.build_reirradiation_pdf = lambda data: reports.append(data) or b"%PDF"
    try:
        at = open_app(session_state(case))
    finally:
        pdf_report.build_reirradiation_pdf = build
    warnings = [w.value for w in at.warning]
    boxes = [e.value for e in [*at.success, *at.warning, *at.error]]
    return {
        "input": case,
        "metrics": displayed_metrics(at),
        "formula": next(m.value for m in at.markdown if m.value.startswith("**How the cumulative")),
        "class": next((VERDICTS[b] for b in boxes if b in VERDICTS), None),
        "budgetExhausted": any("No dose budget left" in e.value for e in at.error),
        "budgetRows": [list(row) for row in at.dataframe[0].value.values.tolist()]
        if at.dataframe else [],
        "lqlOffered": offered_lql(at, len(case["courses"])),
        "orderWarning": any("Recovery of a more recent course" in w for w in warnings),
        "shortIntervalWarning": next((w.replace("⚠️ ", "") for w in warnings
                                      if "shorter than 6 months" in w), None),
        "limitNotice": next((e.value for e in at.info if e.value.startswith("Limit in use:")), None),
        "courseNotices": [w.replace("⚠️ ", "") for w in warnings
                          if " on its own gives " in w or "The re-irradiation limit was reported" in w
                          or "For SBRT re-irradiation (1 to" in w],
        "monthsWarning": next((e.value.replace("⛔ ", "") for e in at.error if "Check the months:" in e.value), None),
        "published": [c.value.replace("📖 ", "") for c in at.main.caption
                      if "Published values for" in c.value],
        "report": record_report(reports[0]) if reports else None,
    }


def app():
    inputs = add_report_fields(app_inputs())
    # AppTest replaces __main__, so the workers need functions from an importable module
    import export_reference as worker
    with ProcessPoolExecutor(mp_context=multiprocessing.get_context("spawn")) as pool:
        results = list(pool.map(worker.run_app, inputs, chunksize=8))
        comparisons = list(pool.map(worker.run_comparison, comparison_inputs(), chunksize=8))
    state = session_state(inputs[1]) | {"case_id": "case-01", "clinical_notes": "Año ≥ 1",
                                        "technique_1": "VMAT"}
    saved = json.loads(build_case(state, "Re-irradiation", "Spinal Cord", 2))
    saved["saved_at"] = "2026-12-24T12:00:00"
    first = comparison_inputs()[0]
    saved_comparison = json.loads(build_case(comparison_state(first), "Standard Comparison",
                                             first["organ"], len(first["schedules"])))
    return {"cases": results, "comparisons": comparisons,
            "savedCase": saved, "savedComparison": saved_comparison | {"saved_at": saved["saved_at"]}}


def main():
    outputs = {
        WEB / "src/data/clinical-data.json": (clinical(), 2),
        WEB / "tests/fixtures/radcalc.json": (core(), None),
        WEB / "tests/fixtures/app.json": (app(), None),
    }
    stale = []
    for path, (data, indent) in outputs.items():
        text = json.dumps(data, ensure_ascii=False, indent=indent) + "\n"
        if "--check" in sys.argv:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(text, encoding="utf-8")
    if stale:
        sys.exit("Out of date, run python web/scripts/export_reference.py: " + ", ".join(stale))


if __name__ == "__main__":
    main()
