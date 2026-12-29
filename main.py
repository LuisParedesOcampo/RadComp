import re
from datetime import datetime
from functools import partial

import streamlit as st
import plotly.graph_objects as go

from pdf_report import build_reirradiation_pdf


# 1. Page Configuration (Metadata for SEO)
st.set_page_config(
    page_title="RadComp | Radiobiology Calculator for Medical Physics",
    page_icon="⚕️",
    layout="wide",
    menu_items={
        'About': "RadComp: A Radiotherapy clinical tool for BED , EQD2 and Reirradiation calculations based on QUANTEC and international standards."
    }
)

# INYECCIÓN DE GOOGLE ANALYTICS
# st.markdown no ejecuta <script>; st.html con unsafe_allow_javascript sí (Streamlit >= 1.52).
# El script se inyecta en el <head> de la página una sola vez por pestaña.
try:
    ga_id = st.secrets.get("GOOGLE_ANALYTICS_ID", None)
except FileNotFoundError:
    ga_id = None  # sin secrets.toml (ejecución local)

if ga_id and re.fullmatch(r"G-[A-Z0-9]+", str(ga_id)):
    st.html(
        f"""
        <script>
        (function () {{
            if (window.__radcompGA) return;
            window.__radcompGA = true;
            var s = document.createElement("script");
            s.async = true;
            s.src = "https://www.googletagmanager.com/gtag/js?id={ga_id}";
            document.head.appendChild(s);
            window.dataLayer = window.dataLayer || [];
            window.gtag = function () {{ window.dataLayer.push(arguments); }};
            window.gtag("js", new Date());
            window.gtag("config", "{ga_id}");
        }})();
        </script>
        """,
        unsafe_allow_javascript=True,
    )

st.title("⚕️ RadComp")
st.info("A Radiotherapy clinical tool for BED , EQD2  and Reirradiation calculations based on QUANTEC and international standards")
st.info(
    "🌐 **RadComp now has a web version:** "
    "[radcomp.reirradiation.workers.dev](https://radcomp.reirradiation.workers.dev/). "
    "Same calculations, on a computer or a phone, with no wait for the app to wake up. "
    "Cases saved here (JSON) can be opened there."
)

# Datos clínicos y núcleo de cálculo (sin Streamlit, con pruebas en tests/)
from clinical_data import (
    INTERVAL_PENDING,
    INTERVAL_QUESTION,
    SHORT_INTERVAL_NOTE,
    MEAN_DOSE_NOTICE,
    RECOVERY_CONSTRAINT_CAUTION,
    RECOVERY_NO_CONSENSUS,
    applicable_constraint,
    clinical_data,
    interval_conflict,
    interval_notice,
    recovery_limit_note,
    recovery_references,
    reirradiation_constraints,
    reirradiation_types,
)
from case_io import (
    CaseError,
    ab_key,
    build_case,
    course_key as _course_key,
    dose_metric_key,
    long_interval_key,
    parse_case,
)
from radcalc import (
    biology_calculation,
    classify_ratio,
    cumulative_bed,
    cumulative_eqd2,
    dose_budget as compute_dose_budget,
    effective_bed,
    eqd2_from_bed,
    months_to_planned as compute_months_to_planned,
    published_recovery,
    recovery_order_issues,
)

# -------------------------------------------------------------------------
# Sidebar
# -------------------------------------------------------------------------

