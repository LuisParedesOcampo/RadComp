/** Draws the report as an A4 PDF. Loaded only when a report is requested. */
import { jsPDF } from "jspdf";
import { autoTable, type CellHookData } from "jspdf-autotable";
import type { Block } from "./report";

const MARGIN = 10;
const TOP = 19;
const BOTTOM = 15;
const LINE = 0.2;

export function renderReport(blocks: Block[], now = new Date()): jsPDF {
  const pdf = new jsPDF({ format: "a4", unit: "mm" });
  const width = pdf.internal.pageSize.getWidth() - 2 * MARGIN;
  const limit = pdf.internal.pageSize.getHeight() - BOTTOM;
  let y = TOP;

  const reserve = (height: number) => {
    if (y + height > limit) {
      pdf.addPage();
      y = TOP;
    }
  };
  const table = (options: Parameters<typeof autoTable>[1]) => {
    autoTable(pdf, {
      startY: y,
      theme: "grid",
      margin: { left: MARGIN, right: MARGIN, top: TOP, bottom: BOTTOM },
      rowPageBreak: "avoid",
      styles: { font: "helvetica", fontSize: 9, cellPadding: 1, textColor: 0, lineColor: 120, lineWidth: LINE },
      headStyles: { fillColor: 255, fontStyle: "bold" },
      didDrawPage: (data) => { y = data.cursor!.y; },
      ...options,
    });
    y += 1;
  };

  pdf.setFont("helvetica", "bold").setFontSize(16).text("Re-irradiation Dose Report", MARGIN, y + 6);
  y += 9;

  for (const block of blocks) {
    switch (block.kind) {
      case "section":
        reserve(22); // keeps the title with the start of its content
        y += 2;
        pdf.setFillColor(230, 238, 247).rect(MARGIN, y, width, 7, "F");
        pdf.setFont("helvetica", "bold").setFontSize(11).text(block.title, MARGIN + 1, y + 4.9);
        y += 8;
        break;
      case "rows":
        table({ body: block.rows, columnStyles: { 0: { cellWidth: width * 0.35, fontStyle: "bold" } } });
        break;
      case "table": {
        const total = block.widths.reduce((a, b) => a + b, 0);
        table({
          pageBreak: "avoid",
          head: [block.head],
          body: block.body,
          styles: { font: "helvetica", fontSize: 9, cellPadding: 1, textColor: 0, lineColor: 120, lineWidth: LINE, halign: "center" },
          didParseCell: (data: CellHookData) => {
            data.cell.styles.cellWidth = (width * block.widths[data.column.index]) / total;
          },
        });
        break;
      }
      case "paragraph": {
        const size = block.small ? 8 : 9;
        pdf.setFont("helvetica", block.style ?? "normal").setFontSize(size);
        const lines: string[] = pdf.splitTextToSize(block.text, width - 2);
        for (const line of lines) {
          reserve(5);
          pdf.text(line, MARGIN + 1, y + 3.6);
          y += 5;
        }
        break;
      }
      case "link":
        reserve(5);
        pdf.setFont("helvetica", "normal").setFontSize(9).setTextColor(0, 70, 160);
        pdf.textWithLink(block.url, MARGIN + 1, y + 3.6, { url: block.url });
        pdf.setTextColor(0);
        y += 5;
        break;
    }
  }

  const two = (n: number) => String(n).padStart(2, "0");
  const date = `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())} ${two(now.getHours())}:${two(now.getMinutes())}`;
  const pages = pdf.getNumberOfPages();
  for (let page = 1; page <= pages; page++) {
    pdf.setPage(page).setTextColor(110).setDrawColor(200).setLineWidth(LINE);
    pdf.setFont("helvetica", "bold").setFontSize(9);
    pdf.text("RadComp - Re-irradiation report", MARGIN, 14);
    pdf.text(date, MARGIN + width, 14, { align: "right" });
    pdf.line(MARGIN, 16, MARGIN + width, 16);
    pdf.setFont("helvetica", "italic").setFontSize(8);
    pdf.text(`Educational and research use only - page ${page}/${pages}`, MARGIN + width / 2, limit + 7, { align: "center" });
  }
  return pdf;
}
