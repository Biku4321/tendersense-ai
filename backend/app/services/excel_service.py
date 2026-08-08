import io
from datetime import datetime
from app.models.evaluation import EvaluationReport, OverallStatus, VerdictStatus

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

GREEN  = "FF10B981"
RED    = "FFEF4444"
AMBER  = "FFF59E0B"
BLUE   = "FF3B82F6"
DARK   = "FF1E2533"
WHITE  = "FFFFFFFF"
LIGHT  = "FFF8FAFC"


def _thin_border():
    s = Side(style="thin", color="FFD1D5DB")
    return Border(left=s, right=s, top=s, bottom=s)


def generate_excel_report(report: EvaluationReport, tender_title: str = "") -> bytes:
    if not HAS_OPENPYXL:
        raise RuntimeError("openpyxl not installed. Run: pip install openpyxl")

    wb = openpyxl.Workbook()
    _build_summary_sheet(wb, report, tender_title)
    _build_matrix_sheet(wb, report)
    _build_scores_sheet(wb, report)
    if report.fraud_flags:
        _build_fraud_sheet(wb, report)
    if report.conflicts:
        _build_conflicts_sheet(wb, report)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()


def _header_cell(ws, row, col, value, bold=True, bg=DARK, fg=WHITE, size=11):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = Font(bold=bold, color=fg, size=size, name="Calibri")
    cell.fill = PatternFill("solid", fgColor=bg)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = _thin_border()
    return cell


def _data_cell(ws, row, col, value, bg=WHITE, bold=False, align="left"):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = Font(bold=bold, name="Calibri", size=10)
    cell.fill = PatternFill("solid", fgColor=bg)
    cell.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
    cell.border = _thin_border()
    return cell


def _build_summary_sheet(wb, report: EvaluationReport, tender_title: str):
    ws = wb.active
    ws.title = "Summary"
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 22
    ws.row_dimensions[1].height = 40

    ws.merge_cells("A1:D1")
    title = ws.cell(row=1, column=1, value=f"TenderSense AI — Evaluation Report")
    title.font = Font(bold=True, size=16, color=WHITE, name="Calibri")
    title.fill = PatternFill("solid", fgColor=BLUE)
    title.alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A2:D2")
    sub = ws.cell(row=2, column=1, value=tender_title or report.tender_title or "Procurement Evaluation")
    sub.font = Font(bold=False, size=11, color="FF374151", name="Calibri")
    sub.alignment = Alignment(horizontal="center", vertical="center")
    sub.fill = PatternFill("solid", fgColor=LIGHT)

    ws.row_dimensions[4].height = 24
    for col, (label, val, bg) in enumerate([
        ("Total Bidders", str(report.total_bidders), DARK),
        ("Eligible", str(report.eligible_count), GREEN),
        ("Not Eligible", str(report.not_eligible_count), RED),
        ("Manual Review", str(report.manual_review_count), AMBER),
    ], start=1):
        _header_cell(ws, 4, col, label, bg=bg)
        ws.row_dimensions[5].height = 36
        c = ws.cell(row=5, column=col, value=val)
        c.font = Font(bold=True, size=20, color=bg if bg != DARK else WHITE, name="Calibri")
        c.fill = PatternFill("solid", fgColor="FFF9FAFB")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = _thin_border()

    ws.row_dimensions[7].height = 20
    _header_cell(ws, 7, 1, "Generated", bg="FF6B7280")
    _data_cell(ws, 7, 2, report.generated_at.strftime("%d %b %Y %H:%M UTC"), align="center")
    _header_cell(ws, 8, 1, "Report ID", bg="FF6B7280")
    _data_cell(ws, 8, 2, report.id, align="center")
    if report.top_bidder_score > 0:
        top = next((e for e in report.bidder_evaluations if e.bidder_id == report.top_bidder_id), None)
        _header_cell(ws, 9, 1, "Top Bidder", bg=GREEN)
        _data_cell(ws, 9, 2, top.bidder_name if top else "—", bold=True, align="center")
        _header_cell(ws, 9, 3, "Score", bg=GREEN)
        _data_cell(ws, 9, 4, f"{report.top_bidder_score:.1f}/100", bold=True, align="center")


def _build_matrix_sheet(wb, report: EvaluationReport):
    ws = wb.create_sheet("Evaluation Matrix")
    ws.sheet_view.showGridLines = False

    evals = report.bidder_evaluations
    if not evals:
        return

    criteria_labels = [v.criterion_label for v in evals[0].criteria_verdicts]
    headers = ["Bidder Name", "Score", "Risk", "Status"] + criteria_labels + ["Recommendation"]

    ws.row_dimensions[1].height = 28
    for col, h in enumerate(headers, 1):
        _header_cell(ws, 1, col, h)
        ws.column_dimensions[get_column_letter(col)].width = max(14, len(h) + 4)

    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 10
    ws.column_dimensions["C"].width = 10
    ws.column_dimensions["D"].width = 14

    status_colors = {
        OverallStatus.ELIGIBLE: GREEN,
        OverallStatus.NOT_ELIGIBLE: RED,
        OverallStatus.MANUAL_REVIEW: AMBER,
    }
    verdict_colors = {
        VerdictStatus.PASS: GREEN,
        VerdictStatus.FAIL: RED,
        VerdictStatus.MANUAL_REVIEW: AMBER,
    }
    verdict_labels = {
        VerdictStatus.PASS: "✓ PASS",
        VerdictStatus.FAIL: "✗ FAIL",
        VerdictStatus.MANUAL_REVIEW: "⚠ REVIEW",
    }

    for row, ev in enumerate(evals, start=2):
        ws.row_dimensions[row].height = 22
        bg = "FFF9FAFB" if row % 2 == 0 else WHITE
        _data_cell(ws, row, 1, ev.bidder_name, bg=bg, bold=True)
        _data_cell(ws, row, 2, f"{ev.score:.1f}", bg=bg, align="center")
        risk_bg = {"low": GREEN, "medium": AMBER, "high": RED}.get(ev.risk_level.value, AMBER)
        _data_cell(ws, row, 3, ev.risk_level.value.upper(), bg=f"FF{_hex_lighten(risk_bg)}", align="center")
        sc = status_colors.get(ev.overall_status, AMBER)
        _data_cell(ws, row, 4, ev.overall_status.value.replace("_", " ").title(), bg=f"FF{_hex_lighten(sc)}", bold=True, align="center")

        for col, verdict in enumerate(ev.criteria_verdicts, start=5):
            vc = verdict_colors.get(verdict.status, AMBER)
            label = verdict_labels.get(verdict.status, verdict.status.value)
            cell = _data_cell(ws, row, col, label, bg=f"FF{_hex_lighten(vc)}", align="center")

        last_col = 5 + len(criteria_labels)
        _data_cell(ws, row, last_col, ev.recommendation, bg=bg)