# 3. Sidebar: Biological Configuration and Robustness Logic
# ===============================================================================
with st.sidebar:
    st.header("⚙️ Calculation Settings")

    # --- Guardar / cargar caso (JSON) ---
    # La carga va antes de crear los widgets para poder fijar sus valores.
    case_box = st.expander("💾 Save / load case (JSON)")
    with case_box:
        uploaded_case = st.file_uploader(
            "Load a saved case", type=["json"], key="case_upload",
            help="A JSON file saved with RadComp. All inputs are restored and "
                 "the results are recalculated.",
        )
        if uploaded_case is None:
            st.session_state.pop("_case_message", None)
        elif st.session_state.get("_loaded_case_file") != uploaded_case.file_id:
            st.session_state["_loaded_case_file"] = uploaded_case.file_id
            try:
                loaded_state = parse_case(uploaded_case.getvalue(), clinical_data,
                                          reirradiation_types)
            except CaseError as exc:
                st.session_state["_case_message"] = ("error", f"Case not loaded: {exc}")
            else:
                for state_key, state_value in loaded_state.items():
                    st.session_state[state_key] = state_value
                st.session_state["_case_message"] = (
                    "success", f"Case loaded from {uploaded_case.name}.")
        case_message = st.session_state.get("_case_message")
        if case_message:
            (st.error if case_message[0] == "error" else st.success)(case_message[1])

    mode = st.radio(
        "Calculation Mode",
        ["Re-irradiation", "Standard Comparison"],
        index=0,
        key="mode",
    )
    selection = st.selectbox(
        "Select Organ or Tissue Reference",
        list(clinical_data.keys()),
        key="organ",
    )

    # Default values from the database
    ab_default = clinical_data[selection]["ab"]
    source_ref = clinical_data[selection]["source"]
    limit_ref = clinical_data[selection]["limit"]
    limit_type_ref = clinical_data[selection]["limit_type"]
    limit_unit_ref = clinical_data[selection].get("limit_unit", "Gy")

    # Alpha/Beta Ratio Input with manual override detection
    # Una clave por órgano: al cambiar de órgano vuelve el valor de referencia
    st.session_state.setdefault(ab_key(selection), ab_default)
    ab_user = st.number_input(
        f"Alpha/Beta Ratio for {selection}",
        min_value=0.5,
        max_value=20.0,
        step=0.1,
        key=ab_key(selection),
        help="You can modify this value for custom calculations based on clinical criteria."
    )

    # Credibility and Traceability Logic
    if ab_user == ab_default:
        st.success(f"📚 **Reference Source:** {source_ref}")

    else:
        st.warning("⚠️ **Custom Value Applied**")
        st.info("The standard reference source no longer applies due to manual override.")

    reirr_constraint = reirradiation_constraints.get(selection)
    # Los límites de dosis media se destacan, porque los demás son de dosis máxima
    mean_dose_limit = (mode == "Re-irradiation" and reirr_constraint is not None
                       and reirr_constraint["metric"] == "Dmean")
    metric_name = (None if reirr_constraint is None else
                   "Dmean, MEAN dose" if mean_dose_limit else reirr_constraint["metric"])
    if mode == "Re-irradiation":
        if reirr_constraint is not None:
            st.caption(
                f"Re-irradiation cumulative constraint: {metric_name} "
                f"≤ {reirr_constraint['eqd2']} Gy EQD2 "
                f"(α/β = {reirr_constraint['ab']} Gy)"
                + (f" from {reirr_constraint['min_interval_months']} months and with 0% recovery, "
                   f"≤ {reirr_constraint['without_recovery']['eqd2']} Gy otherwise"
                   if "min_interval_months" in reirr_constraint else "")
            )
        else:
            st.caption("No re-irradiation-specific cumulative constraint available.")
    else:
        if limit_ref is None:
            st.caption("No suggested dose limit in the database for this selection.")
        elif limit_unit_ref == "%":
            # Métrica de volumen (p. ej. V20 ≤ 30%)
            st.caption(f"Suggested Limit: {limit_type_ref} ≤ {limit_ref:g}% of the organ volume")
        else:
            st.caption(f"Suggested Dose Limit: {limit_ref:g} Gy {limit_type_ref}")
    ab = ab_user

    if mode == "Re-irradiation":
        st.divider()
        st.header("⏳ Re-irradiation Parameters")

        reirradiation_type = st.selectbox(
            "Re-irradiation classification (ESTRO-EORTC)",
            list(reirradiation_types.keys()),
            key="reirradiation_type",
            help="Classification from the ESTRO-EORTC re-irradiation consensus "
                 "(Andratschke et al., Lancet Oncol 2022)."
        )
        requires_cumulative = reirradiation_types[reirradiation_type]["cumulative"]
        selected_type = reirradiation_types[reirradiation_type]
        st.info(
            f"""
            **{reirradiation_type}**

            **What it means:** {selected_type["definition"]}

            **Choose it when:** {selected_type["when"]}

            **How RadComp handles it:** {selected_type["calculation"]}
            """
        )

        with st.expander("What do the four categories mean?"):
            for type_name, type_info in reirradiation_types.items():
                st.markdown(
                    f"**{type_name}:** {type_info['definition']}  \n"
                    f"*Example:* {type_info['when']}"
                )
            st.caption(
                "Source: ESTRO-EORTC consensus on re-irradiation "
                "(Andratschke et al., Lancet Oncol 2022;23:e469-e478)."
            )

        st.caption(
            "The classification and cumulative estimates are model-based and do not "
            "replace volumetric dose evaluation or clinical judgment."
        )
# En reirradiación con límite, la suma se recalcula con el α/β del límite; la casilla LQL
# debe ofrecerse cuando d supera dT para cualquiera de los dos α/β (el más bajo).
lql_ab = ab
if mode == "Re-irradiation" and reirr_constraint is not None:
    lql_ab = min(ab, reirr_constraint["ab"])

MAX_COURSES = 6
# One identity color per course/schedule, shared by its column and its chart bars.
# Only blue, cyan, violet and magenta hues: green, amber and red are reserved for the
# traffic light. The order keeps neighbors distinguishable with color vision deficiency.
COURSE_COLORS = ['#4b78ff', '#a50f87', '#4ba5d2', '#693cc3', '#b478f0', '#0069a5']
# Valores por defecto: RT1 y RT2 como antes; cursos adicionales más cortos
COURSE_DEFAULTS = {1: (45.0, 25), 2: (30.0, 10)}
EXTRA_COURSE_DEFAULT = (20.0, 5)


def _add_course(counter_key: str):
    # counter_key: "n_courses" (reirradiación) o "n_schedules" (comparación)
    st.session_state[counter_key] = min(st.session_state.get(counter_key, 2) + 1, MAX_COURSES)


def _remove_course(counter_key: str):
    st.session_state[counter_key] = max(st.session_state.get(counter_key, 2) - 1, 2)


def course_buttons(counter_key: str, add_label: str, info: str) -> int:
    """Botones para añadir/quitar columnas; devuelve el número de columnas."""
    count = st.session_state.get(counter_key, 2)
    btn_add, btn_remove, btn_info = st.columns([1, 1, 3])
    with btn_add:
        st.button(add_label, on_click=_add_course, args=(counter_key,),
                  disabled=count >= MAX_COURSES, width="stretch",
                  key=f"add_{counter_key}")
    with btn_remove:
        st.button("➖ Remove last", on_click=_remove_course, args=(counter_key,),
                  disabled=count <= 2, width="stretch",
                  key=f"remove_{counter_key}")
    with btn_info:
        st.caption(info.format(count=count, max=MAX_COURSES))
    return count


def course_card_styles(count: int) -> str:
    """CSS that gives each course card its color (top bar, border and light tint)."""
    rules = []
    for index in range(1, count + 1):
        color = COURSE_COLORS[index - 1]
        # Hex alpha suffixes keep the tint readable in both light and dark themes
        rules.append(
            f".st-key-course_card_{index} {{ border: 1px solid {color}66; "
            f"border-top: 8px solid {color}; background-color: {color}14; }}"
        )
        # The metrics sit at the bottom so that they line up between columns
        rules.append(f"div:has(> .st-key-course_results_{index}) {{ margin-top: auto; }}")
    return "<style>" + " ".join(rules) + "</style>"


