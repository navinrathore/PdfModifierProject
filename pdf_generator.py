from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.enums import TA_CENTER

def generate_modified_pdf(data: dict, output_path: str):
    """
    Generates a fresh PDF document using ReportLab based on the extracted/modified data.
    """
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Custom Styles for our "similar" formatted document
    title_style = ParagraphStyle(
        name='TitleStyle',
        parent=styles['Heading1'],
        alignment=TA_CENTER,
        spaceAfter=20
    )
    
    info_style = ParagraphStyle(
        name='InfoStyle',
        parent=styles['Normal'],
        spaceAfter=10,
        fontSize=11,
        leading=14
    )
    
    story = []
    
    # Title
    story.append(Paragraph("Processed Document Information", title_style))
    story.append(Spacer(1, 12))
    
    # Entities Section
    # Using 'N/A' if the LLM couldn't find the field or returned null
    story.append(Paragraph(f"<b>Date:</b> {data.get('date') or 'N/A'}", info_style))
    story.append(Paragraph(f"<b>Name:</b> {data.get('name') or 'N/A'}", info_style))
    story.append(Paragraph(f"<b>Address:</b> {data.get('address') or 'N/A'}", info_style))
    story.append(Paragraph(f"<b>Code:</b> {data.get('code') or 'N/A'}", info_style))
    story.append(Spacer(1, 25))
    
    # Body Text Section
    story.append(Paragraph("<b>Main Content:</b>", styles['Heading2']))
    story.append(Spacer(1, 10))
    
    body_text = data.get('body_text') or 'No body text extracted.'
    
    # Replace standard newlines with HTML breaks for ReportLab Paragraph compatibility
    body_html = str(body_text).replace('\n', '<br/>')
    
    body_style = ParagraphStyle(
        name='BodyStyle',
        parent=styles['Normal'],
        fontSize=10,
        leading=14
    )
    
    story.append(Paragraph(body_html, body_style))
    
    doc.build(story)
    
    return True
