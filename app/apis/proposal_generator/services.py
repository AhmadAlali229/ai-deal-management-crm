from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def build_proposal_pdf(client, deal, product, proposal_data):
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.7 * inch,
        leftMargin=0.7 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DealIQTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=26,
        textColor=colors.HexColor("#145c43"),
        spaceAfter=16,
    )
    section_style = ParagraphStyle(
        "DealIQSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#1a7a55"),
        spaceBefore=14,
        spaceAfter=7,
    )
    body_style = ParagraphStyle(
        "DealIQBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=10,
        leading=15,
        textColor=colors.HexColor("#33483f"),
        spaceAfter=8,
    )
    meta_style = ParagraphStyle(
        "DealIQMeta",
        parent=body_style,
        textColor=colors.HexColor("#66786f"),
    )

    story = [
        Paragraph(escape(proposal_data.get("proposal_title") or "Proposal"), title_style),
        Paragraph("Deal IQ Proposal", meta_style),
        Spacer(1, 8),
    ]

    client_bits = [
        f"<b>Client:</b> {escape(client.name)}",
        f"<b>Industry:</b> {escape(client.industry or 'Not specified')}",
        f"<b>Segment:</b> {escape(client.segment or 'Not specified')}",
    ]

    primary_contact = client.contacts.filter(is_primary=True).first() or client.contacts.first()
    if primary_contact:
        contact_line = primary_contact.name
        if primary_contact.title:
            contact_line += f" / {primary_contact.title}"
        if primary_contact.email:
            contact_line += f" / {primary_contact.email}"
        client_bits.append(f"<b>Contact:</b> {escape(contact_line)}")

    if deal:
        client_bits.append(f"<b>Deal:</b> {escape(deal.name)}")

    if product:
        client_bits.append(f"<b>Product:</b> {escape(product.name)}")

    story.append(Paragraph("Client", section_style))
    story.append(Paragraph("<br/>".join(client_bits), body_style))

    sections = [
        ("Situation", proposal_data.get("client_summary")),
        ("Problem Statement", proposal_data.get("problem_statement")),
        ("Recommended Proposal", proposal_data.get("proposed_solution")),
        ("Expected Value", proposal_data.get("expected_value")),
        ("Next Step", proposal_data.get("next_step")),
    ]

    for heading, value in sections:
        story.append(Paragraph(heading, section_style))
        story.append(Paragraph(escape(value or "Not specified"), body_style))

    document.build(story)
    buffer.seek(0)
    return buffer.getvalue()