def recovery_field(index: int, count: int, months: int | None) -> int:
    """% de recuperación de un curso previo, evaluado en el momento del curso planificado."""
    last_label = f"RT{count}"
    st.session_state.setdefault(f"recovery_{index}", 0)
    percentage = st.number_input(
        f"Recovery of RT{index} by the time of {last_label} (%)",
        min_value=0,
        max_value=100,
        step=5,
        key=f"recovery_{index}",
        help=(
            f"Percentage of the RT{index} biological dose (BED) that you consider "
            f"has been recovered by {selection} at the time of "
            f"{last_label} (the planned course), counting all the time "
            f"elapsed since RT{index}. "
            "0% = no recovery (full BED summation, most conservative). "
            "This value is user-defined and must be clinically justified."
        ),
    )
    # Sin meses (podrían ser valores por defecto): solo el orden temporal
    if count == 2:
        st.caption(f"Covers all the time elapsed from RT{index} to {last_label}.")
    elif index == 1:
        st.caption(f"Oldest course: it has had the **longest time** to "
                   f"recover before {last_label}.")
    else:
        st.caption(f"More recent than RT{index - 1}: it has had **less time** "
                   f"to recover before {last_label}.")
    # Valores publicados para el intervalo de este curso (solo referencia)
    organ_recovery = recovery_references.get(selection)
    if organ_recovery is not None:
        if months is None:
            st.caption(
                "📖 Enter the time intervals in the report section to see "
                "published recovery values for this interval."
            )
        else:
            published = [
                f"{ref['label'].split(' (')[0]}: "
                + (f"**{pct}%**" if pct is not None else "no value")
                for ref in organ_recovery["references"]
                for pct in [published_recovery(ref["points"], months)]
            ]
            st.caption(
                f"📖 Published values for {months} months (reference only): "
                + "; ".join(published) + "."
            )
    return percentage


def recovery_notes(count: int, inconsistent: list):
    """Aviso de orden y explicación de la recuperación, debajo de los cursos."""
    last_label = f"RT{count}"
    # Un curso más reciente ha tenido menos tiempo para recuperarse
    if inconsistent:
        pairs = ", ".join(f"RT{j} > RT{i}" for i, j in inconsistent)
        st.warning(
            f"⚠️ Recovery of a more recent course is higher than that of an "
            f"older one ({pairs}). A more recent course has had less time to "
            "recover, and previously re-irradiated tissue may have a reduced "
            "recovery capacity. Please check that this is intended."
        )
    if count > 2:
        example_note = (
            f"With {count} courses, the recovery of RT1 is the recovery "
            f"reached **at the time of {last_label}**, not at the time of RT2. "
            "Recoveries are **not chained** between intervals: if you assumed "
            f"50% for RT1 at RT2 and 60% at {last_label}, enter 60% (not 50% "
            "followed by another 60%)."
        )
    else:
        example_note = (
            "If you add another course later, update this value to the "
            "recovery reached at the time of the new planned course."
        )
    with st.expander("📖 How recovery is applied, and published values"):
        st.markdown(
            f"""
- Each percentage refers **only to its own course** and reduces only that course's BED.
- It is measured **at the time of the planned course ({last_label})**, counting all the time elapsed since that course.
- The planned course ({last_label}) is always counted at 100%.

{example_note}

**Published recovery values for {selection}**
            """
        )
        organ_recovery = recovery_references.get(selection)
        if organ_recovery is None:
            st.markdown(RECOVERY_NO_CONSENSUS)
        else:
            for ref in organ_recovery["references"]:
                points = ", ".join(f"{pct}% at {m} months" for m, pct in ref["points"])
                st.markdown(
                    f"**{ref['label']}** ({ref['evidence']})  \n"
                    f"{points}  \n*{ref['source']}*"
                )
            st.caption(organ_recovery["note"])
            st.caption(
                "These values are not applied automatically. They are not a "
                "consensus and must be adapted to the patient (dose of the "
                "previous course, volume, chemotherapy)."
            )


