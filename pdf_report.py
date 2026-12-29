"""
Re-irradiation PDF report for RadComp.

Structure follows the ESTRO-EORTC re-irradiation consensus (Andratschke et al.,
Lancet Oncol 2022) used by the Re-Irradiation Collaborative Group (ReCOG):
classification, interval, per-course doses, radiobiological assumptions,
cumulative dose and the constraint used, plus limitations.

All values come from the same variables shown in the app, so the report
cannot disagree with the screen.
"""
from datetime import datetime

from fpdf import FPDF

SLICER_EXTENSION_URL = "https://github.com/LuisParedesOcampo/SlicerRadReirradiation"

# Las fuentes estándar de PDF solo admiten latin-1: se sustituyen los símbolos
_REPLACEMENTS = {
    "α/β": "alpha/beta",
    "α": "alpha",
    "β": "beta",
    "≤": "<=",
    "≥": ">=",
    "₂": "2",
    "–": "-",
    "—": "-",
    "’": "'",
    "“": '"',
    "”": '"',
    "⚠️": "",
    "**": "",
}


def _txt(value) -> str:
    text = str(value)
    for old, new in _REPLACEMENTS.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


class _ReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(110, 110, 110)
        self.cell(0, 6, "RadComp - Re-irradiation report", align="L")
        self.cell(0, 6, datetime.now().strftime("%Y-%m-%d %H:%M"), align="R",
                  new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(200, 200, 200)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(3)
        self.set_text_color(0, 0, 0)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110, 110, 110)
        self.cell(0, 6, f"Educational and research use only - page {self.page_no()}/{{nb}}",
                  align="C")


def _section(pdf: FPDF, title: str):
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_fill_color(230, 238, 247)
    pdf.cell(0, 7, _txt(title), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)


def _rows(pdf: FPDF, rows):
    """Tabla de dos columnas: etiqueta / valor."""
    pdf.set_font("Helvetica", "", 9)
    with pdf.table(col_widths=(35, 65), first_row_as_headings=False,
                   line_height=5.5) as table:
        for label, value in rows:
            row = table.row()
            pdf.set_font("Helvetica", "B", 9)
            row.cell(_txt(label))
            pdf.set_font("Helvetica", "", 9)
            row.cell(_txt(value))


def _paragraph(pdf: FPDF, text: str, size: int = 9, style: str = ""):
    pdf.set_font("Helvetica", style, size)
    pdf.multi_cell(0, 5, _txt(text), new_x="LMARGIN", new_y="NEXT")


