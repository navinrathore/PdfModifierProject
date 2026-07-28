try:
    import docx
except ImportError:
    pass

def create_mock_docx(filepath: str):
    """Generates a sample DOCX file with tables for testing purposes."""

    doc = docx.Document()
    doc.add_heading('Monthly Roll Report', 0)
    doc.add_paragraph('Report Date: October 2023')
    
    doc.add_heading('Main List', level=1)
    table = doc.add_table(rows=4, cols=3)
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Name'
    hdr_cells[1].text = 'ID'
    hdr_cells[2].text = 'Role'
    
    data = [("Alice", "101", "Manager"), ("Bob", "102", "Developer"), ("Charlie", "103", "Analyst")]
    for i, row in enumerate(data):
        cells = table.rows[i+1].cells
        cells[0].text = row[0]
        cells[1].text = row[1]
        cells[2].text = row[2]
        
    doc.add_heading('Wait List', level=1)
    wtable = doc.add_table(rows=3, cols=3)
    hdr_cells = wtable.rows[0].cells
    hdr_cells[0].text = 'Name'
    hdr_cells[1].text = 'ID'
    hdr_cells[2].text = 'Role'
    
    wdata = [("David", "104", "Intern"), ("Eve", "105", "Designer")]
    for i, row in enumerate(wdata):
        cells = wtable.rows[i+1].cells
        cells[0].text = row[0]
        cells[1].text = row[1]
        cells[2].text = row[2]
        
    doc.save(filepath)

def create_mock_pdf(filepath: str):
    """Generates a sample PDF file with text-based tables for testing purposes."""

    from reportlab.pdfgen import canvas
    c = canvas.Canvas(filepath)
    c.drawString(100, 750, "Report Date: October 2023")
    c.drawString(100, 710, "Main List:")
    c.drawString(100, 690, "Alice | 101 | Manager")
    c.drawString(100, 670, "Bob   | 102 | Developer")
    c.drawString(100, 650, "Charlie| 103 | Analyst")
    c.drawString(100, 610, "Wait List:")
    c.drawString(100, 590, "David | 104 | Intern")
    c.drawString(100, 570, "Eve   | 105 | Designer")
    c.save()
