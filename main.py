import math
import re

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
ga_id = st.secrets.get("GOOGLE_ANALYTICS_ID", None)

if ga_id:
    st.markdown(
        f"""
        <script async src="https://www.googletagmanager.com/gtag/js?id={ga_id}"></script>
        <script>
            window.dataLayer = window.dataLayer || [];
            function gtag(){{dataLayer.push(arguments);}}
            gtag('js', new Date());
            gtag('config', '{ga_id}');
        </script>
        """,
        unsafe_allow_html=True
    )

st.title("⚕️ RadComp")
st.info("A Radiotherapy clinical tool for BED , EQD2  and Reirradiation calculations based on QUANTEC and international standards")

# 2. International Clinical Database (QUANTEC & Global References)
# ===============================================================
# Valores para variable limit type
# ===================================================================
# "Dmax"          → dosis máxima puntual
# "Dmean"         → dosis media
# "Vx"            → volumen que recibe ≥ x Gy
# "Surrogate"     → aproximación BED/EQD2 de una métrica no BED
# "None"          → no aplica (α/β only)
# ====================================================================

clinical_data = {

    # =========================
    # Generic (α/β only)
    # =========================
    "OARs (General)": {
        "ab": 3.0,
        "source": "Radiobiology convention",
        "limit": None,
        "limit_type": "None"
    },
    "Tumor (General)": {
        "ab": 10.0,
        "source": "Radiobiology convention",
        "limit": None,
        "limit_type": "None"
    },

    # =========================
    # Central Nervous System
    # =========================
    "Spinal Cord": {
        "ab": 2.0,
        "source": "QUANTEC 2010",
        "limit": 52.0,
        "limit_type": "Dmax"
    },
    "Brainstem": {
        "ab": 2.1,
        "source": "QUANTEC 2010",
        "limit": 54.0,
        "limit_type": "Dmax"
    },
    "Brain (Healthy Tissue)": {
        "ab": 3.0,
        "source": "QUANTEC 2010",
        "limit": 60.0,
        "limit_type": "Surrogate"
    },

    "Optic Nerve / Chiasm": {
        "ab": 3.0,
        "source": "Late-effect convention",
        "limit": None,
        "limit_type": "None"
    },
    "Temporal Lobe": {
        "ab": 3.0,
        "source": "Late-effect convention",
        "limit": None,
        "limit_type": "None"
    },
    # =========================
    # Thorax
    # =========================
    "Heart": {
        "ab": 3.0,
        "source": "QUANTEC 2010",
        "limit": 26,
        "limit_type": "Dmean"
    },
    "Lung (Healthy Tissue)": {
        "ab": 3.0,
        "source": "QUANTEC 2010",
        "limit": 20.0,
        "limit_type": "V20"  # "note": "Surrogate EQD2 approximation"
    },

    "Bronchial Tree / Trachea": {
        "ab": 3.0,
        "source": "Late-effect convention",
        "limit": None,
        "limit_type": "None"
    },
    "Aorta": {
        "ab": 3.0,
        "source": "Late-effect convention",
        "limit": None,
        "limit_type": "None"
    },
    "Chest Wall / Skin": {
        "ab": 3.0,
        "source": "Late-effect convention",
        "limit": None,
        "limit_type": "None"
    },
    # =========================
    # Abdomen / Pelvis
    # =========================
    "Liver": {
        "ab": 3.0,
        "source": "QUANTEC 2010",
        "limit": 30.0,
        "limit_type": "Dmean"
    },
    "Kidney": {
        "ab": 3.0,
        "source": "QUANTEC 2010",
        "limit": 18.0,
        "limit_type": "Dmean"
    },
    "Small Bowel": {
        "ab": 3.0,
        "source": " QUANTEC",
        "limit": 54.0,
        "limit_type": "Dmax"
    },
    "Sigmoid": {
        "ab": 3.0,
        "source": "Late-effect convention",
        "limit": None,
        "limit_type": "None"
    },
    "Colon": {
        "ab": 3.0,
        "source": "Late-effect convention",
        "limit": None,
        "limit_type": "None"
    },
    "Esophagus": {
        "ab": 10.0,
        "source": "Emami / QUANTEC",
        "limit": 34.0,
        "limit_type": "Dmean"
    },
    "Rectum": {
        "ab": 3.0,
        "source": "QUANTEC 2010 ",
        "limit": 79.0,
        "limit_type": "Dmax"
    },
    "Bladder": {
        "ab": 3.0,
        "source": "QUANTEC 2010",
        "limit": 79.0,
        "limit_type": "Dmax"
    },

    # =========================
    # Head and Neck
    # =========================
    "Parotid Glands": {
        "ab": 3.0,
        "source": "QUANTEC 2010",
        "limit": 25.0,
        "limit_type": "Dmean"
    },

    "Brachial Plexus": {
        "ab": 3.0,
        "source": "Late-effect convention",
        "limit": None,
        "limit_type": "None"
    },
    "Carotid Artery": {
        "ab": 3.0,
        "source": "Late-effect convention",
        "limit": None,
        "limit_type": "None"
    },
    "Mandible": {
        "ab": 3.0,
        "source": "Late-effect convention",
        "limit": None,
        "limit_type": "None"
    },
    # =========================
    # Tumors (α/β only)
    # =========================
    "Prostate (Tumor)": {
        "ab": 1.5,
        "source": "Fowler et al.",
        "limit": None,
        "limit_type": "None"
    },
    "Breast (Tumor)": {
        "ab": 4.0,
        "source": "START Trials",
        "limit": None,
        "limit_type": "None"
    },
    "Lung (NSCLC)": {
        "ab": 10.0,
        "source": "Radiobiology convention",
        "limit": None,
        "limit_type": "None"
    },
}

