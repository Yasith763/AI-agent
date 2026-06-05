"""
chat_extractor.py
Janashakthi Life Insurance — Chat-to-Calculator Value Extractor

Parses free-form user messages and extracts:
  - age
  - sum_assured
  - term (policy term in years)
  - plan_type  ("Endowment Plan" | "Term Life Plan")
  - frequency  ("Monthly" | "Quarterly" | "Half-yearly" | "Annual")

All values are stored in st.session_state under calc_prefill_* keys.
The calculator sidebar reads these keys as default values.

Usage (in app34, after detect_calculator_intent):
    from chat_extractor import extract_calculator_values
    if detect_calculator_intent(user_input):
        st.session_state.show_calculator = True
        extract_calculator_values(user_input)
"""

import re
import streamlit as st


# ─────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────

def _parse_amount(raw: str):
    """
    Convert raw matched string like '1,000,000', '1.5 million',
    '500k', '10 lakh' into an integer rupee amount.
    """
    raw = raw.lower().replace(",", "").strip()

    m = re.match(r"([\d.]+)\s*million", raw)
    if m:
        return int(float(m.group(1)) * 1_000_000)

    m = re.match(r"([\d.]+)\s*la(?:kh|c)", raw)
    if m:
        return int(float(m.group(1)) * 100_000)

    m = re.match(r"([\d.]+)\s*k$", raw)
    if m:
        return int(float(m.group(1)) * 1_000)

    m = re.match(r"[\d.]+", raw)
    if m:
        return int(float(m.group()))

    return None


def _clamp(value, lo, hi):
    return max(lo, min(hi, value))


# ─────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────

