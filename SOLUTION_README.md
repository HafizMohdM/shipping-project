# Freight Forwarding Email Extraction

This project is an LLM-powered system to extract structured shipment details from freight forwarding emails.
It uses the Groq API (Llama 3) to process emails and extract fields like product line, ports, incoterms, and cargo details.

## Setup Instructions

1.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Environment Setup:**
    - Create a `.env` file in the root directory.
    - Add your Groq API Key:
      ```
      GROQ_API_KEY=gsk_...
      ```

3.  **Run Extraction:**
    ```bash
    python extract.py
    ```
    This will process `emails_input.json` and generate `output.json`.

4.  **Evaluate Accuracy:**
    ```bash
    python evaluate.py
    ```
    This will compare the output against `ground_truth.json` and print accuracy metrics.

## Prompt Evolution

### v1: Basic Extraction
- **Approach**: Simple system prompt asking for JSON output.
- **Issues**:
    - Port codes were often hallucinated or just city names.
    - Incoterms missing default "FOB".
    - Product line logic was not applied.

### v2: Reference-Based Extraction (Current)
- **Approach**: Added `port_codes_reference.json` content to the context.
- **Improvements**:
    - Better UN/LOCODE matching.
    - Added instructions for India-based Product Line logic.
    - Added Dangerous Goods keyword detection.

## Project Structure
- `extract.py`: Main script for processing emails.
- `evaluate.py`: Script for calculating accuracy metrics.
- `schemas.py`: Pydantic models for data validation.
- `prompts.py`: Storage for different prompt versions.
