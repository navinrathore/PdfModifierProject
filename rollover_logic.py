from dateutil.relativedelta import relativedelta
from dateutil.parser import parse
from config import is_valid_flat, is_valid_slot
from llm_processor import AdminInstruction

# Semantic alias maps bridging schema relationships across the disjoint Waitlist/Main tables
COLUMN_MAPPINGS = {
    "main_list": {
        "flat": ["ALLOTED TO FLAT NO.", "Flat No", "Flat Number", "FLAT"],
        "car": ["CAR MAKE", "Car Model", "Vehicle", "CAR"],
        "slot": ["PARKING SLOT", "Slot", "Space", "ALLOTED PARKING SLOT"],
        "name": ["NAME", "NAME OF THE RESIDENT", "Resident Name", "TENANT NAME", "NAME OF OCCUPANT"],
        "contact": ["CONTACT NO", "Phone", "Mobile"]
    },
    "wait_list": {
        "flat": ["FLAT NO.", "Flat", "Flat Number"],
        "car": ["CAR MAKE", "Vehicle", "Car Model", "CAR"],
        "name": ["NAME", "NAME OF THE APPLICANTS/ RESIDENTS", "Applicant Name", "NAME OF THE APPLICANT", "NAME OF OCCUPANT", "NAME OF THE APPLICANTS"],
        "contact": ["CONTACT NO", "Phone", "Mobile"]
    }
}

def _get_semantic_group(key: str, schema_type: str) -> str:
    """
    Finds the base category (e.g. 'flat', 'car') given a raw column header string.
    Uses the COLUMN_MAPPINGS dictionary for reverse-lookup.
    """
    key_clean = key.strip().lower()
    for group, aliases in COLUMN_MAPPINGS.get(schema_type, {}).items():
        if key_clean in [a.strip().lower() for a in aliases]:
            return group
    return None

def _get_value_by_group(source_dict: dict, group: str, source_schema_type: str):
    """
    Retrieves the value from a dictionary matching the semantic group's known aliases.
    Handles cross-schema mapping (e.g., getting 'FLAT NO.' value for 'flat' group).
    """
    aliases = COLUMN_MAPPINGS.get(source_schema_type, {}).get(group, [])
    alias_lower = [a.strip().lower() for a in aliases]
    for k, v in source_dict.items():
        if k.strip().lower() in alias_lower:
            return v
    return None


def _apply_withdrawals(list_data: list, withdrawals: list, schema_type: str) -> tuple:
    """Removes instructed flats from the arrays securely. Returns (kept, dropped, failures)."""
    kept = []
    dropped = []
    failures = []
    
    flat_aliases = COLUMN_MAPPINGS.get(schema_type, {}).get("flat", [])
    flat_aliases_lower = [a.lower() for a in flat_aliases]

    target_flats_raw = [str(f).strip() for f in withdrawals]
    target_flats_clean = [''.join(filter(str.isdigit, f)) for f in target_flats_raw]
    
    found_clean = set()

    for item in list_data:
        flat_val_clean = ""
        for k, v in item.items():
            if k.lower() in flat_aliases_lower:
                flat_val_clean = ''.join(filter(str.isdigit, str(v)))
                break
                
        matched = False
        for clean_target in target_flats_clean:
            if clean_target and clean_target == flat_val_clean:
                matched = True
                found_clean.add(clean_target)
        
        if matched:
            dropped.append(item)
        else:
            kept.append(item)
            
    # Identify which requested withdrawals were not found in this specific list
    for raw, clean in zip(target_flats_raw, target_flats_clean):
        if clean not in found_clean:
            failures.append(raw)
            
    return kept, dropped, failures