def render_course(index: int, title: str, short: str, recovery=None):
    """Columna de un curso: dosis, fracciones, recuperación, LQL opcional y métricas.

    recovery: función que dibuja el campo de recuperación (cursos previos) o None.
    """
    st.subheader(title)
    default_dose, default_frac = COURSE_DEFAULTS.get(index, EXTRA_COURSE_DEFAULT)
    # Valores por defecto en session_state (sin `value=`) para poder cargar casos
    st.session_state.setdefault(_course_key(index, "dose"), default_dose)
    st.session_state.setdefault(_course_key(index, "frac"), default_frac)
    dose_label = "Total MEAN Dose" if mean_dose_limit else "Total Dose"
    total_dose = st.number_input(f"{dose_label} {short} (Gy)", min_value=0.0,
                                 key=_course_key(index, "dose"))
    fractions = st.number_input(f"Number of Fractions {short}", min_value=1,
                                key=_course_key(index, "frac"))
    recovery_percentage = recovery() if recovery else None
    if mode == "Re-irradiation" and recovery is None:
        st.caption("Planned course: always counted at 100%.")

    # --- LOGICA DUAL DE UMBRAL INTELIGENTE ---
    d_check = total_dose / fractions if fractions > 0 else 0
    astrahan_threshold = 2 * lql_ab  # Umbral dinámico dT
    use_lql = False

    if d_check > astrahan_threshold:
        if d_check > 2 * ab:
            st.caption(
                f"⚠️ High Dose/Fx: Exceeds LQ validity for **{selection}**. "
                f"Consider enabling the LQL correction for improved accuracy."
            )
        else:
            st.caption(
                f"⚠️ High Dose/Fx: Exceeds LQ validity (dT = {astrahan_threshold:.1f} Gy) "
                f"for the α/β of the re-irradiation constraint "
                f"({reirr_constraint['ab']} Gy). LQL, if enabled, applies to the "
                f"cumulative comparison and dose budget; the BED/EQD2 of this course "
                f"with α/β = {ab:.2f} Gy stays LQ."
            )
        st.session_state.setdefault(_course_key(index, "lql"), False)
        use_lql = st.checkbox(
            "Enable LQL Correction (Astrahan 2008)",
            key=_course_key(index, "lql"),
            help=f"Standard LQ overestimates cell kill when dose per fraction > {astrahan_threshold:.1f} Gy for ***{selection}***."
        )

    bed, eqd2, dose_per_frac = biology_calculation(total_dose, fractions, ab, use_lql)

    # Contenedor propio: course_card_styles lo lleva abajo
    with st.container(key=f"course_results_{index}"):
        st.metric(f"Dose per Fraction {short}", f"{dose_per_frac:.2f} Gy")
        st.metric(f"BED {short}", f"{bed:.2f} Gy")
        st.metric(f"EQD2 {short}", f"{eqd2:.2f} Gy")
        st.metric("Alpha/Beta Ratio", f"{ab:.2f}")
    if use_lql:
        st.caption("✅ LQL Model Active")
        st.warning(
            "⚠️ **Clinical Caution: Less Conservative Model**\n\n"
            "You are using the **LQL Model (Astrahan 2008)**, which corrects the overestimation of the standard LQ model.\n"
            "**Note:** Resulting biological doses (BED/EQD2) are **lower** than standard LQ values. "
            "Do not escalate physical dose solely based on this reduction without clinical justification."
        )

    return {"index": index, "name": short, "total_dose": total_dose,
            "fractions": fractions, "use_lql": use_lql, "bed": bed, "eqd2": eqd2,
            "dose_per_fraction": dose_per_frac,
            "recovery_percentage": recovery_percentage}


# ----------------------------------------------------------------------------------------------------------------
# 4. Main Layout: Comparative View (one column per course)
# -------------------------------------------------------------------------------------------------------------------
if mode == "Re-irradiation":
    n_courses = course_buttons(
        "n_courses", "➕ Add re-irradiation course",
        "Analyzing **{count} courses** (up to {max}). The last course is the "
        "planned one; all previous courses are summed with their user-defined "
        "recovery.",
    )
    if mean_dose_limit:
        st.info(f"**{selection}: {MEAN_DOSE_NOTICE}**", icon="📏")
    course_titles = []
    for i in range(1, n_courses + 1):
        if i == 1:
            course_titles.append((f"Previous Radiation Course (RT{i})", f"RT{i}"))
        elif i == n_courses:
            course_titles.append((f"Planned Radiation Course (RT{i})", f"RT{i}"))
        else:
            course_titles.append((f"Previous Re-irradiation Course (RT{i})", f"RT{i}"))
else:
    n_courses = course_buttons(
        "n_schedules", "➕ Add schedule",
        "Comparing **{count} schedules** (up to {max}). Schedule A is the "
        "reference; each schedule is evaluated independently (no summation).",
    )
    course_titles = [("Schedule A (Reference)", "A")] + [
        (f"Schedule {letter} (Alternative)", letter)
        for letter in "BCDEF"[:n_courses - 1]
    ]

st.html(course_card_styles(n_courses))
# Meses hasta el curso planificado, de los intervalos del informe (si ya existen)
months_by_course = compute_months_to_planned(
    [st.session_state.get(f"interval_{i}") for i in range(1, n_courses)]
) if mode == "Re-irradiation" else []
limit_notice = interval_warning = None
interval_pending = False
if (mode == "Re-irradiation" and requires_cumulative and reirr_constraint is not None
        and "min_interval_months" in reirr_constraint):
    # El límite depende de si han pasado 12 meses (pelvis, Slevin et al. 2021)
    answer_key = long_interval_key(selection, n_courses)
    st.session_state.setdefault(answer_key, None)
    long_interval = {"Yes": True, "No": False}.get(
        st.radio(f"⏱️ **{INTERVAL_QUESTION}**", ["Yes", "No"], horizontal=True, key=answer_key))
    # Una sola vez y antes de los cursos: se lee antes de escribir cualquier %
    st.caption(f"⚠️ {recovery_limit_note(reirr_constraint)}")
    any_recovery = any(st.session_state.get(f"recovery_{i}") or 0 for i in range(1, n_courses))
    limit_notice = interval_notice(reirr_constraint, long_interval, any_recovery)
    interval_warning = interval_conflict(reirr_constraint, long_interval,
                                         months_by_course[-1], n_courses)
    interval_pending = long_interval is None
    reirr_constraint = (applicable_constraint(reirr_constraint, long_interval, any_recovery)
                        or reirr_constraint)
courses = []
for course_col, (index, (title, short)) in zip(st.columns(n_courses),
                                                enumerate(course_titles, start=1)):
    with course_col, st.container(border=True, height="stretch",
                                  key=f"course_card_{index}"):
        recovery = None
        if mode == "Re-irradiation" and index < n_courses:
            recovery = partial(recovery_field, index, n_courses, months_by_course[index - 1])
        courses.append(render_course(index, title, short, recovery))

