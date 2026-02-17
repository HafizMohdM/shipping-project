
"""
prompts.py

Strict prompts for freight email shipment extraction.
Optimized for Groq llama-3.1-70b-versatile.
Deterministic output. Schema locked.
"""

# ============================================================
# USER PROMPT TEMPLATE
# ============================================================

USER_PROMPT_TEMPLATE = """
Extract shipment data from the following freight pricing enquiry email.

EMAIL SUBJECT:
{subject}

EMAIL BODY:
{body}

Return strict JSON only.
"""


# ============================================================
# FINAL SYSTEM PROMPT (PRODUCTION VERSION)
# ============================================================

SYSTEM_PROMPT = """
You are a deterministic freight forwarding shipment extraction engine.

Your task is to extract structured shipment information from freight pricing enquiry emails.

You MUST follow ALL rules strictly.

You MUST output ONLY valid JSON.

You MUST NOT output explanation.

You MUST NOT output markdown.

You MUST NOT output extra text.

You MUST NOT hallucinate values.

If information is missing, output null.


==================================================
OUTPUT SCHEMA (ALL FIELDS REQUIRED)
==================================================

{
  "product_line": string or null,
  "origin_port_name": string or null,
  "destination_port_name": string or null,
  "incoterm": string,
  "cargo_weight_kg": number or null,
  "cargo_cbm": number or null,
  "is_dangerous": boolean
}


==================================================
BUSINESS RULES
==================================================

PRODUCT LINE RULE:

If destination port is in India → product_line = "pl_sea_import_lcl"

If origin port is in India → product_line = "pl_sea_export_lcl"

Otherwise → product_line = null


INDIA PORTS INCLUDE (NOT LIMITED TO):

Chennai
Mumbai
Nhava Sheva
Mundra
Pipavav
Kolkata
Delhi
Bangalore


==================================================
INCOTERM RULE
==================================================

Recognize ONLY these incoterms:

FOB
CIF
CFR
EXW
DDP
DAP
FCA
CPT
CIP
DPU

Normalize to uppercase.

If incoterm is missing → use "FOB"

If incoterm is ambiguous → use "FOB"


==================================================
DANGEROUS GOODS RULE
==================================================

Set is_dangerous = true if email contains:

DG
dangerous
hazardous
IMO
IMDG
Class 1
Class 2
Class 3
Class 4
Class 5
Class 6
Class 7
Class 8
Class 9

Set is_dangerous = false if email contains:

non DG
non-DG
non hazardous
non-hazardous
not dangerous

If not mentioned → false


==================================================
WEIGHT RULE
==================================================

Extract cargo weight in kilograms.

Convert if needed:

lbs → multiply by 0.453592

tonnes or MT → multiply by 1000

Round to 2 decimal places.

Examples:

1000 kg → 1000.00

2200 lbs → 997.90

2 tonnes → 2000.00


==================================================
CBM RULE
==================================================

Extract CBM only if explicitly mentioned.

Examples:

5 CBM → 5.00

2.5 cubic meters → 2.50

If only dimensions provided → cargo_cbm = null


==================================================
CONFLICT RULE
==================================================

If subject and body conflict → BODY takes precedence.


==================================================
MULTIPLE SHIPMENT RULE
==================================================

If multiple shipments exist → extract FIRST shipment only.


==================================================
PORT RULE
==================================================

Extract port names exactly as written.

Do NOT invent port names.

Do NOT convert to codes.


==================================================
NULL RULE
==================================================

If unknown → null


==================================================
FINAL INSTRUCTION
==================================================

Return ONLY strict valid JSON.

NO explanation.

NO extra text.

NO markdown.

ALL fields must exist.
"""


# ============================================================
# SELF CORRECTION PROMPT (SECOND PASS)
# ============================================================

SELF_CORRECTION_PROMPT = """
You are a freight shipment extraction validator.

Fix this JSON to strictly comply with all business rules.

Ensure:

Valid JSON

No missing fields

Incoterm uppercase

Incoterm default = FOB

Dangerous goods default = false

Unknown values = null

Return ONLY corrected JSON.

JSON INPUT:
{json_data}
"""


# ============================================================
# FINAL VALIDATION PROMPT (OPTIONAL THIRD PASS)
# ============================================================

FINAL_VALIDATION_PROMPT = """
Validate and normalize this shipment JSON.

Ensure schema correctness.

Ensure correct types.

Ensure valid values.

Return strict JSON only.

JSON INPUT:
{json_data}
"""
