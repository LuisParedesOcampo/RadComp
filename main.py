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
        "when": "Part of the organ at risk (or target) received dose in RT1 "
                "and will receive dose again in RT2. Example: in-field "
                "re-irradiation of a spinal metastasis.",
        "calculation": "Cumulative dose is evaluated: RT1 (after the recovery "
                       "you entered) + RT2, compared with the tolerance limit.",
    },
    "Re-irradiation Type 2": {
        "cumulative": True,
        "definition": "The irradiated volumes do not overlap, but there is "
                      "concern about toxicity from the cumulative dose.",
        "when": "RT1 and RT2 treat different volumes, but an organ at risk "
                "between them received relevant dose from both courses. "
                "Example: adjacent fields that both dose the spinal cord or "
                "the brachial plexus.",
        "calculation": "Cumulative dose is evaluated: RT1 (after the recovery "
                       "you entered) + RT2, compared with the tolerance limit.",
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


# -------------------------------------------------------------------------
# Sidebar
# -------------------------------------------------------------------------

# 3. Sidebar: Biological Configuration and Robustness Logic
# ===============================================================================
with st.sidebar:
    st.header("⚙️ Calculation Settings")
    mode = st.radio(
        "Calculation Mode",
        ["Standard Comparison", "Re-irradiation"],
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

        recovery_percentage = st.number_input(
            f"Estimated recovery of RT1 effect for {selection} (%)",
            min_value=0,
            max_value=100,
            value=0,
            step=5,
            help=(
                "Percentage of the RT1 biological dose (BED) that you consider "
                "has been recovered by this organ at risk before RT2. "
                "0% = no recovery (full BED summation, most conservative). "
                "This value is user-defined and must be clinically justified."
            ),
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
# ----------------------------------------------------------------------------------------------------------------
# 4. Main Layout: Comparative View
# -------------------------------------------------------------------------------------------------------------------
col1, col2 = st.columns(2)
# ------------------- Schedule A / RT1 -------------------
with (col1):
    title_a = "Schedule A (Reference)"
    if mode == "Re-irradiation":
        title_a = "Previous Radiation Course (RT1)"

    st.subheader(title_a)

    total_dose_a = st.number_input("Total Dose A (Gy)", min_value=0.0, value=45.0, key="dose_a")
    fractions_a = st.number_input("Number of Fractions A", min_value=1, value=25, key="frac_a")

    # --- LOGICA DUAL DE UMBRAL INTELIGENTE ---
    d_check_a = total_dose_a / fractions_a if fractions_a > 0 else 0
    astrahan_threshold = 2 * ab  # Umbral dinámico dT
    use_lql_a = False

    if d_check_a > astrahan_threshold:
        st.caption(
            f"⚠️ High Dose/Fx: Exceeds LQ validity for **{selection}**. "
            f"Consider enabling the LQL correction for improved accuracy."
        )
        use_lql_a = st.checkbox(
            "Enable LQL Correction (Astrahan 2008)",
            value=False,
            key="lql_a",
            help=f"Standard LQ overestimates cell kill when dose per fraction > {astrahan_threshold:.1f} Gy for ***{selection}***."

        )

    bed_a, eqd2_a, dose_per_frac_a = biology_calculation(total_dose_a, fractions_a,ab,use_lql_a)  # asi se pueden guardar los valores de una tupla

    st.metric("Dose per Fraction A", f"{dose_per_frac_a:.2f} Gy")
    st.metric("BED A", f"{bed_a:.2f} Gy")
    st.metric("EQD2 A", f"{eqd2_a:.2f} Gy")
    st.metric("Alpha/Beta Ratio", f"{ab:.2f}")
    if use_lql_a:
        st.caption("✅ LQL Model Active")
        st.warning(
            "⚠️ **Clinical Caution: Less Conservative Model**\n\n"
            "You are using the **LQL Model (Astrahan 2008)**, which corrects the overestimation of the standard LQ model.\n"
            "**Note:** Resulting biological doses (BED/EQD2) are **lower** than standard LQ values. "
            "Do not escalate physical dose solely based on this reduction without clinical justification."
        )
# ------------------- Schedule B / RT2 -------------------
with col2:
    title_b = "Schedule B (New)"
    if mode == "Re-irradiation":
        title_b = "Planned Radiation Course (RT2)"

    st.subheader(title_b)
    total_dose_b = st.number_input("Total Dose B (Gy)", min_value=0.0, value=30.0, key="dose_b")
    fractions_b = st.number_input("Number of Fractions B", min_value=1, value=10, key="frac_b")

    # --- LOGICA DUAL DE UMBRAL INTELIGENTE ---
    d_check_b = total_dose_b / fractions_b if fractions_b > 0 else 0
    # astrahan_threshold ya calculado arriba
    use_lql_b = False

    if d_check_b > astrahan_threshold:
        st.caption(
            f"⚠️ High Dose/Fx: Exceeds LQ validity for **{selection}**. "
            f"Consider enabling the LQL correction for improved accuracy."
        )
        use_lql_b = st.checkbox(
            "Enable LQL Correction (Astrahan 2008)",
            value=False,
            key="lql_b",
            help=f"Standard LQ overestimates cell kill when dose per fraction > {astrahan_threshold:.1f} Gy for ***{selection}***."
        )

    bed_b, eqd2_b, dose_per_frac_b = biology_calculation(total_dose_b, fractions_b, ab,use_lql_b)

    st.metric("Dose per Fraction B", f"{dose_per_frac_b:.2f} Gy")
    st.metric("BED B", f"{bed_b:.2f} Gy")
    st.metric("EQD2 B", f"{eqd2_b:.2f} Gy")
    st.metric("Alpha/Beta Ratio", f"{ab:.2f}")
    if use_lql_b:
        st.caption("✅ LQL Model Active")
        st.warning(
            "⚠️ **Clinical Caution: Less Conservative Model**\n\n"
            "You are using the **LQL Model (Astrahan 2008)**, which corrects the overestimation of the standard LQ model.\n"
            "**Note:** Resulting biological doses (BED/EQD2) are **lower** than standard LQ values. "
            "Do not escalate physical dose solely based on this reduction without clinical justification."
        )

# -------------------------------------------------------------------------
# Re-irradiation Analysis
# -------------------------------------------------------------------------
if mode == "Re-irradiation":

    st.divider()
    st.subheader("🔁 Cumulative Biological Dose Assessment")

    rec = recovery_percentage / 100
    effective_bed_a = bed_a * (1 - rec)
    remaining_percentage = 100 - recovery_percentage

    if recovery_percentage == 0:
        st.warning(
            f"""
            **Conservative assumption applied**

            - No biological recovery from previous irradiation is assumed.
            - 100% of the BED from RT1 is carried forward.

            This conservative approach is commonly used for critical organs
            and risk-averse clinical decision-making.
            """
        )
    else:
        st.info(
            f"""
            **User-defined biological recovery**

            - Organ at risk: **{selection}**
            - Recovery of RT1 effect entered by the user: **{recovery_percentage}%**
            - Remaining biological effect from RT1: **{remaining_percentage}%**

            The BED contribution from the previous irradiation course is
            reduced by this user-defined percentage before being combined
            with the new treatment. The recovery value is a clinical judgement
            of the user and is not derived from a built-in model.
            """
        )
    bed_cumulative = effective_bed_a + bed_b

    eqd2_cumulative = bed_cumulative / (1 + (2 / ab))

    col3, col4 = st.columns(2)
    with col3:
        st.metric("Cumulative BED", f"{bed_cumulative:.2f} Gy")
    with col4:
        st.metric("Cumulative EQD2", f"{eqd2_cumulative:.2f} Gy")

    report_constraint = None
    eqd2_compare = None
    ratio = None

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
            bed_a_c, _, _ = biology_calculation(total_dose_a, fractions_a, constraint_ab, use_lql_a)
            bed_b_c, _, _ = biology_calculation(total_dose_b, fractions_b, constraint_ab, use_lql_b)
            eqd2_compare = (bed_a_c * (1 - rec) + bed_b_c) / (1 + (2 / constraint_ab))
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

    st.caption(
        "⚠️ Cumulative dose estimates are model-based and do not replace "
        "DVH analysis or voxel-level dose accumulation."
    )

# --- VISUALIZATION SECTION ---

st.divider()
st.subheader("📊 Visual Biological Analysis")

# 1. Preparación de datos según el modo
if mode == "Re-irradiation":
    # Usamos la dosis efectiva de RT1 (con recuperación)
    # y la dosis de RT2 para mostrar el acumulado.

    # Calculamos el EQD2 efectivo de RT1 para que el "stack" sea matemáticamente correcto
    effective_eqd2_a = effective_bed_a / (1 + (2 / ab))

    label_a = "RT1 (Remaining Dose)"
    label_b = "RT2 (New Dose)"

    plot_values_a = [effective_bed_a, effective_eqd2_a]
    plot_values_b = [bed_b, eqd2_b]

    current_barmode = 'stack'
    y_axis_label = "Accumulated Dose (Gy)"
else:
    # Modo estándar: comparativa lateral simple
    label_a = "Schedule A (Ref)"
    label_b = "Schedule B (New)"

    plot_values_a = [bed_a, eqd2_a]
    plot_values_b = [bed_b, eqd2_b]

    current_barmode = 'group'
    y_axis_label = "Dose (Gy)"

# 2. Creación del gráfico
fig = go.Figure()

# Añadir Parte A (Base en Re-irrad o Izquierda en Estándar)
fig.add_trace(go.Bar(
    x=['BED (Gy)', 'EQD2 (Gy)'],
    y=plot_values_a,
    name=label_a,
    marker_color='#1f77b4',
    text=[f"{v:.1f}" for v in plot_values_a],
    textposition='auto',
))

# Añadir Parte B (Tope en Re-irrad o Derecha en Estándar)
fig.add_trace(go.Bar(
    x=['BED (Gy)', 'EQD2 (Gy)'],
    y=plot_values_b,
    name=label_b,
    marker_color='#ff7f0e',
    text=[f"{v:.1f}" for v in plot_values_b],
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
        interval_months = st.number_input(
            "Time interval between RT1 and RT2 (months)",
            min_value=0,
            value=12,
            step=1,
        )
        dose_metric = st.text_input(
            "Dose metric used for the organ at risk",
            value=reirr_constraint["metric"] if reirr_constraint else "Dmax",
            help="Metric of the OAR doses entered for each course (e.g. Dmax, D0.03cc).",
        )
    with rep_col2:
        technique_a = st.text_input("RT1 technique (e.g. 3D-CRT, VMAT, SBRT)")
        technique_b = st.text_input("RT2 technique (e.g. 3D-CRT, VMAT, SBRT)")
        clinical_notes = st.text_area(
            "Clinical notes (e.g. rationale for the recovery assumption)"
        )

    recovery_warning = ""
    if recovery_percentage > 0 and interval_months < 6:
        recovery_warning = (
            "Recovery assumed with an interval shorter than 6 months. Most "
            "re-irradiation guidelines assume little or no recovery for such "
            "short intervals."
        )
        st.warning(f"⚠️ {recovery_warning}")

    def _model_label(use_lql, dose_per_frac):
        return f"LQL (dT = {2 * ab:.1f} Gy)" if use_lql and dose_per_frac > 2 * ab else "LQ"

    report_data = {
        "case_id": case_id,
        "organ": selection,
        "dose_metric": dose_metric,
        "reirradiation_type": reirradiation_type,
        "reirradiation_definition": reirradiation_types[reirradiation_type]["definition"],
        "requires_cumulative": requires_cumulative,
        "interval_months": interval_months,
        "courses": [
            {"name": "RT1", "technique": technique_a, "total_dose": total_dose_a,
             "fractions": fractions_a, "dose_per_fraction": dose_per_frac_a,
             "model": _model_label(use_lql_a, dose_per_frac_a),
             "bed": bed_a, "eqd2": eqd2_a},
            {"name": "RT2", "technique": technique_b, "total_dose": total_dose_b,
             "fractions": fractions_b, "dose_per_fraction": dose_per_frac_b,
             "model": _model_label(use_lql_b, dose_per_frac_b),
             "bed": bed_b, "eqd2": eqd2_b},
        ],
        "ab": ab,
        "ab_source": source_ref if ab_user == ab_default else "custom value entered by the user",
        "recovery_percentage": recovery_percentage,
        "effective_bed_a": effective_bed_a,
        "recovery_warning": recovery_warning,
        "bed_cumulative": bed_cumulative,
        "eqd2_cumulative": eqd2_cumulative,
        "constraint": report_constraint,
        "eqd2_compare": eqd2_compare,
        "ratio": ratio,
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