# -------------------------------------------------------------------------
# Re-irradiation Analysis
# -------------------------------------------------------------------------
if mode == "Re-irradiation":
    recovery_percentages = [c["recovery_percentage"] for c in courses[:-1]]
    inconsistent = recovery_order_issues(recovery_percentages)
    recovery_notes(n_courses, inconsistent)

    st.divider()
    st.subheader("🔁 Cumulative Biological Dose Assessment")

    previous_courses = courses[:-1]
    planned_course = courses[-1]
    # BED efectivo de cada curso previo tras la recuperación indicada por el usuario
    for course in previous_courses:
        course["effective_bed"] = effective_bed(course["bed"], course["recovery_percentage"])
    planned_course["effective_bed"] = planned_course["bed"]

    if all(rec_pct == 0 for rec_pct in recovery_percentages):
        st.warning(
            f"""
            **Conservative assumption applied**

            - No biological recovery from previous irradiation is assumed.
            - 100% of the BED from every previous course is carried forward.

            This conservative approach is commonly used for critical organs
            and risk-averse clinical decision-making.
            """
        )
    else:
        recovery_lines = "\n".join(
            f"            - {c['name']}: recovery **{c['recovery_percentage']}%** at the "
            f"time of {planned_course['name']}, remaining effect "
            f"**{100 - c['recovery_percentage']}%**"
            for c in previous_courses
        )
        st.info(
            f"""
            **User-defined biological recovery**

            - Organ at risk: **{selection}**
{recovery_lines}

            The BED of each previous course is reduced only by its own
            percentage (recoveries are not chained between intervals) and then
            added to the planned treatment ({planned_course['name']}, 100%). The
            recovery values are a clinical judgement of the user and are not
            derived from a built-in model.
            """
        )
    bed_cumulative = cumulative_bed(courses, ab)

    eqd2_cumulative = eqd2_from_bed(bed_cumulative, ab)

    report_constraint = None
    eqd2_compare = None
    ratio = None
    dose_budget = None

    # Comparación con el límite de reirradiación (si se evalúa para esta categoría)
    constraint_active = (requires_cumulative and reirr_constraint is not None
                         and not interval_pending)
    if constraint_active:
        constraint_ab = reirr_constraint["ab"]
        if abs(constraint_ab - ab) > 1e-9:
            # El límite se derivó con otro α/β: se recalcula la suma con ese α/β
            eqd2_compare = cumulative_eqd2(courses, constraint_ab)
        else:
            eqd2_compare = eqd2_cumulative
        ratio = eqd2_compare / reirr_constraint["eqd2"]
        ratio_class = classify_ratio(ratio)

    if constraint_active:
        # Límite junto al EQD2 acumulado, con el color del semáforo
        col3, col4, col5 = st.columns(3)
        with col3:
            st.metric("Cumulative BED", f"{bed_cumulative:.2f} Gy", border=True)
        with col4:
            st.metric("Cumulative EQD2", f"{eqd2_cumulative:.2f} Gy", border=True)
        with col5:
            margin = eqd2_compare - reirr_constraint["eqd2"]
            light_color = {"within": "green", "borderline": "orange",
                           "above": "red"}[ratio_class]
            position = "below" if margin < 0 else ("above" if margin > 0 else "at")
            st.metric(
                f"Re-irradiation limit ({metric_name})",
                # Cifra del límite con el color del semáforo (Markdown de Streamlit)
                f":{light_color}[{reirr_constraint['eqd2']:g} Gy EQD2]",
                delta=f"Ratio {ratio:.2f} · {abs(margin):.2f} Gy {position} the limit",
                delta_color=light_color,
                delta_arrow="off",
                border=True,
                help=(f"Cumulative EQD2 constraint for {selection} "
                      f"(α/β = {constraint_ab} Gy). Source: {reirr_constraint['source']}. "
                      + (f"Compared with the cumulative EQD2 recalculated with "
                         f"α/β = {constraint_ab} Gy: {eqd2_compare:.2f} Gy."
                         if abs(constraint_ab - ab) > 1e-9 else "")),
            )
    else:
        col3, col4 = st.columns(2)
        with col3:
            st.metric("Cumulative BED", f"{bed_cumulative:.2f} Gy")
        with col4:
            st.metric("Cumulative EQD2", f"{eqd2_cumulative:.2f} Gy")
    st.caption(f"⏱️ **{SHORT_INTERVAL_NOTE}**")
    # Fórmula con los números reales para que se vea cómo se aplicó cada %
    formula_terms = [
        f"{c['name']} {c['bed']:.2f} × (1 − {c['recovery_percentage'] / 100:.2f})"
        for c in previous_courses
    ] + [f"{planned_course['name']} {planned_course['bed']:.2f}"]
    st.markdown(
        "**How the cumulative BED was calculated:** "
        + " + ".join(formula_terms)
        + f" = **{bed_cumulative:.2f} Gy**  \n"
        + f"Cumulative EQD2 = {bed_cumulative:.2f} / (1 + 2/{ab:.2f}) = "
        + f"**{eqd2_cumulative:.2f} Gy**"
    )

    if not requires_cumulative:
        verdict = "Not evaluated: cumulative assessment not required for this category."
        st.info(
            f"**{reirradiation_type}:** cumulative dose shown for reference only. "
            "No cumulative tolerance comparison is performed for this category."
        )
    elif interval_pending:
        verdict = "Not evaluated: the question about the 12 months has not been answered."
        st.warning(f"⏱️ {INTERVAL_PENDING}")
    elif reirr_constraint is None:
        if "Tumor" in selection:
            verdict = "Not evaluated: target volume, no upper dose constraint."
            st.info(
                "Target volume selected. No upper dose constraint applies, "
                "as dose escalation may be clinically intended."
            )
        else:
            verdict = "Not evaluated: no re-irradiation-specific cumulative constraint available."
            st.info(
                f"No re-irradiation-specific cumulative constraint is available for "
                f"**{selection}**. Cumulative dose comparison is not performed."
            )
    else:
        if abs(constraint_ab - ab) > 1e-9:
            st.caption(
                f"The constraint was derived with α/β = {constraint_ab} Gy. For the "
                f"comparison, cumulative EQD2 is recalculated with that value: "
                f"**{eqd2_compare:.2f} Gy**."
            )
        report_constraint = reirr_constraint

        if limit_notice:
            st.info(f"⏱️ {limit_notice}")
        if interval_warning:
            st.warning(f"⚠️ {interval_warning}")

        st.caption(
            f"⚠️ Comparison against the re-irradiation cumulative constraint for "
            f"{selection}: {metric_name} ≤ {reirr_constraint['eqd2']} Gy "
            f"EQD2 (α/β = {constraint_ab} Gy). Source: {reirr_constraint['source']}."
        )
        st.caption(
            f"**Evidence:** {reirr_constraint['evidence']}. "
            f"**Literature last reviewed:** {reirr_constraint['reviewed']}."
        )
        st.caption(reirr_constraint["note"])
        # Con limit_notice ya se ha elegido el límite que no cuenta la recuperación dos veces
        if any(rec_pct > 0 for rec_pct in recovery_percentages) and not limit_notice:
            st.caption(f"⚠️ {RECOVERY_CONSTRAINT_CAUTION}")
        st.caption(
            f"Enter, for each course, the dose to the organ at risk for this metric "
            f"({metric_name}), not the prescription dose."
        )

        if ratio_class == "within":
            verdict = "Within re-irradiation cumulative constraint (model-based)"
            st.success(verdict)
        elif ratio_class == "borderline":
            verdict = "Borderline cumulative dose – caution advised"
            st.warning(verdict)
        else:
            verdict = "Above re-irradiation cumulative constraint – high risk"
            st.error(verdict)

        # --- Margen restante y dosis máxima para el curso planificado ---
        # Se calcula con el α/β del límite, igual que la comparación.
        budget_fx = sorted({1, 3, 5, 10, 15, 25, planned_course["fractions"]})
        budget = compute_dose_budget(previous_courses, reirr_constraint["eqd2"], constraint_ab,
                                     budget_fx, planned_course["use_lql"])
        previous_eqd2_c = budget["previous_eqd2"]
        budget_eqd2 = budget["budget_eqd2"]
        planned_name = planned_course["name"]
        planned_lql = planned_course["use_lql"]

        st.markdown(f"#### 🎯 Dose budget for {planned_name}")
        if budget_eqd2 <= 0:
            st.error(
                f"No dose budget left: the previous courses (after recovery) already "
                f"reach {previous_eqd2_c:.2f} Gy EQD2, at or above the constraint "
                f"({reirr_constraint['eqd2']} Gy EQD2)."
            )
            budget_rows = []
        else:
            b1, b2 = st.columns(2)
            with b1:
                st.metric("Previous courses (after recovery)",
                          f"{previous_eqd2_c:.2f} Gy EQD2")
            with b2:
                st.metric(f"Remaining budget for {planned_name}",
                          f"{budget_eqd2:.2f} Gy EQD2",
                          help="Constraint minus the EQD2 of the previous courses "
                               f"(after recovery), with α/β = {constraint_ab} Gy.")
            # Valores redondeados hacia abajo en radcalc.dose_budget
            budget_rows = [
                {
                    "Fractions": row["fractions"],
                    "Max total dose, green (< 0.9) (Gy)": row["max_green"],
                    "Max dose/fx, green (Gy)": row["max_green_per_fx"],
                    "Max total dose below constraint (< 1.0) (Gy)": row["max_limit"],
                    "Max dose/fx below constraint (Gy)": row["max_limit_per_fx"],
                }
                for row in budget["rows"]
            ]
            current = next(row for row in budget_rows
                           if row["Fractions"] == planned_course["fractions"])
            st.info(
                f"With **{planned_course['fractions']} fraction"
                f"{'s' if planned_course['fractions'] != 1 else ''}**, {planned_name} "
                f"({reirr_constraint['metric']} to {selection}) can receive up to "
                f"**{current['Max total dose, green (< 0.9) (Gy)']:.2f} Gy** to stay "
                f"green (< 0.9), and up to "
                f"**{current['Max total dose below constraint (< 1.0) (Gy)']:.2f} Gy** to "
                f"stay below the constraint. You entered {planned_course['total_dose']:.2f} Gy."
            )
            st.dataframe(
                budget_rows, hide_index=True, width="stretch",
                column_config={k: st.column_config.NumberColumn(format="%.2f")
                               for k in budget_rows[0] if k != "Fractions"},
            )
            st.caption(
                ("Highest physical MEAN dose" if mean_dose_limit else
                 "Maximum physical dose")
                + " to the organ at risk for the planned course, "
                f"with the recovery you entered for the previous courses and α/β = "
                f"{constraint_ab} Gy. "
                + ("LQL is applied when the dose per fraction exceeds dT, as enabled "
                   f"for {planned_name}." if planned_lql else
                   "Standard LQ model (enable LQL in the planned course to apply it "
                   "above dT).")
            )
        dose_budget = {
            "previous_eqd2": previous_eqd2_c,
            "budget_eqd2": budget_eqd2,
            "rows": budget_rows,
            "planned_name": planned_name,
        }

    st.caption(
        "⚠️ Cumulative dose estimates are model-based and do not replace "
        "DVH analysis or voxel-level dose accumulation."
    )

