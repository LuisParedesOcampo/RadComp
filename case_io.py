"""
Save and load a RadComp case as JSON (no Streamlit, testable).

The case file holds the inputs only (organ, alpha/beta, courses, recovery,
classification and report fields). Results are always recalculated when the
case is loaded, so a file can never carry stale numbers.
"""
import json
from datetime import datetime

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


def long_interval_key(organ: str, n_courses: int) -> str:
    # Por órgano y número de cursos: si cambian, la pregunta de los 12 meses se repite
    return f"long_interval_{organ}_{n_courses}"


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
        case["interval_at_least_12_months"] = {"Yes": True, "No": False}.get(
            get(long_interval_key(organ, n_courses)))
        case["report"] = {
            "case_id": get("case_id") or "",
            "intervals_months": [get(f"interval_{i}") for i in range(1, n_courses)],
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

        # Los casos guardados antes de esta pregunta no la tienen: queda sin responder
        long_interval = data.get("interval_at_least_12_months")
        if long_interval is not None and not isinstance(long_interval, bool):
            errors.append("interval_at_least_12_months must be true, false or null.")
        else:
            state[long_interval_key(organ, n)] = {True: "Yes", False: "No"}.get(long_interval)

        report = data.get("report") or {}
        if not isinstance(report, dict):
            errors.append("report is not valid.")
            report = {}
        intervals = report.get("intervals_months") or [None] * (n - 1)
        if not isinstance(intervals, list) or len(intervals) != n - 1:
            errors.append(f"intervals_months must have {n - 1} values.")
        else:
            for i, months in enumerate(intervals, start=1):
                state[f"interval_{i}"] = (None if months is None else
                                          _number(months, f"Interval {i}", errors, 0,
                                                  integer=True))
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
