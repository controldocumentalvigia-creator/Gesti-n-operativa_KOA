import io
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.units import cm

AZUL = colors.HexColor("#0B2A6F")
GRIS = colors.HexColor("#E8ECF4")
TEXTO = colors.HexColor("#1F2430")

def _styles():
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle(name="KOA_Title", parent=ss["Title"], textColor=colors.white, fontSize=20, alignment=1))
    ss.add(ParagraphStyle(name="KOA_H1", parent=ss["Heading1"], textColor=AZUL, fontSize=15, spaceAfter=6))
    ss.add(ParagraphStyle(name="KOA_Body", parent=ss["BodyText"], textColor=TEXTO, fontSize=9.5, leading=13))
    return ss

def _page_number(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(AZUL)
    canvas.rect(0, A4[1] - 1.2*cm, A4[0], 1.2*cm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(1.5*cm, A4[1] - 0.8*cm, "KOA – Informe de Gestión Operativa")
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(A4[0] - 1.5*cm, 1*cm, f"Página {doc.page}")
    canvas.restoreState()

def _table(data, widths):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS]),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
    ]))
    return t

def build_pdf(kpis, route_df, jornada_df, stop_pax, novedades_df, summary_text, period_label, warnings):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.5*cm, rightMargin=1.5*cm, topMargin=2*cm, bottomMargin=2*cm, title="KOA - Informe")
    ss = _styles()
    story = []

    story.append(Spacer(1, 4*cm))
    story.append(Paragraph("KOA Compañía de Financiamiento", ss["KOA_Title"]))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("Informe de Gestión Operativa", ss["KOA_H1"]))
    story.append(Paragraph(f"Periodo analizado: <b>{period_label}</b>", ss["KOA_Body"]))
    story.append(PageBreak())

    story.append(Paragraph("1. Indicadores principales", ss["KOA_H1"]))
    kpi_rows = [["Indicador", "Valor"],
                ["Total usuarios", f"{kpis['total_usuarios']:,.0f}"],
                ["Servicios programados", f"{kpis['servicios_programados']:,}"],
                ["Servicios con usuarios", f"{kpis['servicios_ejecutados_con_usuarios']:,}"],
                ["Servicios sin usuarios", f"{kpis['servicios_ejecutados_sin_usuarios']:,}"],
                ["Servicios no realizados", f"{kpis['servicios_no_realizados']:,}"],
                ["% cumplimiento", f"{kpis['pct_cumplimiento']:.1f}%"]]
    story.append(_table(kpi_rows, [10*cm, 4*cm]))
    story.append(Spacer(1, 0.4*cm))

    if not stop_pax.empty:
        story.append(Paragraph("2. Análisis de paraderos", ss["KOA_H1"]))
        data = [["Paradero", "Frecuencia", "Pasajeros Reales", "Combinación", "Promedio (Est.)", "Total Individual"]]
        for _, r in stop_pax.iterrows():
            data.append([str(r["paradero"]), f"{r['frecuencia']:,}", 
                         f"{r['pasajeros_reales']:,.0f}" if pd.notna(r['pasajeros_reales']) else "-",
                         f"{r['pasajeros_combinacion']:,.0f}" if pd.notna(r['pasajeros_combinacion']) else "-",
                         f"{r['pasajeros_promedio_individual']:,.0f}" if pd.notna(r['pasajeros_promedio_individual']) else "-",
                         f"{r['pasajeros_total_individual']:,.0f}" if pd.notna(r['pasajeros_total_individual']) else "-"])
        story.append(_table(data, [3*cm, 2.5*cm, 2.5*cm, 2.5*cm, 2.5*cm, 2.5*cm]))
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph("Nota: El promedio individual de Virrey/Polo es una estimación 50/50 de la combinación.", ss["KOA_Body"]))

    story.append(PageBreak())
    story.append(Paragraph("3. Resumen ejecutivo", ss["KOA_H1"]))
    for line in summary_text.split("\n"):
        if line.strip(): story.append(Paragraph(line.replace("&", "&amp;"), ss["KOA_Body"]))
        else: story.append(Spacer(1, 0.2*cm))

    doc.build(story, onFirstPage=_page_number, onLaterPages=_page_number)
    return buf.getvalue()

def to_excel_bytes(tables: dict) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for name, df in tables.items():
            if isinstance(df, pd.DataFrame) and not df.empty: df.to_excel(w, sheet_name=name[:31], index=False)
    return buf.getvalue()

def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")