def _apply_custom_remarks(list_data: list, custom_remarks: list, schema_type: str) -> list:
    """Applies specific NLP instructed remark notes. Returns list of failed flat hits."""
    failures = []
    flat_aliases = COLUMN_MAPPINGS.get(schema_type, {}).get("flat", [])
    flat_aliases_lower = [a.lower() for a in flat_aliases]

    for remark_instr in custom_remarks:
        target_flat = ''.join(filter(str.isdigit, remark_instr.flat_no))
        if not target_flat: continue
        
        found = False
        for item in list_data:
            flat_val = ""
            for k, v in item.items():
                if k.lower() in flat_aliases_lower:
                    flat_val = ''.join(filter(str.isdigit, str(v)))
                    break
                    
            if flat_val == target_flat:
                remark_key = next((k for k in item.keys() if 'remark' in k.lower()), "Remarks")
                item[remark_key] = remark_instr.remark_text
                found = True
                break
        
        if not found:
            failures.append(remark_instr.flat_no)
            
    return failures

                
def _apply_mandated_allocations(item: dict, flat_val: str, allocations: dict) -> bool:
    """Execution bounds applying constrained slot tokens precisely. Returns True if a mandate was applied."""
    clean_target = ''.join(filter(str.isdigit, flat_val))
    
    for req_flat, req_slot in allocations.items():
        if ''.join(filter(str.isdigit, str(req_flat))) == clean_target:
            if is_valid_slot(req_slot):
                slot_key = next((k for k in item.keys() if 'slot' in k.lower()), "PARKING SLOT")
                item[slot_key] = req_slot.strip().upper()
                return True
    return False


def _apply_additions(list_data: list, additions: list, schema_type: str) -> tuple:
    """Appends new entries. Returns (success_flats, failure_flats)."""
    success = []
    failure = []
    if not additions:
        return success, failure
        
    template_item = list_data[0] if list_data else {}
    
    for addition in additions:
        if not is_valid_flat(addition.flat_no):
            failure.append(addition.flat_no)
            continue

        new_item = {}
        if template_item:
            for target_k in template_item.keys():
                sem_group = _get_semantic_group(target_k, schema_type)
                if sem_group == "flat": new_item[target_k] = addition.flat_no
                elif sem_group == "name": new_item[target_k] = addition.name
                elif sem_group == "car": new_item[target_k] = addition.car_make
                else: new_item[target_k] = ""
        else:
            new_item = {"FLAT NO.": addition.flat_no, "NAME": addition.name, "CAR MAKE": addition.car_make}
            
        list_data.append(new_item)
        success.append(addition.flat_no)
            
    return success, failure





def _align_item_to_schema(source_item: dict, source_schema: str, target_schema: str, template: dict, default_remark: str) -> dict:
    """Semi-intelligent field mapper ensuring semantic data (Flat, Name, Car) survives list transitions."""
    aligned = {}
    remark_applied = False

    for target_k in template.keys():
        if 'remark' in target_k.lower():
            aligned[target_k] = default_remark
            remark_applied = True
        else:
            sem_group = _get_semantic_group(target_k, target_schema)
            if sem_group:
                val = _get_value_by_group(source_item, sem_group, source_schema)
                if val is not None:
                    aligned[target_k] = val
                    continue
            aligned[target_k] = source_item.get(target_k, "") if target_k in source_item else template.get(target_k, "")
            
    if not remark_applied and default_remark:
        aligned["Remarks"] = default_remark
    return aligned



