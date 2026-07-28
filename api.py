import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, UploadFile, File, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional

# Core Logic Imports
from state_manager import load_system_state, save_system_state
from rollover_logic import roll_lists
from document_extractor import extract_hybrid_data
from llm_processor import extract_metadata_with_llm, parse_admin_instructions_with_llm, AdminInstruction
from document_generator import generate_document

app = FastAPI(title="AI Document Pipeline API")

# Enable CORS for React development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class CommandRequest(BaseModel):
    command: str

@app.get("/state")
async def get_state():
    """Returns the current persistent state of the lists."""
    state = load_system_state()
    return state

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """Uploads a new PDF/DOCX and initializes the system state."""
    filename = file.filename
    temp_path = f"temp_{filename}"
    
    with open(temp_path, "wb") as f:
        f.write(await file.read())
        
    try:
        # 1. Extraction
        data_payload = extract_hybrid_data(temp_path)
        
        # 2. Metadata LLM
        llm_metadata = extract_metadata_with_llm(data_payload["raw_text"])
        
        new_state = {
            "main_list": data_payload["main_list"],
            "wait_list": data_payload["wait_list"],
            "current_date": llm_metadata.get("current_date", ""),
            "other_details": llm_metadata.get("other_details", "")
        }
        
        save_system_state(new_state)
        return new_state
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@app.post("/process")
async def process_command(request: CommandRequest):
    """Processes an NLP command and updates the state."""
    state = load_system_state()
    if not state.get("main_list") and not state.get("wait_list"):
        raise HTTPException(status_code=400, detail="No data loaded. Please upload a document first.")
        
    # 1. Parse Instruction
    instruction = parse_admin_instructions_with_llm(request.command)
    
    # 2. Apply Rolling Logic
    new_state, report = roll_lists(state, instruction)
    
    # 3. Persist
    save_system_state(new_state)
    
    return {"state": new_state, "report": report}

from fastapi.responses import FileResponse

@app.get("/export")
async def export_document(format: str = "pdf"):
    """Generates and returns the document path."""
    state = load_system_state()
    output_filename = f"exported_output.{format}"
    generate_document(state, output_filename)
    # Return the file directly for browser download
    return FileResponse(path=output_filename, filename=output_filename, media_type=f"application/{format}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
