"""
Save and load a RadComp case as JSON (no Streamlit, testable).

The case file holds the inputs only (organ, alpha/beta, courses, recovery,
classification and report fields). Results are always recalculated when the
case is loaded, so a file can never carry stale numbers.
"""
import json
from datetime import datetime

from radcalc import months_to_planned

CASE_FORMAT = "radcomp-case"
CASE_VERSION = 1
MODES = ("Re-irradiation", "Standard Comparison")
MIN_COURSES = 2
MAX_COURSES = 6


class CaseError(ValueError):
    """The uploaded file is not a valid RadComp case."""


# --- Session state keys used by the app widgets ---------------------------

def course_key(index: int, field: str) -> str:
    # RT1/RT2 keep the original keys (dose_a, dose_b...) of the standard mode
    suffix = {1: "a", 2: "b"}.get(index, str(index))
    return f"{field}_{suffix}"


def ab_key(organ: str) -> str:
    return f"ab_{organ}"


def dose_metric_key(organ: str) -> str:
    return f"dose_metric_{organ}"


def months_key(index: int, n_courses: int) -> str:
    # Meses hasta el curso planificado: si cambia el número de cursos, se piden de nuevo
    return f"months_{index}_of_{n_courses}"


def counter_key(mode: str) -> str:
    return "n_courses" if mode == "Re-irradiation" else "n_schedules"


# --- Build ---------------------------------------------------------------

def build_case(state, mode: str, organ: str, n_courses: int, defaults=None) -> str:
    """
    JSON text of the current case. `state` is a mapping (st.session_state);
    `defaults` gives values for keys the app has not created yet.
    """
    defaults = defaults or {}

    def get(key):
        if key in state:
            return state[key]
        return defaults.get(key)

    courses = []
    for i in range(1, n_courses + 1):
        courses.append({
            "total_dose": get(course_key(i, "dose")),
            "fractions": get(course_key(i, "frac")),
            "lql": bool(get(course_key(i, "lql")) or False),
        })
    case = {
        "format": CASE_FORMAT,
        "version": CASE_VERSION,
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "mode": mode,
        "organ": organ,
        "alpha_beta": get(ab_key(organ)),
        "courses": courses,
    }
    if mode == "Re-irradiation":
        for i, course in enumerate(courses, start=1):
            course["technique"] = get(f"technique_{i}") or ""
        case["recovery_percentages"] = [get(f"recovery_{i}") or 0
                                        for i in range(1, n_courses)]
        case["reirradiation_type"] = get("reirradiation_type")
        case["months_to_planned"] = [get(months_key(i, n_courses))
                                     for i in range(1, n_courses)]
        case["report"] = {
            "case_id": get("case_id") or "",
            "dose_metric": get(dose_metric_key(organ)) or "",
            "notes": get("clinical_notes") or "",
        }
    return json.dumps(case, indent=2, ensure_ascii=False)


# --- Load ----------------------------------------------------------------

def _number(value, name, errors, minimum=None, maximum=None, integer=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        errors.append(f"{name} must be a number.")
        return None
    if integer:
        if float(value) != int(value):
            errors.append(f"{name} must be a whole number.")
            return None
        value = int(value)
    else:
        value = float(value)
    if minimum is not None and value < minimum:
        errors.append(f"{name} must be ≥ {minimum}.")
    if maximum is not None and value > maximum:
        errors.append(f"{name} must be ≤ {maximum}.")
    return value


def _months(data, report, n, errors):
    """Months from each previous course to the planned one. Older files have the intervals
    between consecutive courses in the report instead."""
    older = "months_to_planned" not in data
    name = "intervals_months" if older else "months_to_planned"
    values = (report.get(name) if older else data[name]) or [None] * (n - 1)
    if not isinstance(values, list) or len(values) != n - 1:
        errors.append(f"{name} must have {n - 1} values.")
        return []
    label = "Interval" if older else "Months of RT"
    values = [None if months is None else
              _number(months, f"{label}{' ' if older else ''}{i}", errors, 0, integer=True)
              for i, months in enumerate(values, start=1)]
    return months_to_planned(values) if older and not errors else values


def _text(value, name, errors):
    if value is None:
        return ""
    if not isinstance(value, str):
        errors.append(f"{name} must be text.")
        return ""
    return value


def parse_case(raw, organs, reirradiation_types) -> dict:
    """
    Validate a case file and return the session state values to apply.
    Raises CaseError with every problem found.
    """
    try:
        data = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CaseError(f"The file is not valid JSON ({exc}).") from exc
    if not isinstance(data, dict) or data.get("format") != CASE_FORMAT:
        raise CaseError("The file is not a RadComp case.")
    if data.get("version") != CASE_VERSION:
        raise CaseError(f"Unsupported case version: {data.get('version')}.")

    errors = []
    mode = data.get("mode")
    if mode not in MODES:
        raise CaseError(f"Unknown calculation mode: {mode}.")
    organ = data.get("organ")
    if organ not in organs:
        raise CaseError(f"Unknown organ or tissue: {organ}.")

    courses = data.get("courses")
    if not isinstance(courses, list) or not MIN_COURSES <= len(courses) <= MAX_COURSES:
        raise CaseError(f"The case must have {MIN_COURSES} to {MAX_COURSES} courses.")
    n = len(courses)

    state = {
        "mode": mode,
        "organ": organ,
        ab_key(organ): _number(data.get("alpha_beta"), "Alpha/beta", errors, 0.5, 20.0),
        counter_key(mode): n,
    }
    for i, course in enumerate(courses, start=1):
        if not isinstance(course, dict):
            errors.append(f"Course {i} is not valid.")
            continue
        state[course_key(i, "dose")] = _number(course.get("total_dose"),
                                               f"Course {i} total dose", errors, 0.0)
        state[course_key(i, "frac")] = _number(course.get("fractions"),
                                               f"Course {i} fractions", errors, 1,
                                               integer=True)
        state[course_key(i, "lql")] = bool(course.get("lql", False))
        if mode == "Re-irradiation":
            state[f"technique_{i}"] = _text(course.get("technique"),
                                            f"Course {i} technique", errors)

    if mode == "Re-irradiation":
        recovery = data.get("recovery_percentages")
        if not isinstance(recovery, list) or len(recovery) != n - 1:
            errors.append(f"recovery_percentages must have {n - 1} values.")
        else:
            for i, pct in enumerate(recovery, start=1):
                state[f"recovery_{i}"] = _number(pct, f"Recovery of RT{i}", errors,
                                                 0, 100, integer=True)
        reirr_type = data.get("reirradiation_type")
        if reirr_type not in reirradiation_types:
            errors.append(f"Unknown re-irradiation classification: {reirr_type}.")
        else:
            state["reirradiation_type"] = reirr_type

        report = data.get("report") or {}
        if not isinstance(report, dict):
            errors.append("report is not valid.")
            report = {}
        for i, months in enumerate(_months(data, report, n, errors), start=1):
            state[months_key(i, n)] = months
        state["case_id"] = _text(report.get("case_id"), "Case identifier", errors)
        state[dose_metric_key(organ)] = _text(report.get("dose_metric"),
                                              "Dose metric", errors)
        state["clinical_notes"] = _text(report.get("notes"), "Notes", errors)

    if errors:
        raise CaseError(" ".join(errors))
    # Sin métrica guardada, la app vuelve a poner la del límite
    if not state.get(dose_metric_key(organ)):
        state.pop(dose_metric_key(organ), None)
    return state
