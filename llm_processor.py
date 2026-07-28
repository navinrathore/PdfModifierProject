import sys
import json
import re
import os
from pydantic import BaseModel, Field
from typing import List, Dict, Optional



sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'LocalModelsProject'))
try:
    from hf_api_client import HuggingFaceAPIClient
except ImportError:
    print("Warning: LocalModelsProject missing.")

class RemarkInstruction(BaseModel):
    """Sub-model for specific flat remarks."""
    flat_no: str
    remark_text: str

class FlatAddition(BaseModel):
    """Sub-model for adding new flats to the waitlist."""
    flat_no: str
    name: Optional[str] = "New Applicant"
    car_make: Optional[str] = ""



class AdminInstruction(BaseModel):
    """Pydantic Schema defining the robust programmatic bounds of human intent."""
    roll_count: int = Field(default=2)

    withdrawals: List[str] = Field(default_factory=list)
    additions: List[FlatAddition] = Field(default_factory=list)
    skip_slots: List[str] = Field(default_factory=list)
    custom_remarks: List[RemarkInstruction] = Field(default_factory=list)
    unsupported_requests: List[str] = Field(default_factory=list) # Added this field
    mandated_allocations: Dict[str, str] = Field(default_factory=dict) # e.g., mapping flat_no (string) -> slot (string)


def parse_admin_instructions_with_llm(instruction_text: str, model_name: str = "meta-llama/Meta-Llama-3-8B-Instruct") -> AdminInstruction:
    """Translates free-text natural language requests into rigorous Pydantic Class objects implicitly."""
    if not instruction_text.strip():
        # Standard default pipeline bypass
        return AdminInstruction()
        
    client = HuggingFaceAPIClient(model_name=model_name)
    
    prompt = f"""
You are an expert NLP parameter extractor controlling a python application.
You must read the user's natural language instruction and output a JSON object EXACTLY matching this physical structure:
{{
    "roll_count": integer (number of slots/people to rotate or rotate through, default is 2 if unspecified),

    "withdrawals": list of strings (only the exact flat numbers that withdrew/cancelled/dropped out, default []),
    "additions": list of objects like [{{"flat_no": string, "name": string, "car_make": string}}] (new applicants for waitlist, default []),
    "skip_slots": list of strings (parking slots that are generally out-of-order/skipped, default []),
    "custom_remarks": list of objects exactly like [{{"flat_no": string, "remark_text": string}}] (specific notes to add to a flat),
    "unsupported_requests": list of strings (any user requests that DO NOT fit into the above fields, e.g. booking rooms, organizing meetings, etc.),
    "mandated_allocations": object exactly like {{"flat_no": "slot_char"}} (default {{}})
}}


User Instruction:
---
{instruction_text}
---

Return ONLY the valid raw JSON object matching the types requested above. Do not wrap in markdown or talk.
"""
    
    response = client.generate(prompt, max_tokens=1500, temperature=0.1)
    
    try:
        json_match = re.search(r'```(?:json)?\s*(.*?)\s*```', response, re.DOTALL)
        if json_match:
            response = json_match.group(1)
            
        json_data = json.loads(response.strip())
        
        # Pydantic explicitly guarantees data shape safety at runtime
        return AdminInstruction(**json_data)
        
    except Exception as e:
        print(f"Failed to safely parse NLP Intent: {e}")
        return AdminInstruction() # Defaults everything cleanly if LLM hallucinated

def extract_metadata_with_llm(text: str, model_name: str = "meta-llama/Meta-Llama-3-8B-Instruct") -> dict:
    """
    Passes the raw text to Hugging Face to extract purely unstructured contextual components like Date and Context.
    """
    client = HuggingFaceAPIClient(model_name=model_name)
    
    prompt = f"""
You are an expert data extraction assistant. I will provide you with the raw text from a document.
Your absolute only task is to extract contextual metadata and output it ONLY as a valid JSON object. 

Extract these exact keys:
- "current_date": The main report date or month mentioned in the document (string).
- "other_details": The exact text of any generic comments, rules, or general instructions present outside the rosters that should be preserved. (If none, return null)


Document Text:
---
{text}
---

Return ONLY valid JSON starting with {{ and ending with }}. Do not include markdown blocks.
"""
    
    response = client.generate(prompt, max_tokens=1500, temperature=0.1)
    
    try:
        json_match = re.search(r'```(?:json)?\s*(.*?)\s*```', response, re.DOTALL)
        if json_match:
            response = json_match.group(1)
            
        return json.loads(response.strip())
        
    except json.JSONDecodeError as e:
        print(f"Failed to decode Metadata LLM response into JSON: {e}")
        return {}