def _build_scores_sheet(wb, report: EvaluationReport):
    ws = wb.create_sheet("Bidder Scores")
    ws.sheet_view.showGridLines = False
    evals = sorted(report.bidder_evaluations, key=lambda e: e.score, reverse=True)

    headers = ["Rank", "Bidder Name", "Score /100", "Risk Level", "Status", "Pass", "Fail", "Review", "Recommendation"]
    ws.row_dimensions[1].height = 28
    for col, h in enumerate(headers, 1):
        _header_cell(ws, 1, col, h)

    ws.column_dimensions["A"].width = 8
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 14
    ws.column_dimensions["E"].width = 16
    ws.column_dimensions["I"].width = 40

    for rank, ev in enumerate(evals, start=1):
        row = rank + 1
        ws.row_dimensions[row].height = 22
        bg = "FFFFF9C4" if rank == 1 and ev.overall_status.value == "eligible" else ("FFF9FAFB" if row % 2 == 0 else WHITE)
        _data_cell(ws, row, 1, rank, bg=bg, align="center", bold=(rank == 1))
        _data_cell(ws, row, 2, ev.bidder_name, bg=bg, bold=(rank == 1))
        _data_cell(ws, row, 3, f"{ev.score:.1f}", bg=bg, align="center", bold=True)
        risk_bg = {"low": "FFD1FAE5", "medium": "FFFEF3C7", "high": "FFFEE2E2"}.get(ev.risk_level.value, WHITE)
        _data_cell(ws, row, 4, ev.risk_level.value.upper(), bg=risk_bg, align="center")
        _data_cell(ws, row, 5, ev.overall_status.value.replace("_", " ").title(), bg=bg, align="center")
        _data_cell(ws, row, 6, ev.pass_count, bg=bg, align="center")
        _data_cell(ws, row, 7, ev.fail_count, bg=bg, align="center")
        _data_cell(ws, row, 8, ev.review_count, bg=bg, align="center")
        _data_cell(ws, row, 9, ev.recommendation, bg=bg)


def _build_fraud_sheet(wb, report: EvaluationReport):
    ws = wb.create_sheet("Fraud Flags")
    ws.sheet_view.showGridLines = False
    _header_cell(ws, 1, 1, "Flag Type", bg="FFDC2626")
    _header_cell(ws, 1, 2, "Bidders Involved", bg="FFDC2626")
    _header_cell(ws, 1, 3, "Description", bg="FFDC2626")
    _header_cell(ws, 1, 4, "Similarity", bg="FFDC2626")
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 40
    ws.column_dimensions["C"].width = 60
    ws.column_dimensions["D"].width = 12
    for row, flag in enumerate(report.fraud_flags, start=2):
        _data_cell(ws, row, 1, flag.flag_type.replace("_", " ").title())
        _data_cell(ws, row, 2, " & ".join(flag.bidder_names))
        _data_cell(ws, row, 3, flag.description)
        _data_cell(ws, row, 4, f"{flag.similarity_score:.0%}", align="center")


def _build_conflicts_sheet(wb, report: EvaluationReport):
    ws = wb.create_sheet("Tender Conflicts")
    ws.sheet_view.showGridLines = False
    _header_cell(ws, 1, 1, "Severity", bg="FF7C3AED")
    _header_cell(ws, 1, 2, "Criteria Involved", bg="FF7C3AED")
    _header_cell(ws, 1, 3, "Description", bg="FF7C3AED")
    _header_cell(ws, 1, 4, "Suggestion", bg="FF7C3AED")
    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 50
    ws.column_dimensions["D"].width = 40
    for row, c in enumerate(report.conflicts, start=2):
        sev_bg = {"critical": "FFFEE2E2", "warning": "FFFEF3C7", "info": "FFEFF6FF"}.get(c.severity.value, WHITE)
        _data_cell(ws, row, 1, c.severity.value.upper(), bg=sev_bg, align="center", bold=True)
        _data_cell(ws, row, 2, " + ".join(c.criteria_labels))
        _data_cell(ws, row, 3, c.description)
        _data_cell(ws, row, 4, c.suggestion)


def _hex_lighten(hex_color: str) -> str:
    mapping = {
        GREEN: "D1FAE5",
        RED:   "FEE2E2",
        AMBER: "FEF3C7",
        BLUE:  "DBEAFE",
    }
    return mapping.get(hex_color, "F9FAFB")
