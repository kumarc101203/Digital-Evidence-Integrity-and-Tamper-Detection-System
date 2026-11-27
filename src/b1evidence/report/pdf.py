"""PDF forensic report via reportlab."""
from __future__ import annotations

from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _table(rows, widths=None):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey), ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                           ("FONTSIZE", (0, 0), (-1, -1), 6.5), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return t


def export_pdf(report: dict, path) -> None:
    """Write the report as a PDF with reportlab."""
    st = getSampleStyleSheet()
    cell = st["BodyText"].clone("cell", fontSize=6.5, leading=8)
    P = lambda s: Paragraph(escape(str(s)), cell)
    doc = SimpleDocTemplate(str(path), pagesize=landscape(A4), title=f"Forensic report {report['case_id']}",
                            leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24)
    s = [Paragraph(f"Digital Evidence Integrity Report: case {escape(report['case_id'])}", st["Title"]),
         Paragraph(escape(f"Generated {report['generated_utc']} by b1evidence {report['tool_version']}"), st["Normal"]),
         Paragraph(escape(f"Manifest signature: {report['signature']['status']} (key {report['signature']['key_id']}). "
                          f"Custody chain: {'VALID' if report['chain']['ok'] else 'INVALID: ' + report['chain']['reason']}"),
                   st["Normal"]), Spacer(1, 8), Paragraph("Evidence and verification", st["Heading2"])]
    by_id = {v["evidence_id"]: v for v in report["verification"]}
    rows = [["Evidence", "Name", "Size", "SHA-256", "Acquired (UTC)", "Examiner", "Result"]]
    for e in report["evidence"]:
        v = by_id.get(e["evidence_id"], {})
        rows.append([P(e["evidence_id"]), P(e["original_name"]), P(e["byte_size"]), P(e["sha256"]),
                     P(e["acquisition_utc"]), P(e["examiner"]), P(f"{v.get('status', '-')} / {v.get('detail', '-')}")])
    s += [_table(rows, [60, 110, 45, 300, 85, 60, 80]), Spacer(1, 8), Paragraph("Chain of custody", st["Heading2"])]
    rows = [["#", "Evidence", "Actor", "Action", "Time (UTC)", "Reason", "Event hash"]]
    for e in report["custody_events"]:
        rows.append([P(e["event_id"]), P(e["evidence_id"]), P(e["actor"]), P(e["action"]), P(e["timestamp_utc"]),
                     P(e["reason"]), P(e["event_hash"][:16] + "...")])
    s += [_table(rows, [25, 60, 60, 70, 100, 280, 90]), Spacer(1, 8), Paragraph("Limitations", st["Heading2"])]
    s += [Paragraph(escape("- " + l), st["Normal"]) for l in report["limitations"]]
    doc.build(s)
