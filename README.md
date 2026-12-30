# 🧬 RadComp: Radiobiology Calculator for Medical Physics

![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=Streamlit&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
[![Tests](https://github.com/LuisParedesOcampo/RadComp/actions/workflows/tests.yml/badge.svg)](https://github.com/LuisParedesOcampo/RadComp/actions/workflows/tests.yml)
<!--![Medical Physics](https://img.shields.io/badge/Medical_Physics-Clinical_Tool-01579b?style=for-the-badge)-->
 

**RadComp** is a Radiotherapy clinical decision support tool designed to streamline the conversion of physical doses into biologically equivalent doses ($BED$ and $EQD2$) and to perform risk analysis in complex re-irradiation scenarios, including **SBRT/SRS**.

🌐 **Web app:** https://radcomp.reirradiation.workers.dev/ (free, no sign-up, always on)

🚀 **Streamlit app:** https://radcomp.streamlit.app/ (may take a moment to wake up after a period without use)

[![RadComp web app: a spinal cord re-irradiation case with its traffic-light verdict](docs/radcomp-web.png)](https://radcomp.reirradiation.workers.dev/)

## 🆕 What's New (December 2026)
- **New web app:** RadComp now has its own page, https://radcomp.reirradiation.workers.dev/, with both calculation modes, the PDF report and JSON cases. See [Web App](#-web-app).
- **Multiple re-irradiations:** up to 6 courses (RT1…RT6), one column per course, with a recovery percentage for each previous course.
- **Color-coded columns:** each course or schedule has its own color, shared by its column and its chart bars. Green, amber and red are reserved for the re-irradiation traffic light.
- **Clear recovery notices:** an in-app box explains how recovery is applied (each % refers to its own course, measured at the time of the planned course, not chained), shows the cumulative formula with the actual numbers and warns if a more recent course is given more recovery than an older one.
- **Normal and re-irradiation limits:** the months and the recovery of each previous course decide which limit applies, so that recovery is not counted twice.
- **Dose budget for the planned course:** maximum physical dose (total and per fraction) to stay green (< 0.9) or below the constraint (< 1.0), for several fractionations.
- **Constraint lines on the chart:** the constraint and 0.9 × constraint are drawn on the cumulative EQD2 bar.
- **Standard Comparison with up to 6 schedules**, and Re-irradiation as the default mode.
- **Calculation core separated from the UI** (`radcalc.py`, `clinical_data.py`) with an automated test suite that runs on GitHub for every pull request.

## ✨ Key Features
- **Dual-Engine Modeling:** Seamless switching between Standard LQ and **Linear-Quadratic-Linear (LQL)** models based on dose per fraction.
- **Smart Clinical Alerts:** Dynamic detection of biological validity thresholds ($d_T = 2\cdot\alpha/\beta$) specific to the selected tissue (e.g., Spinal Cord vs. Tumor), preventing model misuse.
- **Clinical Database:** Pre-configured $\alpha/\beta$ ratios and dose-volume constraints based on QUANTEC, HyTEC, and international peer-reviewed literature.
- **Two calculation modes:** **Re-irradiation** (default) and **Standard Comparison**, where up to 6 fractionation schedules (A = reference, B–F = alternatives) can be compared side by side with **➕ Add schedule**.
- **Advanced Re-irradiation Module:**
  - **Multiple re-irradiations:** add as many courses as needed (RT1, RT2, RT3… up to 6), each shown in its own column; the cumulative BED/EQD2 sums all of them.
  - User-defined, organ-specific biological recovery for each previous course (% of its BED recovered before the planned course).
  - Re-irradiation classification following the ESTRO-EORTC consensus (Type 1, Type 2, repeat organ irradiation, repeat irradiation), with an in-app explanation of each category.
  - Re-irradiation-specific cumulative EQD2 constraints for 21 organs at risk, each with its metric, $\alpha/\beta$ and literature source.
  - Automatic recalculation of the cumulative EQD2 with the $\alpha/\beta$ used to derive each constraint.
  - Cumulative dose assessment with dynamic stacked charts, constraint lines and a traffic-light verdict.
  - **Dose budget** for the planned course: remaining EQD2 and the maximum physical dose that keeps the cumulative dose within the constraint.
  - Downloadable **PDF report** structured according to the ESTRO-EORTC / ReCOG reporting framework.

## 🧮 Radiobiological Models

RadComp utilizes a hybrid approach to prevent the known overestimation of cell kill by the LQ model at high doses per fraction (SBRT/SRS).

### 1. Standard Linear-Quadratic (LQ) Model
Used for conventional fractionation where dose per fraction $d$ is within the "shoulder" of the survival curve.

$$BED = D \times \left(1 + \frac{d}{\alpha/\beta}\right)$$

### 2. High-Dose Correction (LQL Model)
For hypofractionated treatments (SBRT/SRS), RadComp implements the **Linear-Quadratic-Linear (LQL)** model proposed by *Astrahan (2008)*  https://doi.org/10.1118/1.2969065. The model transitions from a quadratic curve to a straight line at a specific threshold dose $d_T$:

**Validity Threshold:**
$$d_T = 2 \cdot (\alpha/\beta)$$

**Calculation ($d > d_T$):** below $d_T$ the LQ curve is used; above $d_T$ the BED grows linearly with the slope of the LQ curve at $d_T$ (tangent continuity):

$$BED_{LQL} = N \left[ d_T \left(1 + \frac{d_T}{\alpha/\beta}\right) + (d - d_T)\left(1 + \frac{2\, d_T}{\alpha/\beta}\right) \right]$$

*This correction is suggested automatically by the interface when the dose per fraction exceeds the specific biological threshold of the selected organ.*

### 3. Equivalent Dose in 2 Gy (EQD2)
To normalize treatment schemes to a standard 2 Gy fractionation:
   
$$EQD2 = \frac{BED}{1 + \frac{2}{\alpha/\beta}}$$

## 🔁 Re-irradiation Workflow

0. **Courses.** RadComp starts with two courses (RT1 and RT2). Use **➕ Add re-irradiation course** to add another column for each additional re-irradiation (up to 6); **➖ Remove last** removes it. The last course is always the planned one.
1. **Doses to the organ at risk.** For each course (RT1, RT2, … RTn) enter the dose received by the organ at risk for the metric of the constraint (e.g. Dmax, D0.03cc, or Dmean for the liver or the kidneys), not the prescription dose. Doses and fractions are empty when the app opens, and in Re-irradiation mode the doses are cleared when the organ changes, so that no verdict is shown for doses that nobody has entered.
2. **Recovery.** For each previous course (RT1 … RTn-1) enter the percentage of its effect that you consider recovered by the organ before the planned course RTn (0% = no recovery, the most conservative option). This is a clinical judgement of the user; RadComp does not apply a built-in recovery model. Each percentage refers to its own course and is measured **at the time of the planned course** (e.g. with three courses: recovery of RT1 at the time of RT3, and recovery of RT2 at the time of RT3); recoveries are not chained between intervals. Each field notes whether its course is older (more time to recover) or more recent (less time), and RadComp warns if a more recent course is given more recovery than an older one. For organs with published quantitative recovery data (currently the spinal cord: the 25%/50% rule of thumb at 6/12 months and Ang et al. 2001 in rhesus monkeys), RadComp shows the published values for the interval entered, as reference only; they are never filled in automatically. For the other organs there is no consensus (Willmann et al., Radiother Oncol 2023); the web app shows a [guide table](#recovery-guide-web-app) with the values found in the literature. If any percentage is entered, the cumulative dose is compared with the [normal limit](#normal-and-re-irradiation-limits-eqd2) of the organ.
   Below the recovery, enter the **months** from that course to the planned one. They have no default value, choose the limit and appear in the PDF report.
3. **Classification (ESTRO-EORTC).** Choose the re-irradiation category. It decides whether the cumulative dose is compared with a constraint:

| Category | Meaning | Cumulative assessment |
| :--- | :--- | :--- |
| Re-irradiation Type 1 | Overlap with a previously irradiated volume | Yes |
| Re-irradiation Type 2 | No overlap, but concern about cumulative toxicity | Yes |
| Repeat organ irradiation | Same organ, no overlap, no toxicity concern | Reference only |
| Repeat irradiation | Different region, no overlap, no toxicity concern | Reference only |

4. **Cumulative dose (peak-to-peak summation).** RadComp assumes that the maximum doses of all courses coincide:

$$EQD2_{cum} = \frac{\sum_{i=1}^{n-1} BED_{RT_i}\,(1 - R_i) + BED_{RT_n}}{1 + \frac{2}{\alpha/\beta}}$$

where $R_i$ is the recovery fraction entered by the user for course $i$ (with two courses this is $BED_{RT1}(1-R) + BED_{RT2}$). If the constraint was derived with a different $\alpha/\beta$, the cumulative EQD2 is recalculated with that value for the comparison. The comparison with the constraint and the dose budget **always use LQ**, the more conservative model; LQL, if enabled, only changes the BED and EQD2 shown.

5. **Verdict.** Ratio to the constraint: < 0.9 within constraint, 0.9–1.0 borderline, ≥ 1.0 above constraint. When the re-irradiation limit is in use, two more checks can make it stricter, and both apps and the PDF say why:
   - **Planned course on its own:** if it is above the normal limit of the organ, the verdict is red, even when the sum is below the re-irradiation limit. Without this, a very small previous dose would allow a higher planned dose than no previous dose at all.
   - **Conditions of the spinal cord limit:** the verdict is not green if any course is above 98 Gy₂ BED (Nieder et al. 2006, [doi](https://doi.org/10.1016/j.ijrobp.2006.07.1383)) or if a planned course of 1 to 5 fractions gives more than 25 Gy EQD2 or more than 50% of the total (SBRT re-irradiation, Sahgal et al. 2021, [PubMed](https://pubmed.ncbi.nlm.nih.gov/31606528/)). RadComp cannot know the technique, so it applies the second one to every planned course of 1 to 5 fractions. Neither applies while the sum, without recovery, is at most 50 Gy EQD2, the normal limit, because the re-irradiation limit is not needed. This exception is a RadComp criterion, not a published rule.
   Next to the verdict, for every organ, both apps remind the user that evidence is very limited when less than 6 months have passed since the last treatment, and that clinical review is required even within the limit.
6. **Dose budget for the planned course.** When a constraint is evaluated, RadComp shows the EQD2 already used by the previous courses (after recovery), the remaining budget, and a table with the maximum physical dose (total and per fraction) for the planned course to stay green (< 0.9) and below the constraint (< 1.0), for 1, 3, 5, 10, 15 and 25 fractions and the fractionation entered. It is computed with the constraint's $\alpha/\beta$ by inverting the LQ model, and follows the same two checks of the verdict; values are rounded down. The chart shows the constraint and 0.9 × constraint as lines on the EQD2 bar.

### Normal and re-irradiation limits (EQD2)

These constraints are used **only in Re-irradiation mode**. Where there is no consensus, the most cited value is used and the alternatives are shown in the app.

| Organ at risk | Normal limit (EQD2, $\alpha/\beta$) | Source of the normal limit | Re-irradiation limit (EQD2, $\alpha/\beta$) | From | Metric | Source of the re-irradiation limit |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Spinal Cord | 50 Gy (2) | Kirkpatrick et al. 2010 | 67.75 Gy (2) | 6 months | Dmax | Nieder et al. 2006 (BED ≤ 135.5 Gy₂); SBRT: Sahgal et al. 2012 |
| Brainstem | 54 Gy (2) | Lambrecht et al. 2018 | 100 Gy (3) | 6 months (†) | D0.03cc | Dabaghmanesh et al. 2024 |
| Brain (Healthy Tissue) | 60 Gy (3) | Lawrence et al. 2010 | 100 Gy (2) | 6 months (†) | Dmax | Mayer & Sminia 2008 |
| Optic Nerve / Chiasm | 55 Gy (2) | Lambrecht et al. 2018 | 75 Gy (3) | 6 months (†) | D0.03cc | Dabaghmanesh et al. 2024 |
| Temporal Lobe | 65 Gy (3) | Lee et al. 2019 | 105 Gy (3) | 6 months (†) | D0.03cc | Dabaghmanesh et al. 2024 |
| Brachial Plexus | 66 Gy (3) | Lee et al. 2019 | 85 Gy (3) | 6 months (†) | Dmax | Simone et al. 2025 (ARS guideline) |
| Carotid Artery | 76 Gy (3) | Timmerman 2022 (great vessels, 30 fractions, extrapolated) | 120 Gy (3) | 6 months (†) | D1cc | Embring et al. 2021 |
| Mandible | 70 Gy (3) | Lee et al. 2019 | 120 Gy (3) | 6 months (†) | D0.03cc | Dabaghmanesh et al. 2024 |
| Esophagus | 60 Gy (3) | Timmerman 2022 (30 fractions) | 100 Gy (3) | 6 months (†) | D0.03cc | Dabaghmanesh et al. 2024 |
| Bronchial Tree / Trachea | 69 Gy (3) | Timmerman 2022 (30 fractions) | 110 Gy (3) | 6 months (†) | Dmax | Simone et al. 2025 (ARS guideline) |
| Aorta | 76 Gy (3) | Timmerman 2022 (great vessels, 30 fractions) | 120 Gy (3) | 6 months (†) | D1cc | Dabaghmanesh et al. 2024 |
| Chest Wall / Skin | 76 Gy (3) | Timmerman 2022 (skin, 30 fractions) | 105 Gy (3) | 6 months (†) | D0.03cc | Dabaghmanesh et al. 2024 |
| Rectum | 80 Gy (3) | Slevin et al. 2021 | 100 Gy (3) | 12 months | D0.5cc | Slevin et al. 2021 |
| Sigmoid | 80 Gy (3) | Slevin et al. 2021 | 100 Gy (3) | 12 months | D0.5cc | Slevin et al. 2021 |
| Colon | 80 Gy (3) | Slevin et al. 2021 | 100 Gy (3) | 12 months | D0.5cc | Slevin et al. 2021 |
| Small Bowel | 70 Gy (3) | Slevin et al. 2021 | 90 Gy (3) | 12 months | D0.5cc | Slevin et al. 2021 |
| Stomach | 60 Gy (3) | Strauss et al. 2019 | 80 Gy (3) | 6 months (†) | D0.1cc | Day et al. 2025 (single center, no consensus) |
| Duodenum | 60 Gy (3) | Strauss et al. 2019 | 80 Gy (3) | 6 months (†) | D0.1cc | Day et al. 2025 (single center, no consensus) |
| Liver (minus GTV) | 30 Gy (3) | Strauss et al. 2019 | 30 Gy (3) |  | **Dmean (mean dose)** | Day et al. 2025 (single center, no consensus) |
| Lungs (minus GTV) | 20 Gy (3) | Marks et al. 2010 (QUANTEC) | 22 Gy (3) | 6 months (†) | **Dmean (mean dose)** | Day et al. 2025 (single center, no consensus) |
| Heart | 20 Gy (3) | Simone et al. 2025 (ARS) | 20 Gy (3) |  | **Dmean (mean dose)** | Simone et al. 2025 (ARS), first-course value; none is established for re-irradiation |
| Kidneys (both together) | 18 Gy (3) | Dawson et al. 2010 (QUANTEC) | 18 Gy (3) |  | **Dmean (mean dose)** | Chuong et al. 2021 (single center, 11 patients, no consensus) |
| Bladder | 80 Gy (3) | Slevin et al. 2021 | 110 Gy (3) | 12 months | D0.5cc | Slevin et al. 2021 |
| Sacral Plexus | 67 Gy (2) | Slevin et al. 2021 | 74.4 Gy (2) | 6 months | D0.1cc | Smith et al. 2020, as tabulated by Slevin et al. 2025 |

(†) The source does not state a minimum interval. RadComp asks for 6 months as a precaution.

**Which limit is used.** Both limits apply to the sum of all courses, with the metric of the re-irradiation limit. Re-irradiation limits already allow for some recovery, so combining them with a recovery percentage would count it twice. RadComp chooses the limit from the months and the recovery entered for each previous course:

- **Re-irradiation limit:** the minimum interval of the organ has passed and recovery is 0% in every previous course.
- **Normal limit** (that of a single course): the interval is shorter, or any recovery percentage is entered.

The interval is counted from the most recent course that gave dose to the organ; a course with 0 Gy to the organ does not count. The months have no default value, and until they are entered the cumulative dose is not compared. They are asked again when the number of courses changes. A more recent course cannot have more months than an older one: the field is marked, the dose is not compared and the PDF is not available until it is corrected. More recovery in a more recent course is allowed, with a warning. Both apps and the PDF report state which limit is in use and why.

No normal tolerance is established for the carotid artery: its normal limit is extrapolated from the great vessels of the Timmerman table, which does not name it. The esophagus, bronchial tree, aorta and skin values are maximum point doses of the Timmerman tables for 30 fractions, taken as the reference for conventional treatments at 2 Gy per fraction and used as EQD2 without conversion; the author describes the tables as largely modelled. In the liver, the heart and the kidneys both limits are the same. For rectum, sigmoid, colon, small bowel and bladder, the normal limit is the value that Slevin et al. proposed without recovery, which has no consensus. The mandible value was published as D2% and is compared with D0.03cc, which is slightly stricter.

The app and the PDF report also show, for each constraint, its level of evidence (consensus, guideline or no consensus) and the date the literature was last reviewed. The literature is reviewed monthly; `clinical_data.py` holds two dates, `CONSTRAINTS_REVIEWED` for the re-irradiation limits and `NORMAL_LIMITS_REVIEWED` for the normal limits and those of Standard Comparison. Each one is updated when its limits are reviewed, even when no value changes, and the date shown is that of the limit in use.

### Recovery guide (web app)

**Guide only, not a recommendation: there is very little consensus on recovery, even less than on dose constraints, and the sources disagree.** The web app shows this table to help the user choose a percentage. It is **never filled in automatically and does not enter the calculation**; 0% remains the default and the most conservative option. The values live in `recovery_guide` in `clinical_data.py`, and `RECOVERY_REVIEWED` holds the date of the last literature review.

| Organ at risk | Guide value (interval to the planned course) | Evidence | Source | Michigan template (Paradis et al. 2019) |
| :--- | :--- | :--- | :--- | :--- |
| Spinal Cord | 25% from 6 months, 50% from 12 months | No consensus (clinical rule of thumb) | Doi et al., Strahlenther Onkol 2021 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 50 Gy) |
| Brainstem | 25% from 6 months, 50% from 12 months | No consensus (extrapolated from the spinal cord) | Price et al., Adv Radiat Oncol 2021 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 64 Gy) |
| Brain (Healthy Tissue) | No published value | No published value found |  | Not included |
| Optic Nerve / Chiasm | 25% from 6 months, 50% from 12 months | No consensus (extrapolated from the spinal cord) | Price et al., Adv Radiat Oncol 2021 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 54 Gy) |
| Temporal Lobe | No published value | No published value found |  | Not included |
| Heart | 0% | Review: no long-term recovery | Nieder et al., Semin Radiat Oncol 2000 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 70 Gy) |
| Lung (Healthy Tissue) | No other published value | No other published value found |  | 25% from 6 months, 50% after 2 years (limit: set for each case) |
| Bronchial Tree / Trachea | 10% from 6 months, 15% from 12 months, 33% from 3 years, 51% from 5 years | No consensus (starting level of a phase I trial) | Murrell et al., BMC Cancer 2026 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 70 Gy) |
| Aorta | 10% from 6 months, 15% from 12 months, 33% from 3 years, 51% from 5 years | No consensus (starting level of a phase I trial) | Murrell et al., BMC Cancer 2026 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 100 Gy) |
| Chest Wall / Skin | No other published value | No other published value found |  | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 100 Gy) |
| Liver | No other published value | No other published value found |  | 50% from 6 months, 100% after 2 years (limit: based on NTCP) |
| Kidney | 0% | Review: no long-term recovery | Nieder et al., Semin Radiat Oncol 2000 | 0% up to 3 years (limit: as low as achievable) |
| Stomach | 0% | Review: no indication of recovery | Andratschke et al., Clin Transl Radiat Oncol 2024 | 25% from 6 months, 50% after 3 years (limit: 54 Gy) |
| Duodenum | 0% | Review: no indication of recovery | Andratschke et al., Clin Transl Radiat Oncol 2024 | 10% from 6 months, 25% from 12 months, 50% after 3 years (limit: 54 Gy) |
| Small Bowel | 30% from 6 to 18 months, 50% after 18 months | No consensus (UK SABR Consortium guidance) | Moreno-Olmedo et al., Tech Innov Patient Support Radiat Oncol 2025 | 25% from 6 months, 50% after 3 years (limit: 54 Gy) |
| Sigmoid | 30% from 6 to 18 months, 50% after 18 months | No consensus (UK SABR Consortium guidance) | Moreno-Olmedo et al., Tech Innov Patient Support Radiat Oncol 2025 | Not included |
| Colon | 30% from 6 to 18 months, 50% after 18 months | No consensus (UK SABR Consortium guidance) | Moreno-Olmedo et al., Tech Innov Patient Support Radiat Oncol 2025 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 70 Gy) |
| Esophagus | 10% from 6 months, 15% from 12 months, 33% from 3 years, 51% from 5 years | No consensus (starting level of a phase I trial) | Murrell et al., BMC Cancer 2026 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 70 Gy) |
| Rectum | 30% from 6 to 18 months, 50% after 18 months | No consensus (UK SABR Consortium guidance) | Moreno-Olmedo et al., Tech Innov Patient Support Radiat Oncol 2025 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 80 Gy) |
| Bladder | 0% | Review: no long-term recovery | Nieder et al., Semin Radiat Oncol 2000 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 85 Gy) |
| Sacral Plexus | 30% from 6 to 18 months, 50% after 18 months | No consensus (UK SABR Consortium guidance) | Moreno-Olmedo et al., Tech Innov Patient Support Radiat Oncol 2025 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 70 Gy) |
| Parotid Glands | No published value | No published value found |  | Not included |
| Brachial Plexus | 25% from 6 months, 50% from 12 months | No consensus (extrapolated from the spinal cord) | Price et al., Adv Radiat Oncol 2021 | 10% from 3 months, 25% from 6 months, 50% from 12 months (limit: 70 Gy) |
| Carotid Artery | No published value | No published value found |  | Not included |
| Mandible | No published value | No published value found |  | Not included |

