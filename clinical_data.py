"""
Clinical reference data for RadComp: alpha/beta ratios and first-course limits,
re-irradiation cumulative constraints and the ESTRO-EORTC classification.

Kept separate from the UI so it can be tested and reviewed on its own.
"""
from radcalc import biology_calculation, max_physical_dose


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
# "source" es la referencia del α/β y "limit_source" la del límite: ningún límite sin referencia comprobada.

clinical_data = {

    # =========================
    # Generic (α/β only)
    # =========================
    "OARs (General)": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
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
        "source": "Nieder et al., IJROBP 2006",
        "limit": 50.0,
        "limit_type": "Dmax",
        "limit_source": "Kirkpatrick et al., IJROBP 2010 (QUANTEC)",
    },
    "Brainstem": {
        "ab": 2.0,
        "source": "Lambrecht et al., Radiother Oncol 2018 (EPTN consensus)",
        "limit": 54.0,
        "limit_type": "Dmax",
        "limit_source": "Mayo et al., IJROBP 2010 (QUANTEC)",
    },
    "Brain (Healthy Tissue)": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 60.0,
        "limit_type": "Surrogate",
        "limit_source": "Marks et al., IJROBP 2010 (QUANTEC)",
    },

    "Optic Nerve / Chiasm": {
        "ab": 2.0,
        "source": "Lambrecht et al., Radiother Oncol 2018 (EPTN consensus)",
        "limit": 52.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions",
    },
    "Temporal Lobe": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 65.0,
        "limit_type": "Dmax",
        "limit_source": "Lee et al., IJROBP 2019, nasopharyngeal carcinoma guideline, D0.03cc, early-stage tumors"
    },
    # =========================
    # Thorax
    # =========================
    "Heart": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 26,
        "limit_type": "Dmean",
        "limit_source": "Marks et al., IJROBP 2010 (QUANTEC), pericardium",
    },
    "Lung (Healthy Tissue)": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 30.0,
        "limit_type": "V20",
        "limit_unit": "%",  # V20 ≤ 30–35% del volumen pulmonar (neumonitis ≤ 20%)
        "limit_source": "Marks et al., IJROBP 2010 (QUANTEC)",
    },

    "Bronchial Tree / Trachea": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 69.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions",
    },
    "Aorta": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 76.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions, great vessels",
    },
    "Chest Wall / Skin": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 76.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions, skin",
    },
    # =========================
    # Abdomen / Pelvis
    # =========================
    "Liver": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 30.0,
        "limit_type": "Dmean",
        "limit_source": "Pan et al., IJROBP 2010 (QUANTEC)",
    },
    "Kidney": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 18.0,
        "limit_type": "Dmean",
        "limit_source": "Dawson et al., IJROBP 2010 (QUANTEC), both kidneys",
    },
    "Stomach": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 60.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions",
    },
    "Duodenum": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 60.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions",
    },
    "Small Bowel": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 54.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions",
    },
    "Sigmoid": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 70.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions, colon",
    },
    "Colon": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 70.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions",
    },
    "Esophagus": {
        "ab": 3.0,  # efectos tardíos (el Dmean < 34 Gy de QUANTEC es para toxicidad tardía)
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 34.0,
        "limit_type": "Dmean",
        "limit_source": "Werner-Wasik et al., IJROBP 2010 (QUANTEC), acute esophagitis",
    },
    "Rectum": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 79.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions",
    },
    "Bladder": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 79.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions",
    },
    "Sacral Plexus": {
        "ab": 2.0,
        "source": "Slevin et al. 2021 (neural tissue)",
        "limit": 60.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions",
    },

    # =========================
    # Head and Neck
    # =========================
    "Parotid Glands": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 25.0,
        "limit_type": "Dmean",
        "limit_source": "Deasy et al., IJROBP 2010 (QUANTEC), both glands",
    },

    "Brachial Plexus": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 66.0,
        "limit_type": "Dmax",
        "limit_source": "Timmerman, IJROBP 2022, 30 fractions",
    },
    "Carotid Artery": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": None,
        "limit_type": "None"
    },
    "Mandible": {
        "ab": 3.0,
        "source": "Day et al., Tech Innov Patient Support Radiat Oncol 2025",
        "limit": 70.0,
        "limit_type": "Dmax",
        "limit_source": "Lee et al., IJROBP 2019, nasopharyngeal carcinoma guideline, D2%"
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
        "ab": 3.5,
        "source": "START pilot and START A trials, as cited by Brunt et al., J Clin Oncol 2020",
        "limit": None,
        "limit_type": "None"
    },
    "Lung (NSCLC)": {
        "ab": 10.0,
        "source": "Cancer Care Ontario guideline (early-stage NSCLC)",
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

ARS_2025 = (
    "Simone et al., IJROBP 2025 (American Radium Society guideline on "
    "re-irradiation for NSCLC)"
)
ARS_NOTE = (
    "Composite dose without a recovery discount, based on limited data. The "
    "guideline does not state the α/β; RadComp uses 3 Gy."
)

# Slevin et al. 2021, tabla 3: solo el máximo de vejiga alcanzó consenso (≥ 75%).
SLEVIN_2021 = (
    "Slevin et al., Radiother Oncol 2021 (international Delphi on pelvic SABR "
    "re-irradiation)"
)
SLEVIN_BOWEL_NOTE = (
    "Maximum proposed for intervals of at least 12 months, allowing for recovery, "
    "so entering additional recovery is less conservative. It did not reach the "
    "75% agreement needed for consensus. Without recovery, the optimal value was "
    "80 Gy (no consensus). Other reported values: 110 Gy (Abusaris et al. 2012), "
    "95 Gy (Li et al. 2023) and 89.9 Gy D0.1cc (Pagett et al. 2025)."
)

CHUONG_2021 = (
    "Chuong et al., Adv Radiat Oncol 2021 (MR-guided abdominopelvic re-irradiation, "
    "11 patients)"
)

DAY_2025 = (
    "Day et al., Tech Innov Patient Support Radiat Oncol 2025 (in-house expert "
    "consensus, University Hospital Zurich)"
)
DAY_NOTE = (
    "Guide value from the experts of a single center, still being evaluated in a "
    "prospective cohort, so not an established tolerance. 80 Gy is the highest value "
    "they accept; their planning objective is 60 Gy. For D1cc they use 54 Gy "
    "(objective) and 70 Gy (highest accepted). No recovery is assumed."
)

# Los límites de dosis media (metric == "Dmean") se destacan en toda la interfaz.
MEAN_DOSE_NOTICE = (
    "MEAN DOSE limit (Dmean), not maximum dose. For every course, enter the mean "
    "dose to the organ, not the maximum dose or the prescription dose."
)


def mean_dose_notice(constraint):
    """Aviso de dosis media, con la aclaración del volumen si el órgano la necesita."""
    return " ".join(filter(None, [MEAN_DOSE_NOTICE, constraint.get("mean_dose_volume")]))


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
        "eqd2": 85.0, "metric": "Dmax", "ab": 3.0,
        "source": ARS_2025,
        "note": ARS_NOTE + " Other reported values: cumulative Dmax > 95 Gy had a "
                "1-year plexopathy-free rate of 67% vs 86% (Chen et al. 2017), "
                "83–95 Gy (Dabaghmanesh et al. 2024) and < 103 Gy with "
                "α/β = 3 Gy (Dibs et al. 2025).",
    },
    "Carotid Artery": {
        "eqd2": 120.0, "metric": "D1cc", "ab": 3.0,
        "source": "Embring et al., Cancers 2021",
        "note": "Risk of carotid blowout. The best cut-off was 119 Gy cumulative, with only 2 blowouts "
                "in 54 patients, and the authors support the 120 Gy proposed by Garg et al. 2016. Other "
                "reported value: 125 Gy (Dabaghmanesh et al. 2024).",
    },
    "Mandible": {"eqd2": 120.0, "metric": "D0.03cc", "ab": 3.0,
                 "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},
    "Esophagus": {"eqd2": 100.0, "metric": "D0.03cc", "ab": 3.0,
                  "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},
    "Bronchial Tree / Trachea": {
        "eqd2": 110.0, "metric": "Dmax", "ab": 3.0,
        "source": ARS_2025,
        "note": ARS_NOTE + " Other reported value: 130 Gy D0.03cc "
                "(Dabaghmanesh et al. 2024).",
    },
    "Aorta": {"eqd2": 120.0, "metric": "D1cc", "ab": 3.0,
              "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},
    "Chest Wall / Skin": {"eqd2": 105.0, "metric": "D0.03cc", "ab": 3.0,
                          "source": DABAGHMANESH_2024, "note": DABAGHMANESH_NOTE},

    # Pelvis / abdomen: Slevin et al. 2021 (elegido por Luis, dic 2026)
    "Rectum": {"eqd2": 100.0, "metric": "D0.5cc", "ab": 3.0,
              "source": SLEVIN_2021, "note": SLEVIN_BOWEL_NOTE},
    "Sigmoid": {"eqd2": 100.0, "metric": "D0.5cc", "ab": 3.0,
               "source": SLEVIN_2021, "note": SLEVIN_BOWEL_NOTE},
    "Colon": {"eqd2": 100.0, "metric": "D0.5cc", "ab": 3.0,
             "source": SLEVIN_2021, "note": SLEVIN_BOWEL_NOTE},
    "Small Bowel": {
        "eqd2": 90.0, "metric": "D0.5cc", "ab": 3.0,
        "source": SLEVIN_2021,
        "note": "Maximum proposed for intervals of at least 12 months, allowing for "
                "recovery, so entering additional recovery is less conservative. It "
                "did not reach consensus (41% agreement). Without recovery, the "
                "optimal value proposed was 70 Gy (no consensus). Other reported "
                "values: 110 Gy (Abusaris et al. 2012), 98 Gy (Smith et al. 2020), "
                "95 Gy (Li et al. 2023) and 78.8 Gy D0.1cc (Pagett et al. 2025).",
    },
    # Estómago y duodeno: añadidos por decisión de Luis (dic 2026) como guía sin consenso.
    "Stomach": {"eqd2": 80.0, "metric": "D0.1cc", "ab": 3.0,
               "source": DAY_2025, "note": DAY_NOTE},
    "Duodenum": {"eqd2": 80.0, "metric": "D0.1cc", "ab": 3.0,
                "source": DAY_2025, "note": DAY_NOTE},
    # Único límite de dosis media (elegido por Luis, dic 2026, como guía sin consenso)
    "Liver": {
        "eqd2": 30.0, "metric": "Dmean", "ab": 3.0,
        "source": DAY_2025,
        "note": "Mean dose to the liver minus the GTV, using the same liver volume in "
                "every course. Guide value from the experts of a single center, still "
                "being evaluated in a prospective cohort, so not an established "
                "tolerance. 30 Gy is the highest value they accept; their planning "
                "objective is 25 Gy. They also limit D700cc to 18 Gy (objective) and "
                "25 Gy (highest accepted). No recovery is assumed. EQD2 calculated "
                "from the mean physical dose underestimates the true mean EQD2 when "
                "the dose is not uniform.",
    },
    "Lung (Healthy Tissue)": {
        "eqd2": 22.0, "metric": "Dmean", "ab": 3.0,
        "source": DAY_2025,
        "note": "Mean dose to both lungs minus the GTV, using the same lung volume in every "
                "course. Planning objective of the experts of a single center, not an established "
                "tolerance; the highest value they accept is 26 Gy. In one series, patients with "
                "grade 3 or higher lung toxicity had an average composite mean of 22.5 Gy "
                "(reported by Simone et al. 2025). That guideline recommends V20 below 40%, which "
                "RadComp does not check. EQD2 calculated from the mean physical dose "
                "underestimates the true mean EQD2 when the dose is not uniform: a mean of 20 Gy "
                "in 30 fractions counts as 14.67 Gy.",
    },
    "Heart": {
        "eqd2": 20.0, "metric": "Dmean", "ab": 3.0,
        "source": ARS_2025,
        "note": "No mean heart dose is established for re-irradiation. This is the first-course "
                "value that the guideline describes as commonly recommended (below 20 Gy), applied "
                "here to the sum of all courses, as the experts in Rulach et al. 2021 advise for "
                "lack of data. The guideline asks for a mean dose as low as reasonably achievable "
                "and V40 below 50%, which RadComp does not check. Cardiac risk has no known safe "
                "threshold. No recovery is assumed. EQD2 calculated from the mean physical dose "
                "underestimates the true mean EQD2 when the dose is not uniform: a mean of 20 Gy "
                "in 30 fractions counts as 14.67 Gy.",
    },
    # Elegido por Luis (dic 2026): mismo valor en el límite normal, como el corazón
    "Kidney": {
        "eqd2": 18.0, "metric": "Dmean", "ab": 3.0,
        "source": CHUONG_2021,
        "mean_dose_volume": "Use the mean dose of both kidneys together, not that of one kidney. "
                            "This limit does not apply to a single or transplanted kidney or to "
                            "reduced renal function, which need a stricter one.",
        "note": "Cumulative mean dose to both kidneys that the authors typically used as a planning "
                "limit, together with 30 Gy for the liver. It is not an established tolerance: they "
                "state that no re-irradiation limits are defined, and only 11 patients were treated, "
                "with no grade 3 or higher toxicity after a median of 14 months, a short time for "
                "late kidney damage. It is the same as the first-course limit, because the kidney "
                "shows no long-term recovery (Nieder et al. 2000). If the mean dose to one kidney "
                "is above 18 Gy, QUANTEC limits V6 of the other to below 30%, which RadComp does "
                "not check. Day et al. 2025 use D200cc instead: 15 Gy (objective) and 20 Gy "
                "(highest accepted). EQD2 calculated from the mean physical dose underestimates "
                "the true mean EQD2 when the dose is not uniform: a mean of 18 Gy in 30 fractions "
                "counts as 12.96 Gy.",
    },
    "Bladder": {
        "eqd2": 110.0, "metric": "D0.5cc", "ab": 3.0,
        "source": SLEVIN_2021,
        "note": "Maximum for intervals of at least 12 months, allowing for recovery "
                "(consensus, 81% agreement), so entering additional recovery is less "
                "conservative. Without recovery, the optimal value proposed was "
                "80 Gy (no consensus). Other reported values: 120 Gy (Abusaris et "
                "al. 2012), 110 Gy D0.1cc (Pagett et al. 2025) and 95 Gy (Li et al. "
                "2023).",
    },
    # Valor elegido por Luis (dic 2026) entre 67, 74.4 y 85 Gy. La cifra de Smith et al.
    # se toma de las tablas de Slevin et al. 2021 y 2025 (α/β = 2, D0.1cc).
    "Sacral Plexus": {
        "eqd2": 74.4, "metric": "D0.1cc", "ab": 2.0,
        "source": "Smith et al., Adv Radiat Oncol 2020 (pelvic SBRT re-irradiation, "
                  "30 patients), as tabulated by Slevin et al., Clin Oncol 2025",
        "note": "No firm consensus. Smith et al. assumed recovery of up to one "
                "third for sacral nerve roots (median interval 42 months), so "
                "be cautious with short intervals or when entering additional "
                "recovery. Other values (Delphi, Slevin et al. 2021): 67 Gy "
                "optimal without recovery (79% agreement) and up to 85 Gy after "
                "≥ 12 months (no consensus). Not a plexopathy threshold: grade 3 "
                "neuropathy has been reported at 78–90 Gy cumulative EQD2 to the "
                "cauda equina (α/β = 3 Gy) after carbon ion re-irradiation.",
    },

    # Cerebro
    "Brain (Healthy Tissue)": {
        "eqd2": 100.0, "metric": "Dmax", "ab": 2.0,
        "source": "Mayer & Sminia, IJROBP 2008 (radionecrosis at cumulative "
                  "EQD2 > 100 Gy)",
        "note": "No correlation was found between the interval between courses "
                "and radionecrosis.",
    },
}

# Grado de acuerdo de cada límite, tal como se muestra al usuario.
_EVIDENCE = {
    "Carotid Artery": "No consensus (single retrospective series)",
    "Spinal Cord": "No consensus (retrospective data)",
    "Brain (Healthy Tissue)": "No consensus (literature review)",
    "Brachial Plexus": "Guideline (ARS expert panel, limited data)",
    "Bronchial Tree / Trachea": "Guideline (ARS expert panel, limited data)",
    "Rectum": "No consensus (expert panel proposal)",
    "Sigmoid": "No consensus (expert panel proposal)",
    "Colon": "No consensus (expert panel proposal)",
    "Small Bowel": "No consensus (expert panel proposal)",
    "Stomach": "No consensus (experts of a single center)",
    "Duodenum": "No consensus (experts of a single center)",
    "Liver": "No consensus (experts of a single center)",
    "Lung (Healthy Tissue)": "No consensus (experts of a single center)",
    "Heart": "No consensus for re-irradiation (first-course value)",
    "Kidney": "No consensus (planning limit of a single center)",
    "Bladder": "Consensus (expert panel, 81% agreement)",
    "Sacral Plexus": "No consensus (single retrospective series)",
    **{organ: "No consensus (literature review)" for organ, c in
       reirradiation_constraints.items() if c["source"] == DABAGHMANESH_2024},
}

# Última revisión de la bibliografía (AAAA-MM-DD). Se actualizan en cada revisión
# mensual, aunque ningún límite cambie, y por separado.
CONSTRAINTS_REVIEWED = "2026-12-28"   # límites de reirradiación
NORMAL_LIMITS_REVIEWED = "2026-12-29"  # límites normales y los del modo comparación

# ---------------------------------------------------------------------------
# Límite normal (sin reirradiación) de cada órgano y regla que elige entre los dos
# ---------------------------------------------------------------------------
# Propuesta de Luis (dic 2026): los límites de reirradiación ya permiten algo de
# recuperación, así que solo se usan si ha pasado el intervalo mínimo y todos los % son 0.
# En otro caso se usa el límite normal. Se compara con la misma métrica que el de reirradiación.
SLEVIN_NORMAL = {
    "source": SLEVIN_2021,
    "evidence": "No consensus (expert panel proposal)",
    "note": "Optimal value proposed without recovery, based on limits for a first SABR course "
            "used cumulatively. It did not reach consensus.",
}
EPTN_2018 = "Lambrecht et al., Radiother Oncol 2018 (European Particle Therapy Network consensus)"
LEE_2019 = "Lee et al., IJROBP 2019 (international guideline for nasopharyngeal carcinoma)"
STRAUSS_2019 = "Strauss et al., BMC Cancer 2019 (SCALOP-2 pancreatic cancer trial protocol)"
_STRAUSS_NORMAL = {
    "eqd2": 60.0, "ab": 3.0, "source": STRAUSS_2019, "evidence": "No consensus (trial protocol)",
    "note": "Highest D0.1cc allowed in one course of 28 or 30 fractions; the optimal value was "
            "58 Gy. It is also the planning objective of Day et al. 2025 for re-irradiation.",
}

TIMMERMAN_2022 = "Timmerman, IJROBP 2022 (Table 11, 30 fractions)"


def _timmerman_normal(eqd2, note):
    """Elegida por Luis (dic 2026) para los órganos sin otro máximo propio. El valor se usa como EQD2."""
    return {
        "eqd2": eqd2, "ab": 3.0, "source": TIMMERMAN_2022,
        "evidence": "No consensus (one author's tables, largely unvalidated)",
        "note": f"{note} The table for 30 fractions is taken as the reference for conventional "
                "treatments at 2 Gy per fraction, so its doses are used as EQD2 without conversion.",
    }


_NORMAL_LIMITS = {
    "Spinal Cord": {
        "eqd2": 50.0, "ab": 2.0,
        "source": "Kirkpatrick et al., IJROBP 2010 (QUANTEC)",
        "evidence": "Review (QUANTEC)",
        "note": "Customary limit at 2 Gy per fraction. The estimated risk of myelopathy is below "
                "1% at 54 Gy.",
    },
    "Brainstem": {
        "eqd2": 54.0, "ab": 2.0, "source": EPTN_2018, "evidence": "Consensus (EPTN)",
        "note": "D0.03cc of the interior of the brainstem; 60 Gy is accepted at its surface.",
    },
    "Optic Nerve / Chiasm": {
        "eqd2": 55.0, "ab": 2.0, "source": EPTN_2018, "evidence": "Consensus (EPTN)",
        "note": "D0.03cc of the chiasm and the optic nerves.",
    },
    "Brain (Healthy Tissue)": {
        "eqd2": 60.0, "ab": 3.0,
        "source": "Lawrence et al., IJROBP 2010 (QUANTEC)",
        "evidence": "Review (QUANTEC)",
        "note": "Lower end of the 60 to 84 Gy range given for a 5% risk of radionecrosis, whose "
                "central estimate is 72 Gy.",
    },
    "Temporal Lobe": {
        "eqd2": 65.0, "ab": 3.0, "source": LEE_2019, "evidence": "Guideline (expert panel)",
        "note": "Desirable D0.03cc for early-stage tumors; 70 Gy for advanced stages and 72 Gy as "
                "the highest accepted. Doses given at about 2 Gy per fraction.",
    },
    "Brachial Plexus": {
        "eqd2": 66.0, "ab": 3.0, "source": LEE_2019, "evidence": "Guideline (expert panel)",
        "note": "Desirable D0.03cc; 70 Gy is the highest accepted. RTOG 0617 also used 66 Gy.",
    },
    "Mandible": {
        "eqd2": 70.0, "ab": 3.0, "source": LEE_2019, "evidence": "Guideline (expert panel)",
        "note": "Given as D2%; comparing it with D0.03cc, as RadComp does, is slightly stricter. "
                "75 Gy is the highest accepted.",
    },
    "Esophagus": _timmerman_normal(
        60.0, "Maximum point dose; the same table also limits D5cc to 51 Gy."),
    "Bronchial Tree / Trachea": _timmerman_normal(
        69.0, "Maximum point dose of the trachea and large bronchi; the same table also limits "
              "D5cc to 60 Gy."),
    "Stomach": _STRAUSS_NORMAL,
    "Duodenum": _STRAUSS_NORMAL,
    "Liver": {
        "eqd2": 30.0, "ab": 3.0, "source": STRAUSS_2019, "evidence": "No consensus (trial protocol)",
        "note": "Highest mean dose allowed in one course; the optimal value was 28 Gy. It is the same "
                "as the re-irradiation limit.",
    },
    "Lung (Healthy Tissue)": {
        "eqd2": 20.0, "ab": 3.0, "source": "Marks et al., IJROBP 2010 (QUANTEC)",
        "evidence": "Review (QUANTEC)",
        "note": "Lower end of the 20 to 23 Gy range advised for the mean lung dose with "
                "conventional fractionation, to keep the risk of pneumonitis at or below 20%. The "
                "same review limits V20 to 30–35%.",
    },
    "Heart": {
        "eqd2": 20.0, "ab": 3.0, "source": ARS_2025,
        "evidence": "Guideline (commonly recommended value)",
        "note": "Mean heart dose of a definitive first course. It is the same as the re-irradiation "
                "limit.",
    },
    "Kidney": {
        "eqd2": 18.0, "ab": 3.0, "source": "Dawson et al., IJROBP 2010 (QUANTEC)",
        "evidence": "Review (QUANTEC)",
        "note": "Mean dose to both kidneys for an estimated risk of kidney injury below 5%, with "
                "conventional fractionation. It is the same as the re-irradiation limit.",
    },
    "Sacral Plexus": {
        "eqd2": 67.0, "ab": 2.0, "source": SLEVIN_2021,
        "evidence": "Consensus (expert panel, 79% agreement)",
        "note": "Optimal value without recovery, based on the limit for a first SABR course used "
                "cumulatively.",
    },
    # Elegidos por Luis (dic 2026)
    "Rectum": {"eqd2": 80.0, "ab": 3.0, **SLEVIN_NORMAL},
    "Sigmoid": {"eqd2": 80.0, "ab": 3.0, **SLEVIN_NORMAL},
    "Colon": {"eqd2": 80.0, "ab": 3.0, **SLEVIN_NORMAL},
    "Small Bowel": {"eqd2": 70.0, "ab": 3.0, **SLEVIN_NORMAL},
    "Bladder": {"eqd2": 80.0, "ab": 3.0, **SLEVIN_NORMAL},
    "Aorta": _timmerman_normal(
        76.0, "Maximum point dose of the great vessels, compared here with D1cc; the same table "
              "also limits D10cc to 60 Gy."),
    "Chest Wall / Skin": _timmerman_normal(
        76.0, "Maximum point dose of the skin; the table gives no value for the chest wall."),
    # Pedido por Luis (dic 2026) aunque haya poco consenso: ninguna fuente da una tolerancia propia.
    "Carotid Artery": _timmerman_normal(
        76.0, "Extrapolated: maximum point dose of the great vessels, compared here with D1cc. The "
              "table does not name the carotid and no tolerance is established for it (Lee et al. "
              "2019 advise as low as reasonably achievable)."),
}

# Intervalo mínimo que indica la fuente de cada límite de reirradiación. Las demás fuentes
# no lo indican: RadComp exige entonces 6 meses como precaución.
_SOURCE_INTERVALS = {
    "Spinal Cord": 6,     # Nieder et al. 2006
    "Sacral Plexus": 6,   # Smith et al. 2020 (criterio de inclusión)
    "Rectum": 12, "Sigmoid": 12, "Colon": 12, "Small Bowel": 12, "Bladder": 12,  # Slevin et al. 2021
}
_CAUTION_INTERVAL = 6
for _organ, _normal in _NORMAL_LIMITS.items():
    _constraint = reirradiation_constraints[_organ]
    _constraint["normal_limit"] = {**_normal, "reviewed": NORMAL_LIMITS_REVIEWED}
    # Con el mismo valor en los dos límites, los meses no deciden nada
    if _normal["eqd2"] != _constraint["eqd2"]:
        _constraint["min_interval_months"] = _SOURCE_INTERVALS.get(_organ, _CAUTION_INTERVAL)
        _constraint["interval_from_source"] = _organ in _SOURCE_INTERVALS


for _data in clinical_data.values():
    if _data["limit"] is not None:
        _data["limit_reviewed"] = NORMAL_LIMITS_REVIEWED


# Línea fija junto al semáforo, en todos los órganos (petición de Luis, dic 2026)
SHORT_INTERVAL_NOTE = (
    "If less than 6 months have passed since the last treatment, evidence is very limited: "
    "clinical review is required even if the dose is within the limit."
)

INTERVAL_PENDING = (
    "Enter the months from the last course that irradiated this organ to choose the limit. "
    "Until then the cumulative dose is not compared."
)


def limit_choice(constraint, previous):
    """Which of the two limits applies, and why.

    `previous`: (dose, months to the planned course or None, recovery %) of each previous
    course, oldest first. Courses with no dose to the organ do not count. Returns
    - "order": the months are impossible, a more recent course is further from the planned one
    - None: the organ does not have two different limits
    - "pending": the months of the last course that irradiated the organ are missing
    - "first", "short", "recovery": normal limit (no previous dose, interval below the
      minimum, or recovery entered, which would be counted twice)
    - "reirradiation": re-irradiation limit"""
    if not constraint:
        return None
    # También los cursos sin dosis al órgano: el orden es temporal
    known = [months for _, months, _ in previous if months is not None]
    if known != sorted(known, reverse=True):
        return "order"
    if "min_interval_months" not in constraint:
        return None
    irradiated = [(months, recovery) for dose, months, recovery in previous if dose > 0]
    if not irradiated:
        return "first"
    if irradiated[-1][0] is None:
        return "pending"
    if last_interval(previous) < constraint["min_interval_months"]:
        return "short"
    return "recovery" if any(recovery > 0 for _, recovery in irradiated) else "reirradiation"


def last_interval(previous):
    """Months from the most recent course that irradiated the organ, or None."""
    return min((months for dose, months, _ in previous if dose > 0 and months is not None),
               default=None)


def applicable_constraint(constraint, choice):
    """The limit to compare with, or None while the months are missing or impossible."""
    if choice in ("pending", "order"):
        return None
    if choice in ("first", "short", "recovery"):
        return {**constraint, **constraint["normal_limit"]}
    return constraint


def recovery_limit_note(constraint):
    """Warning to show before a recovery percentage is entered, or None."""
    if not constraint or "min_interval_months" not in constraint:
        return None
    return (f"If you enter a recovery percentage, the limit will be stricter: RadComp will use the "
            f"normal limit, {constraint['normal_limit']['eqd2']:g} Gy, instead of the re-irradiation "
            f"limit, {constraint['eqd2']:g} Gy, as it does when less than "
            f"{constraint['min_interval_months']} months have passed. The re-irradiation limit "
            f"already allows for some recovery, so using both would count it twice.")


def limit_notice(constraint, choice, months):
    """Which limit is in use and why, or None if there is nothing to say.

    `constraint`: entry of reirradiation_constraints, not the applicable one.
    `months`: result of last_interval."""
    if choice in (None, "pending", "order"):
        return None
    minimum = constraint["min_interval_months"]
    normal = f"Limit in use: {constraint['normal_limit']['eqd2']:g} Gy, the normal limit, because"
    reirradiation = f"{constraint['eqd2']:g} Gy"
    elapsed = f"{months} month{'' if months == 1 else 's'}"
    if choice == "first":
        return f"{normal} no previous course gave dose to this organ."
    if choice == "short":
        basis = ("" if constraint["interval_from_source"] else
                 " (a RadComp precaution, its source does not state a minimum interval)")
        return (f"{normal} the last treatment that irradiated this organ was {elapsed} before. The "
                f"re-irradiation limit, {reirradiation}, applies only from {minimum} months{basis}.")
    if choice == "recovery":
        return (f"{normal} you entered a recovery percentage. The re-irradiation limit, "
                f"{reirradiation}, already allows for some recovery, so using both would count it "
                f"twice. It applies only with 0% in every previous course.")
    return (f"Limit in use: {reirradiation}, the re-irradiation limit, because the last treatment "
            f"that irradiated this organ was {elapsed} before (minimum {minimum}) and no recovery "
            f"was entered.")


def months_order_warning(pairs):
    """`pairs`: (i, j) where the more recent course j has more months than the older i."""
    if not pairs:
        return None
    listed = ", ".join(f"RT{j} > RT{i}" for i, j in pairs)
    return (f"Check the months: a more recent course cannot be further from the planned course "
            f"than an older one ({listed}). Until this is corrected the cumulative dose is not "
            f"compared and the PDF report is not available.")


# Condiciones de cada curso con las que se publicó el límite de reirradiación de la médula.
# Nieder 2006: riesgo bajo hasta 135.5 Gy₂ si cada curso es ≤ 98 Gy₂ (y ≥ 6 meses).
# Sahgal 2021 (HyTEC), SBRT en 1-5 fracciones: ≤ 25 Gy EQD2 y ≤ 50% del total.
reirradiation_constraints["Spinal Cord"]["course_conditions"] = {
    "max_course_bed": 98, "max_course_bed_source": "Nieder et al. 2006",
    "sbrt_max_fractions": 5, "sbrt_max_eqd2": 25, "sbrt_max_share": 0.5,
    "sbrt_source": "Sahgal et al. 2021",
}


def course_checks(constraint, choice, courses):
    """What the sum cannot show when the re-irradiation limit is in use.

    `courses`: dicts with name, total_dose and fractions; the last one is planned. Always LQ.
    Returns (above, conditions): `above` explains that the planned course alone is over the
    normal limit, or None; `conditions` lists the conditions of the limit that are not met."""
    if choice != "reirradiation":
        return None, []
    planned = courses[-1]
    normal = constraint["normal_limit"]
    _, eqd2, _ = biology_calculation(planned["total_dose"], planned["fractions"], normal["ab"])
    above = None
    if eqd2 > normal["eqd2"] + 1e-9:
        above = (f"{planned['name']} on its own gives {eqd2:.2f} Gy EQD2 (α/β = {normal['ab']:g} Gy), "
                 f"above the normal limit, {normal['eqd2']:g} Gy. The planned course must stay within "
                 f"the normal limit, even when the sum is below the re-irradiation limit.")
    rules = constraint.get("course_conditions")
    if not rules:
        return above, []
    ab = constraint["ab"]
    conditions = []
    results = [biology_calculation(c["total_dose"], c["fractions"], ab)[:2] for c in courses]
    planned_eqd2, total = results[-1][1], sum(eqd2 for _, eqd2 in results)
    # Decisión de Luis (dic 2026): si la suma sin recuperación cabe en el límite normal, el límite
    # de reirradiación no hace falta y sus condiciones no aplican. Es un criterio de RadComp.
    if total <= normal["eqd2"] + 1e-9:
        return above, []
    high = [f"{c['name']} gives {bed:.2f} Gy₂" for c, (bed, _) in zip(courses, results)
            if bed > rules["max_course_bed"] + 1e-9]
    if high:
        conditions.append(
            f"The re-irradiation limit was reported for courses of at most {rules['max_course_bed']:g} Gy₂ "
            f"BED each ({rules['max_course_bed_source']}): {', '.join(high)}.")
    if planned["fractions"] <= rules["sbrt_max_fractions"] and (
            planned_eqd2 > rules["sbrt_max_eqd2"] + 1e-9
            or planned_eqd2 > rules["sbrt_max_share"] * total + 1e-9):
        conditions.append(
            f"For SBRT re-irradiation (1 to {rules['sbrt_max_fractions']} fractions), the planned course "
            f"should give at most {rules['sbrt_max_eqd2']:g} Gy EQD2 and at most "
            f"{100 * rules['sbrt_max_share']:g}% of the total ({rules['sbrt_source']}): "
            f"{planned['name']} gives {planned_eqd2:.2f} Gy, {100 * planned_eqd2 / total:.1f}%.")
    return above, conditions


def planned_dose_caps(constraint, choice, previous):
    """Same rules as course_checks for the dose budget: function (fractions, previous EQD2) ->
    highest physical dose of the planned course (to stay green, to stay below the limit).
    None when they do not apply."""
    if choice != "reirradiation":
        return None
    normal = constraint["normal_limit"]
    rules = constraint.get("course_conditions")
    ab = constraint["ab"]

    def caps(fractions, previous_eqd2):
        limit = max_physical_dose(normal["eqd2"] * (1 + 2 / normal["ab"]), fractions, normal["ab"])
        if not rules:
            return limit, limit
        bed = rules["max_course_bed"]
        if any(biology_calculation(c["total_dose"], c["fractions"], ab)[0] > bed + 1e-9
               for c in previous):
            bed = 0.0
        elif fractions <= rules["sbrt_max_fractions"]:
            share = rules["sbrt_max_share"]
            bed = min(bed, min(rules["sbrt_max_eqd2"], previous_eqd2 * share / (1 - share)) * (1 + 2 / ab))
        # The conditions do not apply while the sum is within the normal limit
        bed = max(bed, (normal["eqd2"] - previous_eqd2) * (1 + 2 / ab))
        return min(limit, max_physical_dose(bed, fractions, ab)), limit

    return caps


for _organ, _constraint in reirradiation_constraints.items():
    _constraint["evidence"] = _EVIDENCE[_organ]
    _constraint["reviewed"] = CONSTRAINTS_REVIEWED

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

# ---------------------------------------------------------------------------
# Valores de recuperación publicados (solo referencia; nunca se rellenan solos)
# ---------------------------------------------------------------------------
# Solo se incluyen órganos con valores cuantitativos publicados. Para el resto no
# hay consenso (Willmann et al. 2023) y RadComp no sugiere ningún porcentaje.
# "points": (meses desde el curso previo hasta el curso planificado, % recuperado).
# El valor aplicable es el del punto más alto cuyo intervalo ya se ha cumplido.
RECOVERY_NO_CONSENSUS = (
    "No published consensus on recovery for this organ. In an international "
    "ESTRO-EORTC survey, centres were split between assuming no recovery and "
    "assuming partial recovery, with no agreed values (Willmann et al., "
    "Radiother Oncol 2023;189:109947). 0% (no recovery) is the conservative option."
)
RECOVERY_CONSTRAINT_CAUTION = (
    "Most published cumulative constraints, including most of those used in RadComp, "
    "were derived by adding the doses of the courses without a recovery discount, so "
    "part of the recovery is already built into the constraint. Entering "
    "recovery on top of it is less conservative."
)

recovery_references = {
    "Spinal Cord": {
        "references": [
            {
                "label": "Rule of thumb (25% at 6 months, 50% at 12 months)",
                "source": "Simple method cited by Doi et al., Strahlenther Onkol "
                          "2021;197:463-473 (from Nieder et al., Strahlenther Onkol "
                          "2018;194:365-374)",
                "evidence": "Clinical rule of thumb",
                "points": [(6, 25), (12, 50)],
            },
            {
                "label": "Ang et al. 2001 (rhesus monkeys, cervical cord, 44 Gy first course)",
                "source": "Ang KK et al., Int J Radiat Oncol Biol Phys "
                          "2001;50:1013-1020",
                "evidence": "Animal data",
                "points": [(12, 76), (24, 85), (36, 100)],
            },
        ],
        "note": "Ang et al. reported 76%, 85% and 101% at 1, 2 and 3 years (shown "
                "here capped at 100%). No recovery is assumed before 6 months. "
                "The REPAIR thoracic re-irradiation trial caps spinal cord "
                "recovery at 20% at 6 months (Murrell et al., BMC Cancer 2026). "
                "The RadComp spinal cord constraint (Nieder et al. 2006) is a sum "
                "of BED without recovery for intervals of at least 6 months.",
    },
}

# ---------------------------------------------------------------------------
# Tabla guía de % de recuperación (petición de Luis, dic 2026; solo en la web)
# ---------------------------------------------------------------------------
# Orienta sobre qué valor introducir. Nunca rellena el campo ni entra en el cálculo.
# "value" es None cuando no se ha encontrado ningún valor publicado.
RECOVERY_REVIEWED = "2026-12-28"

RECOVERY_GUIDE_TITLE = (
    "Guide only, not a recommendation. There is very little consensus on recovery, even "
    "less than on dose limits."
)
RECOVERY_GUIDE_NOTICE = (
    "Most of these values are assumptions used in practice, not measurements, and the "
    "sources disagree. RadComp never fills them in: the user decides, and 0% is the most "
    "conservative option. "
    "The months count from the end of the previous course to the planned course. For "
    "intervals shorter than those shown, assume no recovery. "
    "For organs with a normal limit, RadComp uses that limit instead of the re-irradiation "
    "limit as soon as a percentage is entered, so that recovery is not counted twice."
)
# Anexo E2 de Paradis et al. 2019, consultado en el original (conjunto abierto de PMC, PMC6817723)
MICHIGAN_2019 = "Paradis et al., Adv Radiat Oncol 2019"
MICHIGAN_NOTICE = (
    "The Michigan template (Paradis et al. 2019) is one department's working form. Its authors "
    "say that some values are only institutional consensus and that it is not endorsed for use "
    "elsewhere. It pairs each percentage with its own cumulative limit (D0.1cc, α/β 2.5 Gy), "
    "shown in brackets, which may be lower than the limit that RadComp uses."
)
_MICHIGAN_COMMON = "10% from 3 months, 25% from 6 months, 50% from 12 months"
_MICHIGAN_BOWEL = "25% from 6 months, 50% after 3 years"
# Órgano: (porcentajes, límite acumulado de la propia plantilla)
_MICHIGAN = {
    **{organ: (_MICHIGAN_COMMON, f"{limit} Gy") for organ, limit in {
        "Spinal Cord": 50, "Brainstem": 64, "Optic Nerve / Chiasm": 54, "Heart": 70,
        "Bronchial Tree / Trachea": 70, "Aorta": 100, "Chest Wall / Skin": 100, "Colon": 70,
        "Esophagus": 70, "Rectum": 80, "Bladder": 85, "Sacral Plexus": 70, "Brachial Plexus": 70,
    }.items()},
    "Small Bowel": (_MICHIGAN_BOWEL, "54 Gy"),
    "Stomach": (_MICHIGAN_BOWEL, "54 Gy"),
    "Duodenum": ("10% from 6 months, 25% from 12 months, 50% after 3 years", "54 Gy"),
    "Kidney": ("0% up to 3 years", "as low as achievable"),
    "Lung (Healthy Tissue)": ("25% from 6 months, 50% after 2 years", "set for each case"),
    "Liver": ("50% from 6 months, 100% after 2 years", "based on NTCP"),
}

PRICE_2021 = "Price et al., Adv Radiat Oncol 2021"
NIEDER_2000 = "Nieder et al., Semin Radiat Oncol 2000"
ANDRATSCHKE_2024 = "Andratschke et al., Clin Transl Radiat Oncol 2024"
UK_SABR_2025 = "Moreno-Olmedo et al., Tech Innov Patient Support Radiat Oncol 2025"
REPAIR_2026 = "Murrell et al., BMC Cancer 2026"

_NERVE_VALUE = "25% from 6 months, 50% from 12 months"
_NERVE_EVIDENCE = "No consensus (extrapolated from the spinal cord)"
_PELVIS = {
    "value": "30% from 6 to 18 months, 50% after 18 months",
    "evidence": "No consensus (UK SABR Consortium guidance)",
    "source": UK_SABR_2025,
}
_BOWEL_NOTE = (
    "Pragmatic values for pelvic organs in general, based on spinal cord modelling. "
    "Andratschke et al. 2024 found no indication of recovery in the gastrointestinal "
    "tract."
)
_THORAX = {
    "value": "10% from 6 months, 15% from 12 months, 33% from 3 years, 51% from 5 years",
    "evidence": "No consensus (starting level of a phase I trial)",
    "source": REPAIR_2026,
}
_THORAX_NOTE = (
    "About 10% per year, common practice in many Canadian centres. The REPAIR trial is "
    "still testing it, together with its own cumulative limit ({limit}). "
)
_NONE = {"value": None, "evidence": "No published value found", "source": None}
_NO_RECOVERY = {"value": "0%", "evidence": "Review: no long-term recovery", "source": NIEDER_2000}

recovery_guide = {
    "Spinal Cord": {
        "value": _NERVE_VALUE, "evidence": "No consensus (clinical rule of thumb)",
        "source": "Doi et al., Strahlenther Onkol 2021",
        "note": "Rule proposed by Nieder et al. 2018. The REPAIR trial allows at most 20%. "
                "With the Michigan percentages, Nieto et al. 2024 report one grade 2 myelopathy "
                "in 51 patients.",
    },
    "Brainstem": {
        "value": _NERVE_VALUE, "evidence": _NERVE_EVIDENCE, "source": PRICE_2021,
        "note": "The DAHANCA 2025 guideline accepts 25% after 6 months, and Poh et al. 2021 "
                "assume 50% from 12 months, with a cumulative limit below 79 Gy, lower than "
                "the one in RadComp.",
    },
    "Brain (Healthy Tissue)": {
        **_NONE, "note": "Mayer & Sminia 2008 found no correlation between the interval and "
                         "radionecrosis.",
    },
    "Optic Nerve / Chiasm": {
        "value": _NERVE_VALUE, "evidence": _NERVE_EVIDENCE, "source": PRICE_2021,
        "note": "Poh et al. 2021 also assume 50% from 12 months, but other authors assume no "
                "recovery in the optic structures (Dionisi et al. 2019).",
    },
    "Temporal Lobe": {**_NONE, "note": ""},
    "Heart": {**_NO_RECOVERY, "note": "Tolerance may even decrease with time."},
    "Lung (Healthy Tissue)": {
        **_NONE, "note": "Partial recovery is described (Nieder et al. 2000), without an "
                         "agreed percentage.",
    },
    "Bronchial Tree / Trachea": {
        **_THORAX, "note": _THORAX_NOTE.format(limit="80 Gy") + "The RadComp limit is higher.",
    },
    "Aorta": {**_THORAX, "note": _THORAX_NOTE.format(limit="144 Gy for the great vessels").strip()},
    "Chest Wall / Skin": {
        **_NONE, "note": "Partial recovery of the skin is described (Nieder et al. 2000), "
                         "without an agreed percentage.",
    },
    "Liver": {**_NONE, "note": ""},
    "Kidney": {**_NO_RECOVERY, "note": "Tolerance may even decrease with time."},
    "Stomach": {
        "value": "0%", "evidence": "Review: no indication of recovery",
        "source": ANDRATSCHKE_2024, "note": "Stated for the gastrointestinal tract in general.",
    },
    "Duodenum": {
        "value": "0%", "evidence": "Review: no indication of recovery",
        "source": ANDRATSCHKE_2024, "note": "Stated for the gastrointestinal tract in general.",
    },
    "Small Bowel": {**_PELVIS, "note": _BOWEL_NOTE},
    "Sigmoid": {**_PELVIS, "note": _BOWEL_NOTE},
    "Colon": {**_PELVIS, "note": _BOWEL_NOTE},
    "Esophagus": {
        **_THORAX, "note": _THORAX_NOTE.format(limit="70 Gy") + "The RadComp limit is higher.",
    },
    "Rectum": {**_PELVIS, "note": _BOWEL_NOTE},
    "Bladder": {
        **_NO_RECOVERY,
        "note": "The UK SABR Consortium guidance uses 30% to 50% for pelvic organs in general.",
    },
    "Sacral Plexus": {
        **_PELVIS,
        "note": "Pragmatic values for pelvic organs in general, based on spinal cord modelling.",
    },
    "Parotid Glands": {**_NONE, "note": ""},
    "Brachial Plexus": {
        "value": _NERVE_VALUE, "evidence": _NERVE_EVIDENCE, "source": PRICE_2021,
        "note": "The REPAIR trial starts lower: 10% at 6 months and 15% at 12 months.",
    },
    "Carotid Artery": {**_NONE, "note": ""},
    "Mandible": {**_NONE, "note": ""},
}

for _organ, _guide in recovery_guide.items():
    _guide["reviewed"] = RECOVERY_REVIEWED
    # None si la plantilla de Michigan no incluye el órgano
    _guide["michigan"] = "{} (limit: {})".format(*_MICHIGAN[_organ]) if _organ in _MICHIGAN else None
    if _guide["value"] is None and _guide["michigan"]:
        _guide["evidence"] = "No other published value found"
