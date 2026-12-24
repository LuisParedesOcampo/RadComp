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
from case_io import build_case  # noqa: E402

VERDICTS = {
    "Within re-irradiation cumulative constraint (model-based)": "within",
    "Borderline cumulative dose – caution advised": "borderline",
    "Above re-irradiation cumulative constraint – high risk": "above",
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


def app_inputs():
    rng = Rng(7)
    types = list(cd.reirradiation_types)
    inputs = [
        # Case of the validated abstract, without and with LQL
        {"organ": "Spinal Cord", "ab": 2.0, "type": types[0], "intervals": [12],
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
                "intervals": [rng.pick([None, 3, 5, 6, 12, 30]) for _ in courses[1:]],
                "courses": courses,
            })
    # Planned dose at the maximum given by the dose budget: borderline, next to the limit
    for organ, limit in cd.reirradiation_constraints.items():
        first = {"total_dose": 45.0, "fractions": 25, "use_lql": False, "recovery_percentage": 0}
        budget = rc.dose_budget([first], limit["eqd2"], limit["ab"], [5])
        planned = {"total_dose": budget["rows"][0]["max_limit"], "fractions": 5,
                   "use_lql": False, "recovery_percentage": None}
        inputs.append({"organ": organ, "ab": cd.clinical_data[organ]["ab"], "type": types[0],
                       "intervals": [12], "courses": [first, planned]})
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
    for i, months in enumerate(case["intervals"], start=1):
        state[f"interval_{i}"] = months
    for i, technique in enumerate(case.get("techniques", []), start=1):
        state[f"technique_{i}"] = technique
    if case.get("metric"):
        state[f"dose_metric_{case['organ']}"] = case["metric"]
    state["case_id"] = case.get("case_id", "")
    state["clinical_notes"] = case.get("notes", "")
    return state


def run_app(case):
    """Runs the real Streamlit app with a case and collects what it displays."""
    logging.disable(logging.WARNING)
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "main.py"), default_timeout=60)
    at.secrets["GOOGLE_ANALYTICS_ID"] = ""
    state = session_state(case)
    for key, value in state.items():
        at.session_state[key] = value
    # The app calls this function with the values on screen when the PDF is available
    reports = []
    build = pdf_report.build_reirradiation_pdf
    pdf_report.build_reirradiation_pdf = lambda data: reports.append(data) or b"%PDF"
    try:
        at.run()
    finally:
        pdf_report.build_reirradiation_pdf = build
    if at.exception:
        raise RuntimeError(f"{case}: {at.exception}")
    warnings = [w.value for w in at.warning]
    boxes = [e.value for e in [*at.success, *at.warning, *at.error]]
    return {
        "input": case,
        "metrics": [[m.label, m.value, m.delta] for m in at.metric],
        "formula": next(m.value for m in at.markdown if m.value.startswith("**How the cumulative")),
        "class": next((VERDICTS[b] for b in boxes if b in VERDICTS), None),
        "budgetExhausted": any("No dose budget left" in e.value for e in at.error),
        "budgetRows": [list(row) for row in at.dataframe[0].value.values.tolist()]
        if at.dataframe else [],
        "lqlOffered": [i for i in range(1, len(case["courses"]) + 1)
                       if any(c.key == f"lql_{ {1: 'a', 2: 'b'}.get(i, i)}" for c in at.checkbox)],
        "orderWarning": any("Recovery of a more recent course" in w for w in warnings),
        "shortIntervalWarning": next((w.replace("⚠️ ", "") for w in warnings
                                      if "shorter than 6 months" in w), None),
        "published": [c.value.replace("📖 ", "") for c in at.sidebar.caption
                      if "Published values for" in c.value],
        "report": record_report(reports[0]) if reports else None,
    }


def app():
    inputs = add_report_fields(app_inputs())
    # AppTest replaces __main__, so the workers need run_app from an importable module
    from export_reference import run_app as worker
    with ProcessPoolExecutor(mp_context=multiprocessing.get_context("spawn")) as pool:
        results = list(pool.map(worker, inputs, chunksize=8))
    state = session_state(inputs[1]) | {"case_id": "case-01", "clinical_notes": "Año ≥ 1",
                                        "technique_1": "VMAT"}
    saved = json.loads(build_case(state, "Re-irradiation", "Spinal Cord", 2))
    saved["saved_at"] = "2026-12-24T12:00:00"
    return {"cases": results, "savedCase": saved}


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
