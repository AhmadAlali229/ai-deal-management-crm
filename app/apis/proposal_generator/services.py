from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def build_proposal_pdf(client, deal, product, proposal_data):
    """Render a generated proposal as a PDF document and return its bytes."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    title = proposal_data.get("proposal_title") or f"{client.name} Proposal"

    story = [
        Paragraph(escape(title), styles["Title"]),
        Spacer(1, 12),
    ]

    info_rows = [["Client", client.name]]
    if client.industry:
        info_rows.append(["Industry", client.industry])
    if client.segment:
        info_rows.append(["Segment", client.segment])
    if product:
        info_rows.append(["Product", product.name])
    if deal:
        info_rows.append(["Deal", deal.name])
        if deal.value is not None:
            info_rows.append(["Deal Value", f"${deal.value:,.2f}"])

    info_table = Table(
        [[escape(str(label)), escape(str(value))] for label, value in info_rows],
        colWidths=[1.5 * inch, 4.5 * inch],
    )
    info_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(info_table)
    story.append(Spacer(1, 18))

    sections = [
        ("Client Summary", proposal_data.get("client_summary")),
        ("Problem Statement", proposal_data.get("problem_statement")),
        ("Proposed Solution", proposal_data.get("proposed_solution")),
        ("Expected Value", proposal_data.get("expected_value")),
        ("Next Step", proposal_data.get("next_step")),
    ]

    for heading, text in sections:
        if not text:
            continue
        story.append(Paragraph(escape(heading), styles["Heading2"]))
        for paragraph in str(text).split("\n"):
            paragraph = paragraph.strip()
            if paragraph:
                story.append(Paragraph(escape(paragraph), styles["BodyText"]))
        story.append(Spacer(1, 12))

    doc.build(story)
    return buffer.getvalue()
