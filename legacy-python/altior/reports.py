"""Reports based on firm-scoped ALTIOR service data; exports CSV/XLSX/PDF."""
from __future__ import annotations
import csv
from pathlib import Path
from typing import Any
from .service import AltiorService, _requires

REPORTS = {
    "Expedientes": ["Código", "Cliente", "Asunto", "Estado", "Número de proceso", "Autoridad", "Juez", "Fecha de inicio"],
    "Agenda": ["Actividad", "Tipo", "Fecha y hora", "Estado", "Prioridad", "Responsable", "Cliente", "Expediente"],
    "Honorarios": ["Cliente", "Expediente", "Acuerdo", "Estado", "Total acordado", "Pagado", "Saldo", "Vencimiento"],
    "Fondos de terceros": ["Cliente", "Expediente", "Finalidad", "Beneficiario", "Estado", "Recibido", "Aplicado/devuelto", "Saldo disponible"],
    "Contabilidad": ["Fecha", "Tipo", "Categoría", "Descripción", "Cliente", "Expediente", "Importe", "Medio", "Referencia", "Origen"],
    "Biblioteca jurídica": ["Norma", "Tipo", "Materia", "Emisor", "Registro oficial", "Publicación", "Estado de verificación", "Última revisión", "Fuente"],
    "Plazos jurídicos": ["Actuación", "Inicio", "Duración", "Unidad", "Fecha calculada", "Estado de cálculo", "Artículo", "Supuestos", "Expediente"],
}

