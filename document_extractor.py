import os
import re

try:
    import pdfplumber
except ImportError:
    print("pdfplumber not installed. Run 'pip install pdfplumber'")

try:
    import docx
except ImportError:
    pass

def extract_hybrid_data(file_path: str) -> dict:
    """
    Extracts tabular data exactly as it appears natively in the document.
    Also extracts the raw document text so the LLM can parse dates seamlessly later!
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Document not found at {file_path}")
        
    _, ext = os.path.splitext(file_path.lower())
    
    if ext == ".pdf":
        return _extract_structured_from_pdf(file_path)
    elif ext in [".docx", ".doc"]:
        return _extract_structured_from_docx(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")

def _extract_structured_from_pdf(pdf_path: str) -> dict:
    """
    Extracts tabular data and raw text from a PDF file using pdfplumber.
    Returns a dictionary containing main_list, wait_list, and raw_text.
    """

    data = {"main_list": [], "wait_list": [], "raw_text": ""}
    
    with pdfplumber.open(pdf_path) as pdf:
        all_text = ""
        all_tables = []
        
        for page in pdf.pages:
            all_text += page.extract_text() + "\n"
            tables = page.extract_tables()
            all_tables.extend(tables)
            
    data["raw_text"] = all_text.strip()
            
    # Map Tables directly into Array of Dictionaries securely
    for i, table in enumerate(all_tables):
        if not table or len(table) < 2: continue
        
        headers = [str(h).strip().replace('\n', ' ') if h else f"Col{j}" for j, h in enumerate(table[0])]
        
        parsed_table = []
        for row in table[1:]:
            row_dict = {}
            for j, cell in enumerate(row):
                key = headers[j] if j < len(headers) else f"Col{j}"
                row_dict[key] = str(cell).strip().replace('\n', ' ') if cell else ""
                
            if any(row_dict.values()):
                parsed_table.append(row_dict)
                
        # Assignment logic 
        if i == 0:
            data["main_list"] = parsed_table
        elif i == 1:
            data["wait_list"] = parsed_table
            
    return data

def _extract_structured_from_docx(docx_path: str) -> dict:
    """
    Extracts tabular data and raw text from a DOCX file using python-docx.
    Returns a dictionary containing main_list, wait_list, and raw_text.
    """

    doc = docx.Document(docx_path)
    data = {"main_list": [], "wait_list": [], "raw_text": ""}
    
    all_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
    data["raw_text"] = all_text.strip()

    # Map Word Tables natively securely
    for i, table in enumerate(doc.tables):
        if len(table.rows) < 2: continue
        
        headers = [cell.text.strip().replace('\n', ' ') for cell in table.rows[0].cells]
        
        parsed_table = []
        for row in table.rows[1:]:
            row_dict = {}
            for j, cell in enumerate(row.cells):
                key = headers[j] if j < len(headers) else f"Col{j}"
                row_dict[key] = cell.text.strip().replace('\n', ' ')
            if any(row_dict.values()):
                parsed_table.append(row_dict)
                
        if i == 0:
            data["main_list"] = parsed_table
        elif i == 1:
            data["wait_list"] = parsed_table
            
    return data
