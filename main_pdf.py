import os
import sys

# Add LocalModelsProject so llm_processor can find its HuggingFace client
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'LocalModelsProject'))

from pdf_extractor import extract_text_from_pdf
from llm_processor import process_text_with_llm
from pdf_generator import generate_modified_pdf

def create_sample_pdf(filepath: str):
    """Creates a dummy PDF to test the pipeline if none exists."""
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(filepath)
    c.drawString(100, 750, "CONFIDENTIAL DOCUMENT")
    c.drawString(100, 710, "Date: October 25, 2023")
    c.drawString(100, 690, "Name: Jane Doe")
    c.drawString(100, 670, "Address: 555 Innovation Drive, AI Town, CA 90210")
    c.drawString(100, 650, "Client Code: XJ-900")
    c.drawString(100, 610, "This is the primary body of the document. Here we state that Jane Doe")
    c.drawString(100, 595, "is officially registered within the system under the code above. She")
    c.drawString(100, 580, "has actively participated in the local models alignment initiative.")
    c.save()

def main():
    input_pdf = "sample_input.pdf"
    output_pdf = "modified_output.pdf"
    
    print("\n================================================")
    print("      PDF Auto-Parser & Modifier Pipeline       ")
    print("================================================")
    
    # 1. Create a dummy PDF if it doesn't exist
    if not os.path.exists(input_pdf):
        print(f"[*] Creating a sample PDF '{input_pdf}' for testing...")
        create_sample_pdf(input_pdf)
        
    # 2. Extract Text
    print(f"\n[*] 1. Extracting text from '{input_pdf}'...")
    raw_text = extract_text_from_pdf(input_pdf)
    print("\n--- Extracted Text ---")
    print(raw_text.strip()[:300] + "\n...")
    print("----------------------")
    
    # 3. Process with LLM
    print("\n[*] 2. Passing text to Hugging Face LLM for JSON extraction...")
    
    try:
        extracted_data = process_text_with_llm(raw_text)
    except Exception as e:
        print(f"\n[!] LLM processing failed: {e}")
        print("[!] Have you set your Hugging Face API key? (export HF_TOKEN='your_token')")
        return

    print("\n--- LLM Extracted JSON ---")
    import json
    print(json.dumps(extracted_data, indent=2))
    print("--------------------------")

    if not extracted_data:
        print("[!] Failed to extract valid data from the LLM.")
        return

    # Programmatic Modification Example!
    # Here we manipulate the data before building the final PDF.
    print("\n[*] Applying rolling modifications to extracted data...")
    if "date" in extracted_data and extracted_data["date"]:
        extracted_data["date"] = extracted_data["date"] + " (Processed & Updated)"
    if "name" in extracted_data and extracted_data["name"]:
        extracted_data["name"] = extracted_data["name"] + " (Verified)"
        
    # 4. Generate New PDF
    print(f"\n[*] 3. Generating new formatted PDF to '{output_pdf}'...")
    generate_modified_pdf(extracted_data, output_pdf)
    print(f"\n[+] Pipeline Complete! Check '{output_pdf}' to see the result.")

if __name__ == "__main__":
    main()
