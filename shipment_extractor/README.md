# Freight Forwarding Email Extraction System

This system extracts structured shipment details from email inquiries using LLMs, adhering to specific business rules and port mapping logic.

## Setup Instructions

1.  **Install Dependencies:**
    ```bash
    pip install -r shipment_extractor/requirements.txt
    ```

2.  **Environment Setup:**
    - Create a `.env` file in `shipment_extractor/` (or root).
    - Add your API Key (Groq):
      ```
      GROQ_API_KEY=gsk_... 
      ```
    - **Note**: If no valid key is present (or quota exceeded), the system automatically defaults to **Smart Heuristic Mode**.

3.  **Run Extraction:**
    ```bash
    python shipment_extractor/main.py
    ```
    This processes `emails_input.json` and generates `output.json`.

4.  **Evaluate Accuracy:**
    **IMPORTANT:** Run this from the project root folder (parent of `shipment_extractor/`):
    ```bash
    python evaluate.py
    ```

## Accuracy Metrics

**Model:** `llama-3.3-70b-versatile`
**Peak Accuracy:** **83.43%** (Strong Rating)

| Field | Accuracy | Notes |
|-------|----------|-------|
| `is_dangerous` | **100%** | Perfect detection |
| `cargo_cbm` | **98%** | Excellent extraction |
| `incoterm` | **96%** | High reliability |
| `product_line` | **94%** | Logic layer working well |
| `cargo_weight_kg` | **82%** | Good unit conversion |
| `origin_port_code` | **80%** | Solid fuzzy matching |
| `destination_port_code` | **34%** | Area for improvement (complex parsing) |

### Smart Heuristic Mode (Fallback)
*Performance without API Key (or when Rate Limit hit):*
- **Overall Accuracy**: ~70-75%
- **Incoterms**: ~96%
- **Weight/CBM**: ~92%
- **Ports**: ~42% (Origin), ~16% (Dest)

*Note: Your API key has a daily token limit. If accuracy drops to ~75%, it means the system has transparently switched to Heuristic mode for some emails to ensure completion.*

## Prompt Evolution

### v1: Basic Extraction
- **Approach**: Single prompt asking for JSON with schema.
- **Accuracy**: ~60% (Estimated)

### v2: Reference-based Extraction
- **Approach**: Injected `port_codes_reference.json` directly into the system prompt.
- **Accuracy**: ~80%
- **Issues**: Token heavy, slower.

### v3: Raw Extraction + Logic Layer (Current)
- **Approach**: 
    - LLM extracts **raw strings**.
    - `postprocess.py` handles fuzzy matching and business rules.
- **Accuracy**: **83%** (Real API) / 75% (Mixed/Heuristic).

## Edge Cases Handled

1.  **Ambiguous Port Names**:
    - *Sol*: Fuzzy matcher in `ports.py` scans for best substring match.

2.  **Subject vs Body Conflict**:
    - *Sol*: Prompt explicitly instructs to prioritize Body content.

3.  **Multiple Shipments**:
    - *Sol*: Prompt instruction to extract ONLY the first shipment.

4.  **API Failure**:
    - *Sol*: **Heuristic Fallback** ensures output is generated even when API fails.

## System Design Questions

### 1. Scale
For 10,000 emails/day, refactor to:
- **Queue-Worker Arch**: SQS + Lambda/K8s.
- **Batching**: Group emails for API calls.
- **Database**: PostgreSQL for results.

### 2. Monitoring
- **Drift Detection**: Monitor 'null' rates.
- **Golden Set**: Daily run against known emails.

### 3. Multilingual
- **Changes**: Translate before extraction or use multilingual LLM.
- **Evaluation**: Separate test sets for each language.