# --- VISUALIZATION SECTION ---

st.divider()
st.subheader("📊 Visual Biological Analysis")

# 1. Preparación de datos según el modo
if mode == "Re-irradiation":
    # Barras apiladas: cada curso previo con su dosis efectiva (tras recuperación)
    # y el curso planificado encima, para mostrar el acumulado.
    plot_series = []
    for c in courses:
        effective_eqd2 = eqd2_from_bed(c["effective_bed"], ab)
        label = f"{c['name']} (New Dose)" if c is planned_course else f"{c['name']} (Remaining Dose)"
        plot_series.append((label, [c["effective_bed"], effective_eqd2]))
    current_barmode = 'stack'
    y_axis_label = "Accumulated Dose (Gy)"
else:
    # Modo estándar: comparativa lateral simple
    plot_series = [
        (f"Schedule {c['name']}" + (" (Ref)" if c["index"] == 1 else ""),
         [c["bed"], c["eqd2"]])
        for c in courses
    ]
    current_barmode = 'group'
    y_axis_label = "Dose (Gy)"

# 2. Creación del gráfico
fig = go.Figure()
for i, (label, values) in enumerate(plot_series):
    fig.add_trace(go.Bar(
        x=['BED (Gy)', 'EQD2 (Gy)'],
        y=values,
        name=label,
        marker_color=COURSE_COLORS[i],
        # Thin gap so that stacked segments stay visually separate
        marker_line=dict(color="white", width=2),
        text=[f"{v:.1f}" for v in values],
        textposition='auto',
    ))

