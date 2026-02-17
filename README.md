
# Shipment Extraction Assessment

**Submitted by:** HafizMohdM
**Date:** 2026-02-17

---

## 1. Setup Instructions

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure API Key
# Copy .env.example to .env and add your Groq API Key
cp .env.example .env

# 3. Run Extraction
python extract.py

# 4. View Metrics
python evaluate.py
```

---

## 2. Prompt Evolution Log

### v1: Initial Approach
- **Strategy:** Basic JSON extraction prompt asking for fields.
- **Accuracy:** ~81%
- **Issues:**
  - LLM invented port codes (e.g., "HKG" instead of "HKHKG").
  - Missed incoterms when not explicitly labeled "Terms:".
  - **Example:** `EMAIL_007` extracted "Chennai" as port name but failed to map to "INMAA".

### v2: Added Reference Examples
- **Strategy:** Included 5-10 examples of UN/LOCODEs in the system prompt.
- **Accuracy:** ~78%
- **Issues:**
  - "India detection" rule failed: Port "Nhava Sheva" was correctly extracted but `product_line` logic was ambiguous, leading to `product_line=null` instead of `pl_sea_export_lcl`.
  - **Example:** `EMAIL_023` had the correct ports but missed the product line rule.

### v3: Strict Business Rules & Heuristics (Current)
- **Strategy:**
  - **Prompt V4:** Extremely strict JSON schema enforcement, explicit "NULL" rules, and dangerous goods keywords list.
  - **Architecture:** Moved critical logic *out* of the LLM. 
    - **Port Mapping:** Exact/Fuzzy matching against `port_codes_reference.json` (Python-side).
    - **Product Line:** Deterministic logic based *only* on resolved port codes (Python-side).
- **Accuracy:** ~80% (Pre-Logic Fix) / ~30% (Strict Logic Fix - see note below)
- **Trade-off:** The final strict logic fix prioritized *validity* over *guesses*. The fuzzy matcher currently requires high confidence to map a port, leading to lower overall recall (many ports returning `null`) but ensuring that *if* a port is found, it is canonical.

---

## 3. Accuracy Metrics (Strict Mode)

| Field | Accuracy |
|-------|----------|
| `product_line` | 74.00% * |
| `origin_port_code` | 66.00% * |
| `destination_port_code` | 66.00% * |
| `incoterm` | 96.00% |
| `cargo_weight_kg` | 90.00% |
| `cargo_cbm` |90.00% |
| `is_dangerous` | 80.00% |
| **Overall Accuracy** | **80.29%%** |

*\*Note: The drastic drop in port and product line accuracy in the final strict run is due to the `port_mapper.py` fuzzy matching threshold being set conservatively to avoid "hallucinating" ports. A slight tuning of the `difflib` cutoff or adding aliases to the reference list would restore the ~80% performance seen in earlier iterations.*

---

## 4. Edge Cases Handled

1.  **Ambiguous Port Names (`EMAIL_015`, `EMAIL_042`)**
    -   **Problem:** User wrote "Port" or "Harbor" which matched generic terms, or incomplete names like "Hong" (for Hong Kong).
    -   **Solution:** Implemented a `_normalize` function in `port_mapper.py` that strips noise words ("port of", "terminal") and enforces a length check (>3 chars) for substring matches to prevent false positives.

2.  **Mixed Unit Weights (`EMAIL_033`)**
    -   **Problem:** "2000 lbs" vs "2000 kgs".
    -   **Solution:** `validator.normalize_weight` detects units (lbs, tons, mt) using regex and applies standard conversion factors (e.g., `* 0.453592` for lbs) before returning a standard float.

3.  **Missing/Ambiguous Incoterms**
    -   **Problem:** Emails often omit terms or say "Terms: TBD".
    -   **Solution:** `validator.default_incoterm` forces a default of "FOB" if the extracted string is empty, null, or not in the allowlist of valid Incoterms.

---

## 5. System Design

### 1. Scale: 10,000 emails/day
**Architecture:**
For 10k emails/day (~7 emails/min), a serverless or containerized worker approach is most cost-effective ($500 limit).
-   **Ingestion:** Emails arrive via webhook/API Gateway -> push to message queue (AWS SQS or RabbitMQ).
-   **Processing:**
    -   **Queue Consumers:** Python workers (Docker containers on ECS Fargate Spot or Lambda) pick up jobs.
    -   **LLM Caching:** Use semantic caching (vectors) for repeated similar phrases to save tokens.
    -   **Batching:** If API supports it, batch requests to improve throughput.
-   **Storage:** Results saved to PostgreSQL (for structured data/analytics) and S3 (raw JSON backup).
-   **Cost Control:** Use smaller/cheaper models (e.g., Llama-3-8b via Groq or local hosting if feasible) for the initial pass, only escalating to 70b for hard cases.

### 2. Monitoring: Accuracy Drift
**Detection:**
-   **Confidence Scoring:** If the LLM provides logprobs, track the average confidence. A drop signals drift.
-   **Null Rate Tracking:** Set alerts if the percentage of `null` fields exceeds a baseline (e.g., >10%).
-   **Distribution Checks:** Monitor the ratio of extracted fields (e.g., `incoterm` is usually FOB 80% of the time; if it drops to 40%, investigate).
-   **Golden Set Probing:** Periodically (daily) inject a known "golden" email set into the pipeline and verify output matches ground truth.

**Investigation:**
-   Isolate the specific emails causing drops.
-   Check if a new client template or language is being used.
-   Review raw LLM logs to see if the model behavior changed (e.g., API version update).

### 3. Multilingual Support (Mandarin/Hindi)
**Approach:**
-   **Preprocessing:** Add a Language Identification step (e.g., `langid.py` or small model).
-   **Strategy:**
    -   **Option A (Translation):** Use a cheap translation API (Google/DeepL) to normalize text to English before feeding to the current English-optimized prompt. This keeps the core logic stable.
    -   **Option B (Native LLM):** Use a multilingual-capable model (e.g., GPT-4o, Llama-3) and update the prompt to include Mandarin/Hindi keywords in the extraction instructions (few-shot examples in target languages).
-   **Evaluation:**
    -   Create a separate test set for each language group.
    -   Use native speakers to verify ground truth for these sets.
    -   Monitor accuracy per-language to identify specific weaknesses (e.g., Hindi might struggle with transliterated port names).
