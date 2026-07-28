import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

try:
    import docx
except ImportError:
    pass

def generate_document(data: dict, output_path: str):
    """Dynamically generates either a PDF or DOCX file with injected Table Data."""
    _, ext = os.path.splitext(output_path.lower())
    if ext == ".pdf":
        _generate_pdf(data, output_path)
    elif ext in [".docx", ".doc"]:
        _generate_docx(data, output_path)
    else:
        raise ValueError("Output must be .pdf or .docx")

def _generate_docx(data: dict, output_path: str):
    """
    Internal helper to generate a DOCX document using python-docx.
    Maps extracted state data into Word-native tables and paragraphs.
    """

    doc = docx.Document()
    
    doc.add_heading('Monthly Rolled Document', 0)
    p = doc.add_paragraph()
    p.add_run(f"Report Date: {data.get('current_date', 'N/A')}").bold = True
    
    doc.add_heading('Main List', level=1)
    _add_docx_table(doc, data.get('main_list', []))

    doc.add_heading('Wait List', level=1)
    _add_docx_table(doc, data.get('wait_list', []))
    
    if data.get("other_details"):
        doc.add_paragraph(data.get("other_details"))
        
    doc.save(output_path)

def _add_docx_table(doc, list_data):
    """
    Dynamically builds a Word table from a list of dictionaries.
    Uses dictionary keys as column headers.
    """

    if not list_data:
        doc.add_paragraph("No entries.")
        return
        
    keys = list(list_data[0].keys())
    table = doc.add_table(rows=1, cols=len(keys))
    table.style = 'Table Grid'
    
    hdr_cells = table.rows[0].cells
    for i, key in enumerate(keys):
        hdr_cells[i].text = str(key).replace("_", " ").title()
        
    for item in list_data:
        row_cells = table.add_row().cells
        for i, key in enumerate(keys):
            row_cells[i].text = str(item.get(key, ""))
            
def _generate_pdf(data: dict, output_path: str):
    """
    Internal helper to generate a PDF document using ReportLab.
    Constructs a flowble story with tables and styles.
    """

    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    story.append(Paragraph("Monthly Rolled Document", styles['Title']))
    story.append(Paragraph(f"<b>Report Date:</b> {data.get('current_date', 'N/A')}", styles['Normal']))
    story.append(Spacer(1, 15))
    
    story.append(Paragraph("<b>Main List</b>", styles['Heading2']))
    story.append(_build_pdf_table(data.get('main_list', [])))
    story.append(Spacer(1, 15))
    
    story.append(Paragraph("<b>Wait List</b>", styles['Heading2']))
    story.append(_build_pdf_table(data.get('wait_list', [])))
    story.append(Spacer(1, 15))
    
    if data.get("other_details"):
        story.append(Paragraph(data.get("other_details"), styles['Normal']))
        
    doc.build(story)

def _build_pdf_table(list_data):
    """
    Constructs a ReportLab Table component from a list of dictionaries.
    Applies custom styling (headers, zebra-striping, grid).
    """

    styles = getSampleStyleSheet()
    if not list_data or not isinstance(list_data, list):
        return Paragraph("No entries available.", styles['Normal'])
        
    keys = list(list_data[0].keys())
    # Keep standard reportlab wrapper for paragraph scaling
    table_data = [[Paragraph(k.replace("_", " ").title(), styles['Normal']) for k in keys]]
    
    for item in list_data:
        row = [Paragraph(str(item.get(k, "")), styles['Normal']) for k in keys]
        table_data.append(row)
        
    t = Table(table_data)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4a4a4a")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor("#f5f5f5")),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    return t
