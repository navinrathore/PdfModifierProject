import os
import sys
from dotenv import load_dotenv
load_dotenv()

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'LocalModelsProject'))

from rollover_logic import roll_lists
from document_generator import generate_document
from typing import List, Dict
from utils import create_mock_docx, create_mock_pdf
from state_manager import load_system_state, save_system_state

def main():
    """
    Main orchestration function for the AI Agent Document Pipeline.
    Handles the end-to-end flow: loading/extracting data, interacting with the user via NLP,
    applying logic transformation (rolling), and generating the final output document.
    """

    print("================================================")
    print("    AI Agent Document Pipeline (Interactive)    ")
    print("================================================")
    
    input_file = "PARKING CIRCULAR_MAR.2026.docx"
    _, ext = os.path.splitext(input_file)
    output_file = f"modified_output{ext}" 
    
    if not os.path.exists(input_file):
        print(f"[*] Creating a mock '{input_file}' to test the pipeline...")
        if ext == ".docx": create_mock_docx(input_file)
        else: create_mock_pdf(input_file)
        
    # Check for existing persistent state to maintain continuity across months
    previous_state = load_system_state()
    use_persistent = False
    
    if previous_state and previous_state.get("main_list") and len(previous_state["main_list"]) > 0:
        # Ask user if they want to build upon the previously saved state
        ans = input(f"\n[?] Found existing historical state from {previous_state.get('current_date', 'Previous Month')}. Use arrays from database? (y/n default=n): ")

        if ans.strip().lower() == 'y':
            use_persistent = True
            
    if use_persistent:
        print("\n[*] 1. Loading active tables directly from persistent JSON cluster database...")
        extracted_data = previous_state
    else:
        print(f"\n[*] 1. Extracting structured tables natively from '{input_file}'...")
        try:
            from document_extractor import extract_hybrid_data
            data_payload = extract_hybrid_data(input_file)
        except Exception as e:
            print(f"\n[!] Extraction failed: {e}")
            return
            
        print("\n[*] 2. Hugging Face LLM extracting unstructured Date and Summary contexts...")
        try:
            from llm_processor import extract_metadata_with_llm
            llm_metadata = extract_metadata_with_llm(data_payload["raw_text"])
        except Exception as e:
            print(f"\n[!] LLM metadata extraction failed: {e}")
            return
            
        extracted_data = {
            "main_list": data_payload["main_list"],
            "wait_list": data_payload["wait_list"],
            "current_date": llm_metadata.get("current_date", ""),
            "other_details": llm_metadata.get("other_details", "")
        }

    valid_main = len(extracted_data.get('main_list', []))
    valid_wait = len(extracted_data.get('wait_list', []))
    print(f"\n[+] Active Data Summary: [{valid_main}] Main Flats | [{valid_wait}] Waitlist Flats.")
    
    if extracted_data.get("other_details"):
        details_snippet = extracted_data["other_details"][:200] + "..." if len(extracted_data["other_details"]) > 200 else extracted_data["other_details"]
        print(f"[*] Extracted Generic Comments: \"{details_snippet}\"")

    
    # NLP INTERFACE
    print("\n-----------------------------------------------------------")
    print("🤖 Agent Online: Awaiting administrative instruction string:")
    print(" Example: 'Rotate 3 slots this month. Flat 12 withdrew request. Assign flat 40 to slot C.'")
    print(" (Or press Enter to blindly run default 1 roll rotation without NLP)")
    user_nlp = input("> ")
    
    if user_nlp.strip():
        # User provided specific instructions (e.g., "Rotate 2, Flat 12 withdrew")
        print("\n[*] Processing Intent Instruction via Pydantic Data Engine...")
        from llm_processor import parse_admin_instructions_with_llm
        instruction = parse_admin_instructions_with_llm(user_nlp)
        add_summary = [f"{a.flat_no} ({a.name})" for a in instruction.additions]
        print(f"[*] Validated Action: N={instruction.roll_count} | Withdrawals: {instruction.withdrawals} | Additions: {add_summary} | Mandated: {instruction.mandated_allocations}")

    else:
        # Default behavior if no specific instructions are given
        from llm_processor import AdminInstruction
        print("\n[*] Admin bypassed NLP instruction. Defaulting Pydantic Route (N=2).")
        instruction = AdminInstruction(roll_count=2)



    print("\n[*] 3. Applying Core AI Rolling Rules heavily against Target State Database limits...")
    rolled_data, report = roll_lists(extracted_data, instruction)
    
    if report.get("unsupported_requests"):
        print("\n[UNSUPPORTED REQUESTS (Out of Scope)]")
        for req in report["unsupported_requests"]:
            print(f"  - Ignored: \"{req}\"")

    print("\n" + "="*50)
    print("           FINAL OPERATION SUMMARY           ")
    print("="*50)
    print(f"[*] Rotations performed: {report['rotations']}")
    
    for category in ["withdrawals", "additions", "mandated", "remarks"]:
        success = report.get(category, {}).get("success", [])
        failure = report.get(category, {}).get("failure", [])

        
        if success or failure:
            print(f"\n[{category.upper()}]")
            if success:
                print(f"  - Fulfilled: {', '.join(success)}")
            if failure:
                print(f"  - UNFULFILLABLE: {', '.join(failure)} (Target not found or invalid)")
    print("="*50)

    print("\n[*] 4. Auditing Operations permanently into storage nodes...")
    save_system_state(rolled_data)
    
    print(f"\n[*] 5. Reconstructing '{ext.upper()}' document with updated logical maps -> '{output_file}'...")
    generate_document(rolled_data, output_file)
    
    print(f"\n[+] AI Architect Pipeline Successfully Passed Logic Gates! '{output_file}' generated safely.")


if __name__ == "__main__":
    main()