# 3. Estilo del Layout
fig.update_layout(
    barmode=current_barmode,
    template='plotly_white',
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    yaxis_title=y_axis_label,
    margin=dict(l=20, r=20, t=60, b=20),
    height=450
)

# Línea del límite sobre la barra de EQD2 (solo reirradiación con límite evaluado)
if mode == "Re-irradiation" and ratio is not None and ratio > 0:
    # Si el límite usa otro α/β, la línea se escala para conservar la razón dosis/límite
    line_y = eqd2_cumulative / ratio
    same_ab = abs(report_constraint["ab"] - ab) < 1e-9
    line_label = (f"Constraint {report_constraint['eqd2']} Gy EQD2" if same_ab else
                  f"Constraint (ratio 1.0, α/β = {report_constraint['ab']} Gy)")
    # White halo so that the red and amber lines stand out over any course color
    for halo_y, halo_width in ((line_y, 5), (0.9 * line_y, 4)):
        fig.add_shape(type="line", xref="x", yref="y", x0=0.55, x1=1.45,
                      y0=halo_y, y1=halo_y, line=dict(color="white", width=halo_width))
    fig.add_shape(type="line", xref="x", yref="y", x0=0.55, x1=1.45,
                  y0=line_y, y1=line_y, line=dict(color="#d62728", width=3, dash="dash"))
    fig.add_shape(type="line", xref="x", yref="y", x0=0.55, x1=1.45,
                  y0=0.9 * line_y, y1=0.9 * line_y,
                  line=dict(color="#e6a700", width=2, dash="dot"))
    fig.add_annotation(x=1.45, y=line_y, xref="x", yref="y", text=line_label,
                       showarrow=False, xanchor="left", yanchor="bottom",
                       font=dict(color="#d62728"))
    fig.add_annotation(x=1.45, y=0.9 * line_y, xref="x", yref="y",
                       text="0.9 × constraint", showarrow=False, xanchor="left",
                       yanchor="top",
                       font=dict(color="#e6a700"))
    fig.update_yaxes(range=[0, max(line_y, eqd2_cumulative, bed_cumulative) * 1.1])
    fig.update_layout(margin=dict(l=20, r=180, t=60, b=20))
    if not same_ab:
        st.caption(
            f"The constraint line on the EQD2 bar is scaled to the α/β shown "
            f"({ab:.2f} Gy) so that the bar-to-line proportion equals the ratio "
            f"computed with α/β = {report_constraint['ab']} Gy ({ratio:.2f})."
        )

st.plotly_chart(fig, width="stretch")