# ===============================================================
# Re-irradiation specific cumulative constraints (EQD2)
# ===============================================================
# Se usan SOLO en modo Re-irradiation. "ab" es el α/β con el que se
# derivó el límite; la comparación se recalcula con ese α/β.
DABAGHMANESH_2024 = (
    "Dabaghmanesh et al., ASTRO 2024 / IJROBP 2024 "
    "(review of 30 thoracic and head and neck re-irradiation studies)"
)
DABAGHMANESH_NOTE = (
    "Guideline values derived from mostly retrospective data, "
    "not firm limits."
)

ABUSARIS_2012 = (
    "Abusaris et al., Technol Cancer Res Treat 2012 (cumulative SBRT "
    "re-irradiation tolerance, also used by Smith et al. 2020)"
)
ABUSARIS_NOTE = (
    "No validated consensus yet. In the original series up to 10 cc could "
    "exceed this value."
)

reirradiation_constraints = {
    "Spinal Cord": {
        "eqd2": 67.75, "metric": "Dmax", "ab": 2.0,
        "source": "Nieder et al., IJROBP 2006 (cumulative BED ≤ 135.5 Gy₂)",
        "note": "For SBRT re-irradiation (Sahgal et al., IJROBP 2012): cumulative "
                "thecal sac Pmax ≤ ~70 Gy EQD2, SBRT course ≤ 20–25 Gy EQD2 and "
                "≤ 50% of the total, interval ≥ 5 months.",
    },
    "Brainstem": {"eqd2": 100.0, "metric": "D0.03cc", "ab": 3.0,
                  "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},
    "Optic Nerve / Chiasm": {"eqd2": 75.0, "metric": "D0.03cc", "ab": 3.0,
                             "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},
    "Temporal Lobe": {"eqd2": 105.0, "metric": "D0.03cc", "ab": 3.0,
                      "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},
    "Brachial Plexus": {
        "eqd2": 95.0, "metric": "Dmax", "ab": 3.0,
        "source": "Chen et al., IJROBP 2017 (cumulative Dmax > 95 Gy: 1-year "
                  "plexopathy-free rate 67% vs 86%)",
        "note": "No firm consensus yet. Other reported values: 83–95 Gy EQD2 "
                "(Dabaghmanesh et al. 2024) and cumulative EQD2 Dmax < 103 Gy "
                "with α/β = 3 Gy (Dibs et al., Radiother Oncol 2025).",
    },
    "Carotid Artery": {"eqd2": 125.0, "metric": "D1cc", "ab": 3.0,
                       "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},
    "Mandible": {"eqd2": 120.0, "metric": "D0.03cc", "ab": 3.0,
                 "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},
    "Esophagus": {"eqd2": 100.0, "metric": "D0.03cc", "ab": 3.0,
                  "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},
    "Bronchial Tree / Trachea": {"eqd2": 130.0, "metric": "D0.03cc", "ab": 3.0,
                                 "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},
    "Aorta": {"eqd2": 120.0, "metric": "D1cc", "ab": 3.0,
              "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},
    "Chest Wall / Skin": {"eqd2": 105.0, "metric": "D0.03cc", "ab": 3.0,
                          "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},

    # Pelvis / abdomen: Abusaris et al. 2012, también usado por Smith et al. 2020
    "Rectum": {"eqd2": 110.0, "metric": "Dmax", "ab": 3.0,
               "source": ABUSARIS_2012,
               "note": ABUSARIS_NOTE + " More conservative values reported: "
                       "95 Gy (Li et al. 2023) and 89.9 Gy D0.1cc (Pagett et al. 2025)."},
    "Sigmoid": {"eqd2": 110.0, "metric": "Dmax", "ab": 3.0,
                "source": ABUSARIS_2012,
                "note": ABUSARIS_NOTE + " Value given for bowel (colon/rectum/sigmoid). "
                        "More conservative values reported: 95 Gy (Li et al. 2023) "
                        "and 89.9 Gy D0.1cc (Pagett et al. 2025)."},
    "Colon": {"eqd2": 110.0, "metric": "Dmax", "ab": 3.0,
              "source": ABUSARIS_2012,
              "note": ABUSARIS_NOTE + " Value given for bowel (colon/rectum/sigmoid). "
                      "More conservative values reported: 95 Gy (Li et al. 2023) "
                      "and 89.9 Gy D0.1cc (Pagett et al. 2025)."},
    "Small Bowel": {"eqd2": 110.0, "metric": "Dmax", "ab": 3.0,
                    "source": ABUSARIS_2012,
                    "note": ABUSARIS_NOTE + " More conservative values reported: "
                            "98 Gy (Smith et al. 2020), 95 Gy (Li et al. 2023) and "
                            "78.8 Gy D0.1cc (Pagett et al. 2025)."},
    "Bladder": {"eqd2": 120.0, "metric": "Dmax", "ab": 3.0,
                "source": ABUSARIS_2012,
                "note": ABUSARIS_NOTE + " More conservative values reported: "
                        "110 Gy D0.1cc (Pagett et al. 2025) and 95 Gy (Li et al. 2023)."},

    # Cerebro
    "Brain (Healthy Tissue)": {
        "eqd2": 100.0, "metric": "Dmax", "ab": 2.0,
        "source": "Mayer & Sminia, IJROBP 2008 (radionecrosis at cumulative "
                  "EQD2 > 100 Gy)",
        "note": "No correlation was found between the interval between courses "
                "and radionecrosis.",
    },
}

# Clasificación de la reirradiación según el consenso ESTRO-EORTC
# (Andratschke et al., Lancet Oncol 2022;23:e469-e478)
# "cumulative": True si el consenso pide evaluar la dosis acumulada
reirradiation_types = {
    "Re-irradiation Type 1": {
        "cumulative": True,
        "definition": "The new treatment volume overlaps, fully or partially, "
                      "with a previously irradiated volume, whether or not "
                      "toxicity is a concern.",
        "when": "Part of the organ at risk (or target) received dose in a "
                "previous course and will receive dose again in the new one. Example: in-field "
                "re-irradiation of a spinal metastasis.",
        "calculation": "Cumulative dose is evaluated: all previous courses "
                       "(after the recovery you entered) + the planned course, "
                       "compared with the tolerance limit.",
    },
    "Re-irradiation Type 2": {
        "cumulative": True,
        "definition": "The irradiated volumes do not overlap, but there is "
                      "concern about toxicity from the cumulative dose.",
        "when": "The courses treat different volumes, but an organ at risk "
                "between them received relevant dose from more than one course. "
                "Example: adjacent fields that both dose the spinal cord or "
                "the brachial plexus.",
        "calculation": "Cumulative dose is evaluated: all previous courses "
                       "(after the recovery you entered) + the planned course, "
                       "compared with the tolerance limit.",
    },
    "Repeat organ irradiation": {
        "cumulative": False,
        "definition": "A new course is given to an organ that was already "
                      "irradiated, without overlap of the irradiated volumes "
                      "and without concern about cumulative toxicity.",
        "when": "The same organ is treated again in a different, "
                "non-overlapping region. Example: a new lung lesion in a "
                "different lobe, far from the previous high-dose region.",
        "calculation": "Cumulative dose is not required. It is shown for "
                       "reference only and is not compared with the "
                       "tolerance limit.",
    },
    "Repeat irradiation": {
        "cumulative": False,
        "definition": "A new course is given to a different region or organ, "
                      "without overlap and without concern about cumulative "
                      "toxicity.",
        "when": "The new treatment is anatomically separate from the previous "
                "one. Example: bone metastasis in the pelvis after previous "
                "brain radiotherapy.",
        "calculation": "Cumulative dose is not required. It is shown for "
                       "reference only and is not compared with the "
                       "tolerance limit.",
    },
}


# -------------------------------------------------------------------------
# Helper functions
# -------------------------------------------------------------------------
def biology_calculation(total_dose: float, fractions: int, ab: float, use_lql: bool = False):
    """
    Calcula BED y EQD2 con validación de seguridad.
    Soporta corrección LQL (Astrahan 2008) para dosis altas si use_lql=True.
    """
    if fractions <= 0 or ab <= 0:
        return 0.0, 0.0, 0.0

    d = total_dose / fractions  # Dosis por fracción

    # --- MODELO LQL (Linear-Quadratic-Linear) ---
    # Astrahan (2008): El umbral de transición (dT) es 2 * (alpha/beta)
    dt = 2 * ab

    if use_lql and d > dt:
        # Corrección para altas dosis (SBRT/SRS)
        # Parte A: Contribución hasta el umbral (Curva LQ)
        term_hq = dt * (1 + (dt / ab))

        # Parte B: Contribución lineal más allá del umbral
        term_lin = (d - dt) * (1 + ((2 * dt) / ab))

        # BED por fracción sumando ambas partes
        bed_per_frac = term_hq + term_lin
        bed = bed_per_frac * fractions
    else:
        # --- MODELO LQ ESTÁNDAR (Clásico) ---
        bed = total_dose * (1 + (d / ab))

    # Cálculo de EQD2 (Normalizado a 2Gy por fracción)
    # Se usa la fórmula estándar derivada del BED calculado
    eqd2 = bed / (1 + (2 / ab))

    return bed, eqd2, d


def max_physical_dose(bed_budget: float, fractions: int, ab: float, use_lql: bool = False) -> float:
    """
    Dosis física total máxima en `fractions` fracciones cuya BED no supera `bed_budget`.
    Inversa de biology_calculation (LQ; LQL si use_lql y d > dT = 2·α/β).
    """
    if bed_budget <= 0 or fractions <= 0 or ab <= 0:
        return 0.0
    n = fractions
    # LQ: D + D²/(n·α/β) = BED  ->  raíz positiva de la cuadrática
    total_lq = (n * ab / 2) * (-1 + (1 + 4 * bed_budget / (n * ab)) ** 0.5)
    dt = 2 * ab
    if use_lql and total_lq / n > dt:
        # LQL: BED/fx = dT(1 + dT/α/β) + (d − dT)(1 + 2dT/α/β), lineal en d
        bed_per_fx = bed_budget / n
        base = dt * (1 + dt / ab)
        slope = 1 + 2 * dt / ab
        d = dt + (bed_per_fx - base) / slope
        if d > dt:
            return d * n
    return total_lq


# -------------------------------------------------------------------------
# Sidebar
# -------------------------------------------------------------------------

# 3. Sidebar: Biological Configuration and Robustness Logic
# ===============================================================================
with st.sidebar:
    st.header("⚙️ Calculation Settings")
    mode = st.radio(
        "Calculation Mode",
        ["Re-irradiation", "Standard Comparison"],
        index=0
    )
    selection = st.selectbox(
        "Select Organ or Tissue Reference",
        list(clinical_data.keys())
    )

    # Default values from the database
    ab_default = clinical_data[selection]["ab"]
    source_ref = clinical_data[selection]["source"]
    limit_ref = clinical_data[selection]["limit"]
    limit_type_ref = clinical_data[selection]["limit_type"]

    # Alpha/Beta Ratio Input with manual override detection
    ab_user = st.number_input(
        f"Alpha/Beta Ratio for {selection}",
        min_value=0.5,
        max_value=20.0,
        value=ab_default,
        step=0.1,
        help="You can modify this value for custom calculations based on clinical criteria."
    )

    # Credibility and Traceability Logic
    if ab_user == ab_default:
        st.success(f"📚 **Reference Source:** {source_ref}")

    else:
        st.warning("⚠️ **Custom Value Applied**")
        st.info("The standard reference source no longer applies due to manual override.")

    reirr_constraint = reirradiation_constraints.get(selection)
    if mode == "Re-irradiation":
        if reirr_constraint is not None:
            st.caption(
                f"Re-irradiation cumulative constraint: {reirr_constraint['metric']} "
                f"≤ {reirr_constraint['eqd2']} Gy EQD2 "
                f"(α/β = {reirr_constraint['ab']} Gy)"
            )
        else:
            st.caption("No re-irradiation-specific cumulative constraint available.")
    else:
        st.caption(f"Suggested Dose Limit: {limit_ref} Gy {limit_type_ref} ")
    ab = ab_user

    if mode == "Re-irradiation":
        st.divider()
        st.header("⏳ Re-irradiation Parameters")

        # Recuperación: un % por cada curso previo (RT1..RT(n-1)),
        # evaluado en el momento del último curso planificado.
        n_courses_sidebar = st.session_state.get("n_courses", 2)
        last_label = f"RT{n_courses_sidebar}"
        if n_courses_sidebar > 2:
            example_note = (
                f"With {n_courses_sidebar} courses, the recovery of RT1 is the recovery "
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
        st.info(
            f"""
            **How recovery is applied**

            - Each percentage refers **only to its own course** and reduces
              only that course's BED.
            - It is measured **at the time of the planned course
              ({last_label})**, counting all the time elapsed since that course.
            - The planned course ({last_label}) is always counted at 100%.

            {example_note}
            """
        )
        recovery_percentages = []
        for i in range(1, n_courses_sidebar):
            recovery_percentages.append(st.number_input(
                f"Recovery of RT{i} effect at the time of {last_label} "
                f"for {selection} (%)",
                min_value=0,
                max_value=100,
                value=0,
                step=5,
                key=f"recovery_{i}",
                help=(
                    f"Percentage of the RT{i} biological dose (BED) that you consider "
                    f"has been recovered by this organ at risk at the time of "
                    f"{last_label} (the planned course), counting all the time "
                    f"elapsed since RT{i}. "
                    "0% = no recovery (full BED summation, most conservative). "
                    "This value is user-defined and must be clinically justified."
                ),
            ))
            # Sin meses (podrían ser valores por defecto): solo el orden temporal
            if n_courses_sidebar == 2:
                time_note = f"Covers all the time elapsed from RT{i} to {last_label}."
            elif i == 1:
                time_note = (f"Oldest course: it has had the **longest time** to "
                             f"recover before {last_label}.")
            else:
                time_note = (f"More recent than RT{i - 1}: it has had **less time** "
                             f"to recover before {last_label}.")
            st.caption(time_note)
        # Un curso más reciente ha tenido menos tiempo para recuperarse
        inconsistent = [
            (i + 1, j + 1)
            for i in range(len(recovery_percentages))
            for j in range(i + 1, len(recovery_percentages))
            if recovery_percentages[j] > recovery_percentages[i]
        ]
        if inconsistent:
            pairs = ", ".join(f"RT{j} > RT{i}" for i, j in inconsistent)
            st.warning(
                f"⚠️ Recovery of a more recent course is higher than that of an "
                f"older one ({pairs}). A more recent course has had less time to "
                "recover, and previously re-irradiated tissue may have a reduced "
                "recovery capacity. Please check that this is intended."
            )
        reirradiation_type = st.selectbox(
            "Re-irradiation classification (ESTRO-EORTC)",
            list(reirradiation_types.keys()),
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
MAX_COURSES = 6
COURSE_COLORS = ['#1f77b4', '#ff7f0e', '#2ca02c', '#9467bd', '#8c564b', '#e377c2']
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


def _course_key(index: int, field: str) -> str:
    # RT1/RT2 conservan las claves originales (dose_a, dose_b...) del modo estándar
    suffix = {1: "a", 2: "b"}.get(index, str(index))
    return f"{field}_{suffix}"


def render_course(index: int, title: str, short: str):
    """Columna de un curso: dosis, fracciones, LQL opcional y métricas BED/EQD2."""
    st.subheader(title)
    default_dose, default_frac = COURSE_DEFAULTS.get(index, EXTRA_COURSE_DEFAULT)
    total_dose = st.number_input(f"Total Dose {short} (Gy)", min_value=0.0,
                                 value=default_dose, key=_course_key(index, "dose"))
    fractions = st.number_input(f"Number of Fractions {short}", min_value=1,
                                value=default_frac, key=_course_key(index, "frac"))

    # --- LOGICA DUAL DE UMBRAL INTELIGENTE ---
    d_check = total_dose / fractions if fractions > 0 else 0
    astrahan_threshold = 2 * ab  # Umbral dinámico dT
    use_lql = False

    if d_check > astrahan_threshold:
        st.caption(
            f"⚠️ High Dose/Fx: Exceeds LQ validity for **{selection}**. "
            f"Consider enabling the LQL correction for improved accuracy."
        )
        use_lql = st.checkbox(
            "Enable LQL Correction (Astrahan 2008)",
            value=False,
            key=_course_key(index, "lql"),
            help=f"Standard LQ overestimates cell kill when dose per fraction > {astrahan_threshold:.1f} Gy for ***{selection}***."
        )

    bed, eqd2, dose_per_frac = biology_calculation(total_dose, fractions, ab, use_lql)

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
            "dose_per_fraction": dose_per_frac}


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

courses = []
for course_col, (index, (title, short)) in zip(st.columns(n_courses),
                                                enumerate(course_titles, start=1)):
    with course_col:
        courses.append(render_course(index, title, short))

# -------------------------------------------------------------------------
# Re-irradiation Analysis
# -------------------------------------------------------------------------
if mode == "Re-irradiation":

    st.divider()
    st.subheader("🔁 Cumulative Biological Dose Assessment")

    previous_courses = courses[:-1]
    planned_course = courses[-1]
    # BED efectivo de cada curso previo tras la recuperación indicada por el usuario
    for course, rec_pct in zip(previous_courses, recovery_percentages):
        course["recovery_percentage"] = rec_pct
        course["effective_bed"] = course["bed"] * (1 - rec_pct / 100)
    planned_course["recovery_percentage"] = None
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
    bed_cumulative = sum(c["effective_bed"] for c in courses)

    eqd2_cumulative = bed_cumulative / (1 + (2 / ab))

    col3, col4 = st.columns(2)
    with col3:
        st.metric("Cumulative BED", f"{bed_cumulative:.2f} Gy")
    with col4:
        st.metric("Cumulative EQD2", f"{eqd2_cumulative:.2f} Gy")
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

    report_constraint = None
    eqd2_compare = None
    ratio = None
    dose_budget = None

    if not requires_cumulative:
        verdict = "Not evaluated: cumulative assessment not required for this category."
        st.info(
            f"**{reirradiation_type}:** cumulative dose shown for reference only. "
            "No cumulative tolerance comparison is performed for this category."
        )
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
        constraint_ab = reirr_constraint["ab"]
        if abs(constraint_ab - ab) > 1e-9:
            # El límite se derivó con otro α/β: se recalcula la suma con ese α/β
            bed_compare = 0.0
            for c in courses:
                bed_c, _, _ = biology_calculation(c["total_dose"], c["fractions"],
                                                  constraint_ab, c["use_lql"])
                rec_c = (c["recovery_percentage"] or 0) / 100
                bed_compare += bed_c * (1 - rec_c)
            eqd2_compare = bed_compare / (1 + (2 / constraint_ab))
            st.caption(
                f"The constraint was derived with α/β = {constraint_ab} Gy. For the "
                f"comparison, cumulative EQD2 is recalculated with that value: "
                f"**{eqd2_compare:.2f} Gy**."
            )
        else:
            eqd2_compare = eqd2_cumulative

        ratio = eqd2_compare / reirr_constraint["eqd2"]
        report_constraint = reirr_constraint

        st.caption(
            f"⚠️ Comparison against the re-irradiation cumulative constraint for "
            f"{selection}: {reirr_constraint['metric']} ≤ {reirr_constraint['eqd2']} Gy "
            f"EQD2 (α/β = {constraint_ab} Gy). Source: {reirr_constraint['source']}."
        )
        st.caption(reirr_constraint["note"])
        st.caption(
            f"Enter, for each course, the dose to the organ at risk for this metric "
            f"({reirr_constraint['metric']}), not the prescription dose."
        )

        if ratio < 0.9:
            verdict = "Within re-irradiation cumulative constraint (model-based)"
            st.success(verdict)
        elif ratio < 1.0:
            verdict = "Borderline cumulative dose – caution advised"
            st.warning(verdict)
        else:
            verdict = "Above re-irradiation cumulative constraint – high risk"
            st.error(verdict)

        # --- Margen restante y dosis máxima para el curso planificado ---
        # Se calcula con el α/β del límite, igual que la comparación.
        previous_bed_c = 0.0
        for c in previous_courses:
            bed_c, _, _ = biology_calculation(c["total_dose"], c["fractions"],
                                              constraint_ab, c["use_lql"])
            previous_bed_c += bed_c * (1 - c["recovery_percentage"] / 100)
        eqd2_factor = 1 + (2 / constraint_ab)
        previous_eqd2_c = previous_bed_c / eqd2_factor
        budget_eqd2 = reirr_constraint["eqd2"] - previous_eqd2_c
        budget_green_eqd2 = 0.9 * reirr_constraint["eqd2"] - previous_eqd2_c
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
            budget_fx = sorted({1, 3, 5, 10, 15, 25, planned_course["fractions"]})
            budget_rows = []
            for n_fx in budget_fx:
                max_green = max_physical_dose(max(budget_green_eqd2, 0) * eqd2_factor,
                                              n_fx, constraint_ab, planned_lql)
                max_limit = max_physical_dose(budget_eqd2 * eqd2_factor,
                                              n_fx, constraint_ab, planned_lql)
                # Redondeo hacia abajo: el valor mostrado queda siempre por debajo
                budget_rows.append({
                    "Fractions": n_fx,
                    "Max total dose, green (< 0.9) (Gy)": math.floor(max_green * 100) / 100,
                    "Max dose/fx, green (Gy)": math.floor(max_green / n_fx * 100) / 100,
                    "Max total dose below constraint (< 1.0) (Gy)": math.floor(max_limit * 100) / 100,
                    "Max dose/fx below constraint (Gy)": math.floor(max_limit / n_fx * 100) / 100,
                })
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
                "Maximum physical dose to the organ at risk for the planned course, "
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
        effective_eqd2 = c["effective_bed"] / (1 + (2 / ab))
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
        marker_color=COURSE_COLORS[i % len(COURSE_COLORS)],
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
            help="Do not enter patient names or other personal identifiers.",
        )
        # Un intervalo por cada par de cursos consecutivos
        intervals = []
        for prev_c, next_c in zip(courses[:-1], courses[1:]):
            months = st.number_input(
                f"Time interval between {prev_c['name']} and {next_c['name']} (months)",
                min_value=0,
                value=12,
                step=1,
                key=f"interval_{prev_c['index']}",
            )
            intervals.append({"label": f"{prev_c['name']} to {next_c['name']}",
                              "months": months})
        dose_metric = st.text_input(
            "Dose metric used for the organ at risk",
            value=reirr_constraint["metric"] if reirr_constraint else "Dmax",
            help="Metric of the OAR doses entered for each course (e.g. Dmax, D0.03cc).",
        )
    with rep_col2:
        for c in courses:
            c["technique"] = st.text_input(
                f"{c['name']} technique (e.g. 3D-CRT, VMAT, SBRT)",
                key=f"technique_{c['index']}",
            )
        clinical_notes = st.text_area(
            "Clinical notes (e.g. rationale for the recovery assumption)"
        )

    # Aviso si se asume recuperación con poco tiempo entre ese curso y el planificado
    short_interval_courses = []
    for k, c in enumerate(previous_courses):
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
        return f"LQL (dT = {2 * ab:.1f} Gy)" if use_lql and dose_per_frac > 2 * ab else "LQ"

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
        "eqd2_compare": eqd2_compare,
        "ratio": ratio,
        "dose_budget": dose_budget,
        "verdict": verdict,
        "notes": clinical_notes,
    }

    st.download_button(
        "⬇️ Download PDF report",
        data=build_reirradiation_pdf(report_data),
        file_name="radcomp_reirradiation_"
                  + (re.sub(r"[^A-Za-z0-9_-]+", "_", case_id).strip("_") or "report")
                  + ".pdf",
        mime="application/pdf",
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