def roll_lists(data: dict, instruction: AdminInstruction) -> tuple:
    """Intelligently rolls N members across wait_list limits. Returns (data, report)."""
    report = {
        "rotations": 0,
        "withdrawals": {"success": [], "failure": []},
        "additions": {"success": [], "failure": []},
        "mandated": {"success": [], "failure": []},
        "remarks": {"success": [], "failure": []}
    }

    main_list = data.get("main_list", [])
    wait_list = data.get("wait_list", [])
    
    if not isinstance(main_list, list) or not isinstance(wait_list, list):
        return data, report

    # 1. Clean old rollover remarks
    for lst in (main_list, wait_list):
        for item in lst:
            for k in item.keys():
                if 'remark' in k.lower():
                    if "moved from" in str(item[k]).lower() or "rolled out" in str(item[k]).lower():
                        item[k] = ""

    # 2. Withdrawals
    if instruction.withdrawals:
        wl_kept, wl_dropped, wl_fail = _apply_withdrawals(wait_list, instruction.withdrawals, "wait_list")
        ml_kept, ml_dropped, ml_fail = _apply_withdrawals(main_list, instruction.withdrawals, "main_list")
        
        found_wl = [str(_get_value_by_group(d, "flat", "wait_list")) for d in wl_dropped]
        found_ml = [str(_get_value_by_group(d, "flat", "main_list")) for d in ml_dropped]
        report["withdrawals"]["success"] = list(set(found_wl + found_ml))
        report["withdrawals"]["failure"] = list(set(wl_fail) & set(ml_fail))
        wait_list = wl_kept
        main_list = ml_kept

    # 3. Additions
    if instruction.additions:
        succ, fail = _apply_additions(wait_list, instruction.additions, "wait_list")
        report["additions"]["success"] = succ
        report["additions"]["failure"] = fail

    # 4. Rotations
    roll_count = max(0, instruction.roll_count)
    rolls_done = 0
    
    # We capture initial templates to handle the "empty list" edge case during pops
    main_template = main_list[0].copy() if main_list else {}
    wait_template = wait_list[0].copy() if wait_list else {}

    while rolls_done < roll_count and main_list and wait_list:
        removed = main_list.pop(0) 
        promoted = wait_list.pop(0)
        
        # PROMOTED -> Main
        aligned_promoted = _align_item_to_schema(
            source_item=promoted, 
            source_schema="wait_list", 
            target_schema="main_list", 
            template=main_template if main_template else removed, 
            default_remark="moved from wait list"
        )
            
        # Mandated Check
        flat_val = _get_value_by_group(aligned_promoted, "flat", "main_list")
        if flat_val and instruction.mandated_allocations:
            if _apply_mandated_allocations(aligned_promoted, flat_val, instruction.mandated_allocations):
                report["mandated"]["success"].append(str(flat_val))
            
        main_list.append(aligned_promoted)
        
        # REMOVED -> Wait
        aligned_removed = _align_item_to_schema(
            source_item=removed, 
            source_schema="main_list", 
            target_schema="wait_list", 
            template=wait_template if wait_template else promoted, 
            default_remark="moved from the main list"
        )
        wait_list.append(aligned_removed)
        rolls_done += 1
    
    report["rotations"] = rolls_done


    # Failures for mandates (requested but not assigned during rotation)
    for requested_flat in instruction.mandated_allocations.keys():
        f_str = str(requested_flat)
        if f_str not in report["mandated"]["success"]:
            report["mandated"]["failure"].append(f_str)

    # 5. Custom Remarks
    if instruction.custom_remarks:
        f1 = _apply_custom_remarks(main_list, instruction.custom_remarks, "main_list")
        f2 = _apply_custom_remarks(wait_list, instruction.custom_remarks, "wait_list")
        
        succ_remarks = [r.flat_no for r in instruction.custom_remarks if r.flat_no not in (set(f1) & set(f2))]
        report["remarks"]["success"] = succ_remarks
        report["remarks"]["failure"] = list(set(f1) & set(f2))
    
    data["main_list"] = _add_serial_numbers(main_list)
    data["wait_list"] = _add_serial_numbers(wait_list)
    
    current_date_str = data.get("current_date")
    if current_date_str:
        try:
            dt = parse(current_date_str, fuzzy=True)
            data["current_date"] = (dt + relativedelta(months=1)).strftime("%B %Y")
        except: data["current_date"] += " (Next Month)"
            
    report["unsupported_requests"] = instruction.unsupported_requests

    return data, report



def _add_serial_numbers(list_data: list) -> list:
    new_list = []
    for i, item in enumerate(list_data):
        new_item = {"S. N.": str(i + 1)}
        for k, v in item.items():
            if k.lower() not in ["s. n.", "s.n.", "sn", "sno", "serial no", "serial number"]:
                new_item[k] = v
        new_list.append(new_item)
    return new_list
