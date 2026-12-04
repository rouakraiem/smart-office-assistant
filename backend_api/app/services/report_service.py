"""Rapport PDF d'une session (ReportLab)."""
from __future__ import annotations

import io
from datetime import datetime

from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ORANGE = colors.HexColor("#F97316")
NAVY = colors.HexColor("#0F172A")
GREY = colors.HexColor("#F1F5F9")
LABELS = {"correct": "Correcte", "warning": "Attention", "bad": "Mauvaise", "unknown": "Non mesurée"}
SEVERITY = {"info": "Info", "warning": "Attention", "critical": "Critique"}
DISCLAIMER = ("Ce rapport présente des indicateurs ergonomiques calculés à partir d'une caméra 2D. "
              "Il ne constitue pas un diagnostic médical. Les seuils sont indicatifs.")


def fmt_duration(seconds: float | None) -> str:
    s = int(round(seconds or 0))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h} h {m:02d} min" if h else (f"{m} min {sec:02d} s" if m else f"{sec} s")


def _fmt_date(iso: str | None) -> str:
    if not iso:
        return "-"
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return iso


def _table(data, col_widths, header=True) -> Table:
    t = Table(data, colWidths=col_widths, repeatRows=1 if header else 0)
    style = [("FONTNAME", (0, 0), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 9),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GREY]),
             ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(style))
    return t


def _score_chart(timeline: list[dict]) -> Drawing | None:
    pts = [(p["t"], p["score"]) for p in timeline if p["score"] is not None]
    if len(pts) < 2:
        return None
    # une seule serie : on moyenne les scores des personnes par seconde
    by_t: dict[int, list[float]] = {}
    for t, s in pts:
        by_t.setdefault(int(t), []).append(s)
    series = sorted((t, sum(v) / len(v)) for t, v in by_t.items())
    d = Drawing(16 * cm, 6 * cm)
    lp = LinePlot()
    lp.x, lp.y, lp.width, lp.height = 40, 25, 16 * cm - 60, 6 * cm - 50
    lp.data = [series]
    lp.lines[0].strokeColor = ORANGE
    lp.lines[0].strokeWidth = 1.5
    lp.yValueAxis.valueMin, lp.yValueAxis.valueMax, lp.yValueAxis.valueStep = 0, 100, 25
    lp.xValueAxis.labelTextFormat = lambda v: f"{int(v)} s"
    lp.xValueAxis.labels.fontSize = lp.yValueAxis.labels.fontSize = 7
    d.add(lp)
    d.add(String(40, 6 * cm - 14, "Score ergonomique au fil du temps (moyenne des personnes)",
                 fontSize=8, fontName="Helvetica", fillColor=NAVY))
    return d


def build_report_pdf(detail: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title=f"Rapport de session {detail['id']}", author="Smart Office Assistant")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], textColor=NAVY, fontSize=20, alignment=0)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=ORANGE, fontSize=13, spaceBefore=12)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9, leading=12)
    small = ParagraphStyle("s", parent=body, fontSize=8, textColor=colors.HexColor("#64748B"))

    el = [Paragraph("Smart Office Assistant", h1),
          Paragraph(f"Rapport de session n° {detail['id']}", ss["Heading3"]), Spacer(1, 6)]

    score = "n/a" if detail["avg_score"] is None else f"{detail['avg_score']:.0f} / 100"
    el.append(_table([
        ["Source", detail["source_name"], "Début", _fmt_date(detail["started_at"])],
        ["Statut", detail["status"], "Durée", fmt_duration(detail["duration_s"])],
        ["Personnes suivies", str(detail["person_count"]), "Alertes", str(detail["alert_count"])],
        ["Score moyen", score, "Temps actif", fmt_duration(detail["active_s"])],
        ["Temps assis", fmt_duration(detail["sitting_s"]), "Temps debout", fmt_duration(detail["standing_s"])],
        ["Faible mouvement", fmt_duration(detail["idle_s"]), "", ""],
    ], [4 * cm, 4.5 * cm, 4 * cm, 4.5 * cm], header=False))

    el.append(Paragraph("Répartition des postures", h2))
    ls = detail["label_seconds"]
    total = sum(ls.values()) or 1
    rows = [["Posture", "Durée", "Part"]] + [
        [LABELS[k], fmt_duration(ls.get(k, 0)), f"{100 * ls.get(k, 0) / total:.0f} %"]
        for k in ("correct", "warning", "bad", "unknown")]
    el.append(_table(rows, [6 * cm, 5 * cm, 4 * cm]))

    if detail["persons"]:
        el.append(Paragraph("Détail par personne", h2))
        rows = [["ID", "Score", "Assis", "Faible mouvement", "Assis continu max", "Alertes"]]
        for p in detail["persons"]:
            rows.append([f"#{p['track_id']}", "n/a" if p["avg_score"] is None else f"{p['avg_score']:.0f}",
                         fmt_duration(p["sitting_s"]), fmt_duration(p["idle_s"]),
                         fmt_duration(p["max_continuous_sitting_s"]), str(p["alert_count"])])
        el.append(_table(rows, [1.6 * cm, 2 * cm, 3 * cm, 3.6 * cm, 4 * cm, 2.8 * cm]))

    chart = _score_chart(detail["timeline"])
    if chart:
        el += [Paragraph("Évolution du score", h2), chart]

    el.append(Paragraph("Alertes et recommandations", h2))
    if detail["alerts"]:
        rows = [["Temps", "ID", "Gravité", "Conseil"]]
        for a in detail["alerts"][:40]:
            rows.append([fmt_duration(a["t"]), f"#{a['track_id']}", SEVERITY.get(a["severity"], a["severity"]),
                         Paragraph(f"<b>{a['title']}</b><br/>{a['message']}", body)])
        el.append(_table(rows, [2.2 * cm, 1.4 * cm, 2.2 * cm, 11.2 * cm]))
        if len(detail["alerts"]) > 40:
            el.append(Paragraph(f"... et {len(detail['alerts']) - 40} autres alertes.", small))
    else:
        el.append(Paragraph("Aucune alerte déclenchée pendant cette session.", body))

    el += [Spacer(1, 14), Paragraph(DISCLAIMER, small)]
    doc.build(el)
    return buf.getvalue()
