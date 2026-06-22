"""
Generates a downloadable PDF report for a resume analysis using ReportLab.
"""
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    ListFlowable,
    ListItem,
)

PRIMARY = colors.HexColor("#6366F1")
DARK = colors.HexColor("#1E1B2E")
GREEN = colors.HexColor("#22C55E")
RED = colors.HexColor("#EF4444")
GRAY = colors.HexColor("#6B7280")


def _score_color(score):
    if score >= 75:
        return GREEN
    if score >= 50:
        return colors.HexColor("#F59E0B")
    return RED


def _bullet_list(items, style):
    if not items:
        return Paragraph("None identified.", style)
    return ListFlowable(
        [ListItem(Paragraph(item, style), leftIndent=6) for item in items],
        bulletType="bullet",
        start="circle",
        leftIndent=14,
    )


def generate_report_pdf(analysis, user, output_path):
    """Builds a PDF report file at output_path for the given Analysis + User."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        title="Resume Analysis Report",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleCustom", parent=styles["Title"], textColor=DARK, fontSize=22, spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        "Subtitle", parent=styles["Normal"], textColor=GRAY, fontSize=10, spaceAfter=16
    )
    heading_style = ParagraphStyle(
        "HeadingCustom",
        parent=styles["Heading2"],
        textColor=PRIMARY,
        fontSize=14,
        spaceBefore=14,
        spaceAfter=8,
    )
    body_style = ParagraphStyle("BodyCustom", parent=styles["Normal"], fontSize=10, leading=14)
    score_label_style = ParagraphStyle(
        "ScoreLabel", parent=styles["Normal"], fontSize=11, textColor=DARK
    )

    elements = []

    elements.append(Paragraph("AI Resume Analysis Report", title_style))
    elements.append(
        Paragraph(
            f"Candidate: {user.full_name} &nbsp;|&nbsp; File: {analysis.original_filename} "
            f"&nbsp;|&nbsp; Generated: {analysis.created_at.strftime('%B %d, %Y %H:%M')}",
            subtitle_style,
        )
    )

    # Score summary table
    ats_color = _score_color(analysis.ats_score)
    overall_color = _score_color(analysis.overall_score)
    score_table = Table(
        [
            [
                Paragraph("ATS Score", score_label_style),
                Paragraph("Overall Score", score_label_style),
            ],
            [
                Paragraph(f"<font size=22 color='{ats_color.hexval()}'><b>{analysis.ats_score}/100</b></font>", body_style),
                Paragraph(f"<font size=22 color='{overall_color.hexval()}'><b>{analysis.overall_score}/100</b></font>", body_style),
            ],
        ],
        colWidths=[8.5 * cm, 8.5 * cm],
    )
    score_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F4F4F8")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#E0E0E8")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E0E0E8")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    elements.append(score_table)
    elements.append(Spacer(1, 12))

    if analysis.summary:
        elements.append(Paragraph("Summary", heading_style))
        elements.append(Paragraph(analysis.summary, body_style))

    elements.append(Paragraph("Detected Skills", heading_style))
    elements.append(Paragraph(", ".join(analysis.skills) if analysis.skills else "None detected.", body_style))

    elements.append(Paragraph("Missing Keywords", heading_style))
    elements.append(_bullet_list(analysis.missing_keywords, body_style))

    elements.append(Paragraph("Strengths", heading_style))
    elements.append(_bullet_list(analysis.strengths, body_style))

    elements.append(Paragraph("Weaknesses", heading_style))
    elements.append(_bullet_list(analysis.weaknesses, body_style))

    elements.append(Paragraph("Grammar & Language Issues", heading_style))
    elements.append(_bullet_list(analysis.grammar_issues, body_style))

    elements.append(Paragraph("Recommended Job Roles", heading_style))
    elements.append(_bullet_list(analysis.job_recommendations, body_style))

    elements.append(Paragraph("Improvement Suggestions", heading_style))
    elements.append(_bullet_list(analysis.improvement_suggestions, body_style))

    elements.append(Spacer(1, 20))
    elements.append(
        Paragraph(
            "<font size=8 color='#9CA3AF'>Generated by AI Resume Analyzer — Powered by Google Gemini AI</font>",
            body_style,
        )
    )

    doc.build(elements)
    return output_path