# -------------------------------------------------------------------------
# Re-irradiation report (PDF)
# -------------------------------------------------------------------------
if mode == "Re-irradiation":
    st.divider()
    st.subheader("📄 Re-irradiation Report (ReCOG)")
    st.caption(
        "These fields are for documentation only and do not change the calculation. "
        "The report follows the ESTRO-EORTC re-irradiation consensus "
        "(Andratschke et al., Lancet Oncol 2022)."
    )

    rep_col1, rep_col2 = st.columns(2)
    with rep_col1:
        case_id = st.text_input(
            "Case identifier (anonymized)",
            key="case_id",
            help="Do not enter patient names or other personal identifiers.",
        )
        # Un intervalo por cada par de cursos consecutivos
        intervals = []
        for prev_c, next_c in zip(courses[:-1], courses[1:]):
            # Sin valor por defecto: un 12 por defecto ocultaba el aviso de < 6 meses
            months = st.number_input(
                f"Time interval between {prev_c['name']} and {next_c['name']} (months)",
                min_value=0,
                value=None,
                step=1,
                placeholder="Required",
                key=f"interval_{prev_c['index']}",
            )
            intervals.append({"label": f"{prev_c['name']} to {next_c['name']}",
                              "months": months})
        st.session_state.setdefault(
            dose_metric_key(selection),
            reirr_constraint["metric"] if reirr_constraint else "Dmax")
        dose_metric = st.text_input(
            "Dose metric used for the organ at risk",
            key=dose_metric_key(selection),
            help="Metric of the OAR doses entered for each course (e.g. Dmax, D0.03cc).",
        )
    with rep_col2:
        for c in courses:
            c["technique"] = st.text_input(
                f"{c['name']} technique (e.g. 3D-CRT, VMAT, SBRT)",
                key=f"technique_{c['index']}",
            )
        clinical_notes = st.text_area(
            "Clinical notes (e.g. rationale for the recovery assumption)",
            key="clinical_notes",
        )

    # Aviso si se asume recuperación con poco tiempo entre ese curso y el planificado
    intervals_complete = all(iv["months"] is not None for iv in intervals)
    short_interval_courses = []
    for k, c in enumerate(previous_courses):
        if not intervals_complete:
            c["months_to_planned"] = None
            continue
        months_to_planned = sum(iv["months"] for iv in intervals[k:])
        c["months_to_planned"] = months_to_planned
        if c["recovery_percentage"] > 0 and months_to_planned < 6:
            short_interval_courses.append(f"{c['name']} ({months_to_planned} months)")
    recovery_warning = ""
    if short_interval_courses:
        recovery_warning = (
            f"Recovery assumed with an interval shorter than 6 months before "
            f"{planned_course['name']} for: {', '.join(short_interval_courses)}. Most "
            "re-irradiation guidelines assume little or no recovery for such "
            "short intervals."
        )
        st.warning(f"⚠️ {recovery_warning}")
    if inconsistent:
        order_warning = (
            "Recovery of a more recent course is higher than that of an older one ("
            + ", ".join(f"RT{j} > RT{i}" for i, j in inconsistent)
            + "), although a more recent course has had less time to recover."
        )
        recovery_warning = f"{recovery_warning} {order_warning}".strip()

    def _model_label(use_lql, dose_per_frac):
        if use_lql and dose_per_frac > 2 * ab:
            return f"LQL (dT = {2 * ab:.1f} Gy)"
        if use_lql and dose_per_frac > 2 * lql_ab:
            return f"LQ (LQL for constraint, dT = {2 * lql_ab:.1f} Gy)"
        return "LQ"

    report_data = {
        "case_id": case_id,
        "organ": selection,
        "dose_metric": dose_metric,
        "reirradiation_type": reirradiation_type,
        "reirradiation_definition": reirradiation_types[reirradiation_type]["definition"],
        "requires_cumulative": requires_cumulative,
        "intervals": intervals,
        "courses": [
            {"name": c["name"], "technique": c["technique"],
             "total_dose": c["total_dose"], "fractions": c["fractions"],
             "dose_per_fraction": c["dose_per_fraction"],
             "model": _model_label(c["use_lql"], c["dose_per_fraction"]),
             "bed": c["bed"], "eqd2": c["eqd2"],
             "recovery_percentage": c["recovery_percentage"],
             "months_to_planned": c.get("months_to_planned"),
             "effective_bed": c["effective_bed"]}
            for c in courses
        ],
        "ab": ab,
        "ab_source": source_ref if ab_user == ab_default else "custom value entered by the user",
        "recovery_warning": recovery_warning,
        "bed_cumulative": bed_cumulative,
        "eqd2_cumulative": eqd2_cumulative,
        "constraint": report_constraint,
        "interval_notice": " ".join(filter(None, [limit_notice, interval_warning])),
        "mean_dose_notice": MEAN_DOSE_NOTICE if mean_dose_limit else None,
        "eqd2_compare": eqd2_compare,
        "ratio": ratio,
        "dose_budget": dose_budget,
        "verdict": verdict,
        "notes": clinical_notes,
    }

    if not intervals_complete:
        st.warning(
            "⚠️ Enter all time intervals between courses (in months) to generate the "
            "PDF report. They are also used to warn about recovery assumed with short "
            "intervals."
        )
    st.download_button(
        "⬇️ Download PDF report",
        data=build_reirradiation_pdf(report_data) if intervals_complete else b"",
        disabled=not intervals_complete,
        file_name="radcomp_reirradiation_"
                  + (re.sub(r"[^A-Za-z0-9_-]+", "_", case_id).strip("_") or "report")
                  + ".pdf",
        mime="application/pdf",
    )

# -------------------------------------------------------------------------
# Guardar caso (JSON): se escribe en el desplegable de la barra lateral
# -------------------------------------------------------------------------
with case_box:
    _case_name = re.sub(r"[^A-Za-z0-9_-]+", "_",
                        st.session_state.get("case_id", "") or "").strip("_")
    st.download_button(
        "⬇️ Save current case (JSON)",
        data=build_case(st.session_state, mode, selection, n_courses),
        file_name=f"radcomp_case_{_case_name or datetime.now().strftime('%Y%m%d_%H%M')}.json",
        mime="application/json",
        key="save_case",
    )
    st.caption(
        "The file is saved on your computer; RadComp does not store cases. "
        "It contains the inputs only (results are recalculated when loaded). "
        "Use an anonymized case identifier."
    )

# Legal Disclaimer Section

st.divider()
st.subheader("⚠️ Disclaimer & Terms of Use")

st.markdown("""
<div style="background-color: #f8f9fa; padding: 20px; border-radius: 10px; border: 1px solid #dee2e6;">
    <p style="color: #6c757d; font-size: 0.9em;">
        <strong>Notice:</strong> This software is intended for <strong>educational and research purposes only</strong>. 
        It is not a medical device and has not been cleared by any regulatory body (FDA, CE, etc.) for clinical use.
    </p>
    <ul style="color: #6c757d; font-size: 0.85em;">
        <li><strong>Responsibility:</strong> The user assumes all responsibility for the interpretation and clinical application of the results provided by this tool.</li>
        <li><strong>Verification:</strong> Calculations must be independently verified by a certified Medical Physicist or Radiation Oncologist before any clinical decision.</li>
        <li><strong>Liability:</strong> The developers of RadComp shall not be held liable for any damages, clinical errors, or consequences arising from the use or misuse of this software.</li>
    </ul>
    <p style="color: #6c757d; font-size: 0.85em; font-style: italic;">
        By using this application, you acknowledge and agree to these terms.
    </p>
</div>
""", unsafe_allow_html=True)
# Contact & Collaboration Section
st.write("")  # Espacio en blanco
st.subheader("Contact & Feedback")
st.markdown("""
Are you interested in new features or have suggestions for future developments? 
I am open to collaborations and professional opportunities in Medical Physics and Software Development.

- **LinkedIn:** [Luis Fernando Paredes ](https://www.linkedin.com/in/lfparedes1/)
- **GitHub:** [Project Repository](https://github.com/LuisParedesOcampo/RadComp.git)
- **Email:** luisfernandoparedes2@gmail.com

*Developed by a Clinical Medical Physicist*
""")