def extract_calculator_values(text: str) -> dict:
    """
    Parse `text` for insurance-related numbers and store them in
    st.session_state as calc_prefill_* keys.

    Keys set (only when a value is found):
        calc_prefill_age        int   18–55
        calc_prefill_sum        int   50,000–10,000,000
        calc_prefill_term       int   5–30  (rounded to nearest 5)
        calc_prefill_plan       str   "Endowment Plan" | "Term Life Plan"
        calc_prefill_frequency  str   "Monthly" | "Quarterly" |
                                      "Half-yearly" | "Annual"

    Returns a dict of what was extracted (for debug / unit tests).
    """
    lower = text.lower()
    extracted = {}

    # ── 1. AGE ────────────────────────────────────────────────
    # Patterns ordered most-specific → least-specific
    age_patterns = [
        r"\bi\s*(?:am|'m)\s+(\d{1,2})\b",           # "I'm 32" / "I am 32"
        r"\bage[d]?\s*(?:is\s*)?(\d{1,2})\b",        # "age 32" / "aged 32"
        r"\b(\d{1,2})\s*[-–]?\s*year[s]?\s*[-–]?\s*old\b",  # "32-year-old"
        r"\b(\d{1,2})\s+years\s+old\b",              # "32 years old"
        r"\bi\s+am\s+(\d{1,2})\b",                   # "I am 42"
    ]
    for pat in age_patterns:
        m = re.search(pat, lower)
        if m:
            age_val = int(m.group(1))
            if 18 <= age_val <= 75:
                extracted["age"] = _clamp(age_val, 18, 55)
                st.session_state["calc_prefill_age"] = extracted["age"]
                # Also set a flag to show the prefill banner in sidebar
                st.session_state["_calc_had_prefill_age"] = True
                break

    # ── 2. SUM ASSURED ────────────────────────────────────────
    sum_patterns = [
        # explicit "sum assured of Rs. X"
        r"sum\s+assured\s+(?:of\s+)?(?:rs\.?\s*)?([\d,\.]+\s*(?:million|lakh|lac|k)?)",
        # Rs. prefix (handles "Rs. 1,000,000" and "Rs.500000")
        r"rs\.?\s*([\d,\.]+\s*(?:million|lakh|lac|k)?)",
        # for Rs. X
        r"for\s+rs\.?\s*([\d,\.]+\s*(?:million|lakh|lac|k)?)",
        # plain unit words: "1 million" / "5 lakh" / "500k"
        r"\b([\d,\.]+\s*(?:million|lakh|lac|k))\b",
        # large plain number ≥ 6 digits (50,000+)
        r"\b(\d[\d,]{5,})\b",
    ]
    for pat in sum_patterns:
        m = re.search(pat, lower)
        if m:
            val = _parse_amount(m.group(1))
            if val and 50_000 <= val <= 10_000_000:
                extracted["sum"] = val
                st.session_state["calc_prefill_sum"] = val
                st.session_state["_calc_had_prefill_sum"] = True
                break

    # ── 3. POLICY TERM ────────────────────────────────────────
    # Ordered most-specific → least-specific.
    term_patterns = [
        r"\bterm\s+(?:of\s+)?(\d{1,2})\s+year",                          # "term of 20 years"
        r"\b(\d{1,2})\s*[-–]?\s*year[s]?\s+(?:plan|policy|term|endowment|coverage)",  # "20-year plan"
        r"\bfor\s+(\d{1,2})\s+year",                                      # "for 20 years"
        r"\b(\d{1,2})\s+year[s]?\s+(?:plan|policy|term)",                 # "20 years plan"
        r",\s*(\d{1,2})\s+years?\b",                                      # ", 20 years"
        r"\b(\d{1,2})\s+years?\s*,",                                      # "20 years,"
        r"\bover\s+(\d{1,2})\s+years?\b",                                 # "over 20 years"
        r"\b(\d{1,2})\s*[-–]\s*year\s+(?:endowment|term|policy|plan)\b", # "20-year endowment"
        r"\b(\d{1,2})\s+year[s]?\b",                                      # generic "20 years" (fallback)
    ]
    for pat in term_patterns:
        m = re.search(pat, lower)
        if m:
            term_val = int(m.group(1))
            if 5 <= term_val <= 30:
                # Round to nearest 5 (rate table uses 10,15,20,25,30)
                rounded = max(5, round(term_val / 5) * 5)
                extracted["term"] = rounded
                st.session_state["calc_prefill_term"] = rounded
                st.session_state["_calc_had_prefill_term"] = True
                break

    # ── 4. PLAN TYPE ──────────────────────────────────────────
    if any(kw in lower for kw in [
        "endowment", "maturity", "savings plan", "maturity value", "maturity payout"
    ]):
        extracted["plan"] = "Endowment Plan"
        st.session_state["calc_prefill_plan"] = "Endowment Plan"
    elif any(kw in lower for kw in [
        "term plan", "term life", "term insurance", "pure protection"
    ]):
        extracted["plan"] = "Term Life Plan"
        st.session_state["calc_prefill_plan"] = "Term Life Plan"

    # ── 5. PAYMENT FREQUENCY ─────────────────────────────────
    if any(kw in lower for kw in ["monthly", "per month", "every month", "monthy"]):
        extracted["frequency"] = "Monthly"
        st.session_state["calc_prefill_frequency"] = "Monthly"
    elif any(kw in lower for kw in ["quarterly", "per quarter", "every quarter"]):
        extracted["frequency"] = "Quarterly"
        st.session_state["calc_prefill_frequency"] = "Quarterly"
    elif re.search(r"half\s*[-–]?\s*year", lower) or "semi-annual" in lower:
        extracted["frequency"] = "Half-yearly"
        st.session_state["calc_prefill_frequency"] = "Half-yearly"
    elif any(kw in lower for kw in ["annual", "yearly", "per year", "once a year", "every year"]):
        extracted["frequency"] = "Annual"
        st.session_state["calc_prefill_frequency"] = "Annual"

    # ── 6. BONUS RATE (OPTIONAL) ─────────────────────────────
    # Patterns for "4.5% bonus", "bonus rate of 5%", etc.
    bonus_patterns = [
        r"(\d+(?:\.\d+)?)\s*%\s*bonus",
        r"bonus\s+(?:rate\s+)?(?:of\s+)?(\d+(?:\.\d+)?)\s*%",
    ]
    for pat in bonus_patterns:
        m = re.search(pat, lower)
        if m:
            bonus_val = float(m.group(1))
            if 0.0 <= bonus_val <= 20.0:
                extracted["bonus_rate"] = bonus_val
                st.session_state["calc_prefill_bonus"] = bonus_val
                st.session_state["_calc_had_prefill_bonus"] = True
                break

    return extracted