def build_reirradiation_pdf(data: dict) -> bytes:
    """Genera el informe de reirradiación y devuelve los bytes del PDF."""
    pdf = _ReportPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 9, "Re-irradiation Dose Report", new_x="LMARGIN", new_y="NEXT")
    _paragraph(pdf, "Structured according to the ESTRO-EORTC re-irradiation consensus "
                    "(ReCOG reporting framework).", size=9, style="I")

    # 1. Case
    _section(pdf, "1. Case identification")
    _rows(pdf, [
        ("Case identifier", data["case_id"] or "Not provided"),
        ("Organ at risk / tissue", data["organ"]),
        ("Dose metric used", data["dose_metric"]),
    ])

    # 2. Classification
    _section(pdf, "2. Re-irradiation classification (ESTRO-EORTC)")
    _rows(pdf, [
        ("Category", data["reirradiation_type"]),
        ("Definition", data["reirradiation_definition"]),
        ("Cumulative assessment", "Required" if data["requires_cumulative"]
         else "Not required (shown for reference only)"),
    ] + [
        (f"Interval {iv['label']}", f"{iv['months']} months")
        for iv in data["intervals"]
    ])

    # 3. Courses
    mean_dose_notice = data.get("mean_dose_notice")
    dose_name = "mean dose" if mean_dose_notice else "dose"
    _section(pdf, f"3. Treatment courses ({dose_name} to the organ at risk)")
    if mean_dose_notice:
        _paragraph(pdf, mean_dose_notice, style="B")
    pdf.set_font("Helvetica", "", 9)
    with pdf.table(col_widths=(14, 18, 13, 10, 12, 20, 13, 13),
                   text_align="CENTER", line_height=5.5) as table:
        header = table.row()
        for h in ("Course", "Technique", "Total dose (Gy)", "Fx", "Dose/fx (Gy)",
                  "Model", "BED (Gy)", "EQD2 (Gy)"):
            header.cell(h)
        for c in data["courses"]:
            row = table.row()
            row.cell(_txt(c["name"]))
            row.cell(_txt(c["technique"] or "-"))
            row.cell(f"{c['total_dose']:.2f}")
            row.cell(str(c["fractions"]))
            row.cell(f"{c['dose_per_fraction']:.2f}")
            row.cell(_txt(c["model"]))
            row.cell(f"{c['bed']:.2f}")
            row.cell(f"{c['eqd2']:.2f}")

    # 4. Assumptions
    _section(pdf, "4. Radiobiological assumptions")
    courses = data["courses"]
    previous, planned = courses[:-1], courses[-1]
    previous_names = ", ".join(c["name"] for c in previous)
    rows = [
        ("alpha/beta used", f"{data['ab']:.2f} Gy ({data['ab_source']})"),
        ("Summation method",
         f"Sum of mean doses: {previous_names} (each after recovery) + "
         f"{planned['name']}, for the same organ volume in all courses."
         if mean_dose_notice else
         f"Peak-to-peak: {previous_names} (each after recovery) + "
         f"{planned['name']}, assuming the maximum doses of all courses coincide."),
        ("How recovery is applied", "Each percentage refers only to its own course, "
                                    f"is measured at the time of {planned['name']} and "
                                    "reduces only that course's BED. Recoveries are not "
                                    f"chained between intervals; {planned['name']} is "
                                    "counted at 100%."),
        ("Cumulative BED formula", " + ".join(
            [f"{c['name']} {c['bed']:.2f} x (1 - {c['recovery_percentage'] / 100:.2f})"
             for c in previous] + [f"{planned['name']} {planned['bed']:.2f}"]
        ) + f" = {data['bed_cumulative']:.2f} Gy"),
    ]
    for c in previous:
        rows.append((f"Recovery of {c['name']} effect at the time of {planned['name']}",
                     f"{c['recovery_percentage']}% after {c['months_to_planned']} months "
                     "(user-defined clinical judgement); "
                     f"BED after recovery {c['effective_bed']:.2f} Gy"))
    _rows(pdf, rows)
    if data["recovery_warning"]:
        _paragraph(pdf, data["recovery_warning"], style="I")

    # 5. Cumulative dose
    _section(pdf, "5. Cumulative dose and constraint")
    rows = [
        ("Cumulative BED", f"{data['bed_cumulative']:.2f} Gy"),
        ("Cumulative EQD2", f"{data['eqd2_cumulative']:.2f} Gy "
                            f"(alpha/beta = {data['ab']:.2f} Gy)"),
    ]
    constraint = data["constraint"]
    if constraint is not None:
        rows += [
            ("Constraint", f"{constraint['metric']}{' (MEAN DOSE)' if mean_dose_notice else ''} <= {constraint['eqd2']} Gy EQD2 "
                           f"(alpha/beta = {constraint['ab']} Gy)"),
            ("Constraint source", constraint["source"]),
            ("Constraint evidence", constraint["evidence"]),
            ("Literature reviewed", constraint["reviewed"]),
            ("EQD2 compared", f"{data['eqd2_compare']:.2f} Gy "
                              f"(LQ, alpha/beta = {constraint['ab']} Gy)"),
            ("Ratio to constraint", f"{data['ratio']:.2f}"),
        ]
    rows.append(("Assessment", data["verdict"]))
    _rows(pdf, rows)
    if data.get("limit_notice"):
        _paragraph(pdf, data["limit_notice"], style="B")
    for notice in data.get("course_notices", []):
        _paragraph(pdf, notice, style="B")
    if constraint is not None and constraint.get("note"):
        _paragraph(pdf, f"Note: {constraint['note']}", style="I")

    budget = data.get("dose_budget")
    if budget is not None:
        pdf.ln(1)
        _paragraph(pdf, f"Dose budget for {budget['planned_name']}", style="B")
        _rows(pdf, [
            ("Previous courses (after recovery)", f"{budget['previous_eqd2']:.2f} Gy EQD2"),
            ("Remaining budget", f"{max(budget['budget_eqd2'], 0):.2f} Gy EQD2"),
        ])
        if budget["rows"]:
            pdf.ln(1)
            pdf.set_font("Helvetica", "", 9)
            with pdf.table(col_widths=(12, 22, 18, 22, 18), text_align="CENTER",
                           line_height=5.5) as table:
                header = table.row()
                for h in ("Fx", "Max total dose, green <0.9 (Gy)", "Max dose/fx green (Gy)",
                          "Max total dose below constraint <1.0 (Gy)", "Max dose/fx below constraint (Gy)"):
                    header.cell(h)
                for row_data in budget["rows"]:
                    row = table.row()
                    for value in row_data.values():
                        row.cell(f"{value}" if isinstance(value, int) else f"{value:.2f}")

    # 6. Notes
    if data["notes"]:
        _section(pdf, "6. Clinical notes")
        _paragraph(pdf, data["notes"])

    # 7. Limitations
    _section(pdf, "7. Limitations")
    _paragraph(pdf,
               "Cumulative doses are point estimates from the doses entered by the user. "
               "They do not replace voxel-level dose accumulation, deformable image "
               "registration, DVH analysis or clinical judgement. Recovery is a "
               "user-defined assumption and is not derived from a built-in model. "
               "RadComp is intended for educational and research purposes only and is "
               "not a medical device. All results must be independently verified by a "
               "certified Medical Physicist or Radiation Oncologist.")
    pdf.ln(1)
    _paragraph(pdf,
               "For a 3D voxel-based volumetric analysis, the 3D Slicer extension "
               "SlicerRadReirradiation is recommended:")
    pdf.set_font("Helvetica", "U", 9)
    pdf.set_text_color(0, 70, 160)
    pdf.cell(0, 5, SLICER_EXTENSION_URL, link=SLICER_EXTENSION_URL,
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    # 8. References
    _section(pdf, "8. References")
    refs = ["Andratschke N, et al. European Society for Radiotherapy and Oncology and "
            "European Organisation for Research and Treatment of Cancer consensus on "
            "re-irradiation: definition, reporting, and clinical decision making. "
            "Lancet Oncol 2022;23:e469-e478."]
    if constraint is not None:
        refs.append(constraint["source"])
    if any("LQL" in c["model"] for c in data["courses"]):
        refs.append("Astrahan M. Some implications of linear-quadratic-linear radiation "
                    "dose-response with regard to hypofractionation. Med Phys 2008;35:4161-72.")
    for i, ref in enumerate(refs, start=1):
        _paragraph(pdf, f"[{i}] {ref}", size=8)

    return bytes(pdf.output())