The Michigan template (Paradis et al. 2019) is one department's working form. Its authors say that some values are only institutional consensus and that it is not endorsed for use elsewhere. It pairs each percentage with its own cumulative limit (D0.1cc, α/β 2.5 Gy), shown in brackets, which may be lower than the limit that RadComp uses. The values are in [Appendix E2](https://pmc.ncbi.nlm.nih.gov/articles/PMC6817723/) of the paper.

The pelvic limits from Slevin et al. 2021 are maximum values proposed for intervals of at least 12 months; only the bladder value reached consensus. The ARS guideline does not state the $\alpha/\beta$, so RadComp uses 3 Gy.

The liver, heart, lung and kidney limits are of **mean dose**: enter the mean dose of each course. Mean doses are added for the same organ volume, instead of the peak-to-peak sum. For the kidneys, enter the mean dose of both kidneys together; the limit does not apply to a single or transplanted kidney or to reduced renal function. The app and the PDF report point this out.

Parotid glands have mean-dose limits with no accepted cumulative constraint, so no traffic light is shown for them in Re-irradiation mode.

### 📄 PDF Report (ReCOG)

At the end of Re-irradiation mode, the **Re-irradiation Report (ReCOG)** section collects documentation-only fields (anonymized case identifier, dose metric, technique of each course and clinical notes) and generates a PDF with:

1. Case identification
2. ESTRO-EORTC classification and intervals between courses
3. Treatment courses (dose, fractions, dose per fraction, LQ/LQL model, BED, EQD2)
4. Radiobiological assumptions ($\alpha/\beta$ and source, summation method, how recovery is applied, cumulative BED formula with the actual numbers, recovery of each previous course and the months from that course to the planned one)
5. Cumulative dose, constraint and verdict, plus the dose budget table for the planned course
6. Clinical notes
7. Limitations
8. References

All values in the PDF come from the same variables shown in the app. The months entered for each previous course are required to generate the PDF. They do not change the cumulative dose, only the limit it is compared with, and RadComp warns when recovery is assumed with an interval shorter than 6 months.

### 💾 Save and load a case (JSON)

**Save case** and **Load case** in the web app, or **Save / load case (JSON)** in the sidebar of the Streamlit app, let you keep a case. Saving downloads the current case (mode, organ, $\alpha/\beta$, courses, LQL, recovery, months, ESTRO-EORTC classification and report fields) as a JSON file, which can be loaded later in either app. The file holds the inputs only; results are recalculated when the case is loaded. Nothing is stored on the server. Use an anonymized case identifier.

### 3D voxel-based analysis

RadComp works with point or mean doses. For a voxel-by-voxel 3D analysis with DVH, use the sister tool **[RadReirradiation](https://github.com/LuisParedesOcampo/SlicerRadReirradiation)**, a free and open-source extension of 3D Slicer. Install it from the 3D Slicer Extensions Manager; it needs the SlicerRT extension.

### Treatment interruptions

For dose compensation after an unscheduled treatment interruption, see the sister tool **[RadResume](https://radresume.pages.dev/)**, based on the RCR guidelines (4th edition, 2019).

## 🌐 Web App

**https://radcomp.reirradiation.workers.dev/**

The web app runs entirely in the browser, on a computer or a phone. There is nothing to install, no account to create, and it does not go to sleep.

- **Both modes:** Re-irradiation (2 to 6 courses) and Standard Comparison (2 to 6 schedules), with LQ and LQL.
- **Same results as the Streamlit app:** automated tests compare the values shown by both in more than 160 re-irradiation and 56 comparison cases, covering every organ. The data and constraints come from the same `clinical_data.py`.
- **Constraint references in view:** the source of the constraint is shown next to the verdict, with a link to the paper, and a table lists the constraints and references of all organs.
- **PDF report (ReCOG)** and **JSON cases** that can be exchanged with the Streamlit app.
- **Out-of-date page notice:** a tab left open keeps the limits of its version, so the page warns when a new one is published and offers to reload it with the data already entered. The data are kept in that tab only for the reload.
- **EQD2 difference from schedule A** for every schedule in Standard Comparison.
- **Several structures in Standard Comparison:** **Add structure** includes the tumor and up to 9 organs at risk (10 structures in all) in the same analysis. Each one has its own α/β and its own dose in each schedule, entered by the user from the plan; the fractions are those of the schedule. A table shows the EQD2, the difference from schedule A and, for organs with a dose limit in the database, a traffic light with the percentage of the limit and the margin in Gy (green below 90%, amber from 90%, red from 100%), always with LQ and the reference α/β of the organ. The limits are those of a single course.

**Privacy:** the cases you enter are not sent or stored anywhere; they stay in your browser unless you save a file. Google Analytics counts visits and does not receive case data.

**For developers:** the code is in `web/` (TypeScript, Preact, Vite) and Cloudflare publishes it on every push to `main`. See [web/README.md](web/README.md).

## 🧪 Clinical Validation
Reliability is our priority. RadComp's calculation engine has been validated using test vectors compared against reference clinical cases:

| Test Case | Reference Model | Expected Cumulative EQD2 | Status |
| :--- | :--- | :--- | :--- |
| Spinal Cord Re-irrad | Nieder et al. (2006) | ~56 Gy | ✅ Validated |
| Lung Re-irrad | Central Toxicity Protocols | ~69 Gy | ✅ Validated |
| Spinal Cord, 30 Gy/10 fx + 14 Gy/1 fx, no recovery | LQ vs LQL (Astrahan 2008) | 93.5 Gy (LQ) / 68.5 Gy (LQL) | ✅ Validated |

*Note: These validations were run with an earlier version that used a 50% recovery factor at 12 months and an overlap penalty applied to RT1 (Previous Course). The overlap penalty has since been replaced by the ESTRO-EORTC classification, and recovery is now entered by the user.*

## ✅ Automated Tests
The calculations live in `radcalc.py` (no user interface code) and the clinical data in `clinical_data.py`, so they can be tested on their own. The test suite in `tests/` checks, among others:

- LQ BED/EQD2 against hand-calculated values, and LQL continuity and tangent slope at $d_T$.
- The validated abstract case (spinal cord 30 Gy/10 fx + 14 Gy/1 fx): 93.5 Gy (LQ) and 68.5 Gy (LQL).
- Per-course recovery (not chained), cumulative sums with 2–4 courses and the traffic-light thresholds.
- The dose budget: the inverse calculation reproduces the BED budget, and the maximum doses shown keep the cumulative dose in the stated zone.
- The re-irradiation constraints validated for the app, the PDF report and the app itself (smoke tests with `streamlit.testing`).

Run them locally with:

```bash
pip install -r requirements.txt pytest
python -m pytest
```

The web app has its own tests (`cd web && npm install && npm test`). Both run automatically on GitHub for every pull request.

## 📁 Project Structure

| File | Content |
| :--- | :--- |
| `main.py` | Streamlit user interface |
| `radcalc.py` | Radiobiological calculations (LQ/LQL, BED/EQD2, recovery, cumulative dose, verdict, dose budget), no UI code |
| `clinical_data.py` | $\alpha/\beta$ ratios, first-course and re-irradiation constraints with their sources |
| `pdf_report.py` | ReCOG-style PDF report (fpdf2) |
| `case_io.py` | Save / load of a case as JSON, with validation |
| `tests/` | Automated tests (pytest) |
| `web/` | Web app (TypeScript) |
| `wrangler.jsonc` | Cloudflare settings that publish `web/` |
| `.github/workflows/tests.yml` | Runs the tests on GitHub for every pull request and push to `main` |

## ⚖️ License
This project is licensed under the **MIT License**. Feel free to use, modify, and collaborate. See the [LICENSE](LICENSE) file for details.

## 🛠️ Tech Stack
- **Python 3.10+**
- **Streamlit** (UI Framework)
- **Plotly** (Interactive Visualizations)
- **fpdf2** (PDF report)
- **TypeScript**, **Preact**, **Vite** and **jsPDF** (web app), published on **Cloudflare Workers**
- **pytest**, **Vitest** and **GitHub Actions** (automated tests)

## 🚀 Installation & Local Run
To run the Streamlit app locally, clone the repository and install the dependencies:

```bash
git clone https://github.com/LuisParedesOcampo/RadComp.git
cd RadComp
pip install -r requirements.txt
streamlit run main.py
```

To run the web app locally, with Node.js installed:

```bash
cd web
npm install
npm run dev
```

## 📚 Key References
- Andratschke N, et al. ESTRO-EORTC consensus on re-irradiation: definition, reporting, and clinical decision making. *Lancet Oncol* 2022;23:e469–e478.
- Astrahan M. Some implications of linear-quadratic-linear radiation dose-response with regard to hypofractionation. *Med Phys* 2008;35:4161–4172.
- Nieder C, et al. Update of human spinal cord reirradiation tolerance based on additional data from 38 patients. *Int J Radiat Oncol Biol Phys* 2006.
- Sahgal A, et al. Reirradiation human spinal cord tolerance for stereotactic body radiotherapy. *Int J Radiat Oncol Biol Phys* 2012.
- Mayer R, Sminia P. Reirradiation tolerance of the human brain. *Int J Radiat Oncol Biol Phys* 2008;70(5).
- Chen AM, et al. Tolerance of the brachial plexus to high-dose reirradiation. *Int J Radiat Oncol Biol Phys* 2017;98(1):83–90.
- Dabaghmanesh S, et al. EQD2 constraints for organs at risk in re-irradiation planning for thoracic and head and neck cancers. *Int J Radiat Oncol Biol Phys* 2024 (ASTRO abstract).
- Abusaris H, Hoogeman M, Nuyttens JJ. Re-irradiation: outcome, cumulative dose and toxicity in patients retreated with stereotactic radiotherapy in the abdominal or pelvic region. *Technol Cancer Res Treat* 2012;11(6):591–597.
- Simone CB, et al. American Radium Society Appropriate Use Criteria systematic review and guidelines on reirradiation for non-small cell lung cancer. *Int J Radiat Oncol Biol Phys* 2025;123(1):204–220. doi:10.1016/j.ijrobp.2025.03.056
- Slevin F, et al. An international Delphi consensus for pelvic stereotactic ablative radiotherapy re-irradiation. *Radiother Oncol* 2021. doi:10.1016/j.radonc.2021.09.010
- Smith T, et al. Stereotactic body radiation therapy reirradiation for locally recurrent rectal cancer: outcomes and toxicity. *Adv Radiat Oncol* 2020;5(6):1311–1319.
- Day M, et al. A standardised workflow to manage the complexity of reirradiation and radiotherapy retreatments in clinical practice. *Tech Innov Patient Support Radiat Oncol* 2025;35:100336. doi:10.1016/j.tipsro.2025.100336
- Price RA Jr, et al. Practical clinical implementation of the special physics consultation process in the re-irradiation environment. *Adv Radiat Oncol* 2021;6(1):100594. doi:10.1016/j.adro.2020.09.027
- Nieder C, et al. Tissue tolerance to reirradiation. *Semin Radiat Oncol* 2000;10(3):200–209. doi:10.1053/srao.2000.6593
- Andratschke N, et al. Reirradiation − still navigating uncharted waters? *Clin Transl Radiat Oncol* 2024;49:100871.
- Moreno-Olmedo E, et al. Pelvic SABR reirradiation: UK SABR consortium guidance for use in routine clinical care. *Tech Innov Patient Support Radiat Oncol* 2025;35:100326. doi:10.1016/j.tipsro.2025.100326
- Murrell DH, et al. Re-evaluating previous dose and allowing increasing recovery (REPAIR). *BMC Cancer* 2026;26:724. doi:10.1186/s12885-026-15942-2
- Poh SS, et al. Retreatment in locally recurrent nasopharyngeal carcinoma: current status and perspectives. *Cancer Commun* 2021. doi:10.1002/cac2.12159
- Slevin F, et al. Dose accumulation for pelvic stereotactic ablative radiotherapy reirradiation. *Clin Oncol* 2025;43:103861.

## ⚠️ Disclaimer

For Research and Educational Use Only. This tool is not a medical device and has not been cleared for clinical use by any regulatory authority. All calculations must be independently verified by a certified Medical Physicist or Radiation Oncologist. The author assumes no liability for clinical errors or misuse of this software.

## ✉️ Contact & Collaboration
- **LinkedIn:** [Luis Fernando Paredes](https://www.linkedin.com/in/lfparedes1/)
- **Email:** luisfernandoparedes2@gmail.com