class ReportService:
    def __init__(self, service: AltiorService):
        self.svc = service

    @staticmethod
    def _date_ok(value: str | None, field: str) -> str | None:
        if not value:
            return None
        from datetime import date
        try: date.fromisoformat(value)
        except ValueError as exc: raise ValueError(f"{field}: use AAAA-MM-DD.") from exc
        return value

    @_requires("reports.read")
    def build(self, report: str, start_date: str | None = None, end_date: str | None = None) -> tuple[list[str], list[list[Any]]]:
        if report not in REPORTS: raise ValueError("Tipo de reporte no reconocido.")
        start_date = self._date_ok(start_date, "Fecha inicial")
        end_date = self._date_ok(end_date, "Fecha final")
        if start_date and end_date and start_date > end_date: raise ValueError("La fecha inicial no puede ser posterior a la fecha final.")
        if report == "Expedientes":
            data = self.svc.list_cases(include_archived=True)
            data = [x for x in data if self._between((x.get("start_date") or "")[:10], start_date, end_date)]
            rows = [[x.get("case_code"),x.get("client_name"),x.get("matter"),x.get("status"),x.get("process_number"),x.get("authority"),x.get("judge"),x.get("start_date")] for x in data]
        elif report == "Agenda":
            data = self.svc.list_agenda_items(include_completed=True)
            data = [x for x in data if self._between((x.get("due_at") or "")[:10], start_date, end_date)]
            rows = [[x.get("title"),x.get("item_type"),x.get("due_at"),x.get("status"),x.get("priority"),x.get("responsible"),x.get("client_name"),x.get("case_code")] for x in data]
        elif report == "Honorarios":
            data = self.svc.list_fee_agreements(include_archived=True)
            data = [x for x in data if self._between((x.get("due_date") or x.get("created_at") or "")[:10], start_date, end_date)]
            rows = [[x.get("client_name"),x.get("case_code"),x.get("description"),x.get("status"),x.get("agreed_amount"),x.get("paid_amount"),x.get("balance_amount"),x.get("due_date")] for x in data]
        elif report == "Fondos de terceros":
            data = self.svc.list_third_party_funds(include_closed=True)
            data = [x for x in data if self._between((x.get("created_at") or "")[:10], start_date, end_date)]
            rows = [[x.get("client_name"),x.get("case_code"),x.get("purpose"),x.get("beneficiary"),x.get("status"),x.get("received_amount"),x.get("spent_amount"),x.get("balance_amount")] for x in data]
        elif report == "Contabilidad":
            data = self.svc.list_accounting_transactions(start_date=start_date, end_date=end_date)
            rows = [[x.get("transaction_date"),x.get("transaction_type"),x.get("category"),x.get("description"),x.get("client_name"),x.get("case_code"),self.svc._cents_to_money(x.get("amount_cents",0)),x.get("payment_method"),x.get("reference"),x.get("source_type")] for x in data]
        elif report == "Biblioteca jurídica":
            data = self.svc.list_legal_sources(include_archived=True)
            data = [x for x in data if self._between((x.get("publication_date") or x.get("created_at") or "")[:10], start_date, end_date)]
            rows = [[x.get("title"),x.get("norm_type"),x.get("subject"),x.get("issuing_body"),x.get("official_number"),x.get("publication_date"),x.get("verified_status"),x.get("verified_on"),x.get("official_url")] for x in data]
        else:
            data = self.svc.list_deadline_calculations()
            data = [x for x in data if self._between((x.get("start_date") or "")[:10], start_date, end_date)]
            rows = [[x.get("title"),x.get("start_date"),x.get("duration_value"),x.get("unit"),x.get("computed_due"),x.get("computation_status"),x.get("article_reference"),x.get("assumptions"),x.get("case_code")] for x in data]
        return REPORTS[report], rows

    @staticmethod
    def _between(value: str, start: str | None, end: str | None) -> bool:
        if not value: return not (start or end)
        return (not start or value >= start) and (not end or value <= end)

    @_requires("reports.read")
    def export_csv(self, report: str, path: str | Path, start_date: str | None = None, end_date: str | None = None) -> int:
        headers, rows = self.build(report, start_date, end_date)
        target = Path(path); target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f); writer.writerow(headers); writer.writerows(rows)
        return len(rows)

    @_requires("reports.read")
    def export_xlsx(self, report: str, path: str | Path, start_date: str | None = None, end_date: str | None = None) -> int:
        try: from openpyxl import Workbook
        except ImportError as exc: raise RuntimeError("Para exportar Excel instala openpyxl: python -m pip install openpyxl") from exc
        headers, rows = self.build(report, start_date, end_date)
        wb = Workbook(); ws = wb.active; ws.title = report[:31]; ws.append(headers)
        for row in rows: ws.append(row)
        ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
        for col in ws.columns:
            letter = col[0].column_letter
            width = min(max(max(len(str(cell.value or "")) for cell in col) + 2, 12), 48)
            ws.column_dimensions[letter].width = width
        target = Path(path); target.parent.mkdir(parents=True, exist_ok=True); wb.save(target)
        return len(rows)

    @_requires("reports.read")
    def export_pdf(self, report: str, path: str | Path, start_date: str | None = None, end_date: str | None = None) -> int:
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import landscape, A4
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        except ImportError as exc: raise RuntimeError("Para exportar PDF instala reportlab: python -m pip install reportlab") from exc
        headers, rows = self.build(report, start_date, end_date)
        target = Path(path); target.parent.mkdir(parents=True, exist_ok=True)
        styles = getSampleStyleSheet(); story = [Paragraph("ALTIOR — Reporte: " + report, styles["Title"]), Spacer(1, 8)]
        period = f"Período: {start_date or 'sin inicio'} a {end_date or 'sin fin'}"
        story += [Paragraph(period, styles["Normal"]), Spacer(1, 10)]
        data = [[Paragraph(str(x), styles["BodyText"]) for x in headers]]
        data += [[Paragraph(str(v if v is not None else ""), styles["BodyText"]) for v in row] for row in rows]
        if not rows: data.append([Paragraph("Sin registros para los filtros seleccionados.", styles["BodyText"])] + [""] * (len(headers)-1))
        doc = SimpleDocTemplate(str(target), pagesize=landscape(A4), rightMargin=22, leftMargin=22, topMargin=24, bottomMargin=24)
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#6D1F2B")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#DED6CD")),("VALIGN",(0,0),(-1,-1),"TOP"),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F7F4EF")]),("FONTSIZE",(0,0),(-1,-1),7),("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4)]))
        story.append(table); doc.build(story)
        return len(rows)
