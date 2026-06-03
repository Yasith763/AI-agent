"""
calculator.py
Janashakthi Life Insurance — Premium & Benefit Calculator

Provides formula-based estimates for common Janashakthi products.
These are approximate figures — actual premiums depend on underwriting.

Usage:
  from calculator import calculate_premium, render_calculator_sidebar
"""

import streamlit as st

# ────────────────────────────────────────────────
# Approximate Rate Tables (per Rs. 1,000 sum assured / year)
# These are illustrative — replace with actual actuarial tables
# ────────────────────────────────────────────────
ENDOWMENT_RATES = {
    # age: {term: rate_per_1000}
    25: {10: 95,  15: 58,  20: 40,  25: 30},
    30: {10: 102, 15: 62,  20: 44,  25: 33},
    35: {10: 112, 15: 68,  20: 49,  25: 38},
    40: {10: 128, 15: 78,  20: 57,  25: 45},
    45: {10: 150, 15: 93,  20: 69,  25: 55},
    50: {10: 180, 15: 115, 20: 88,  25: 70},
}

TERM_RATES = {
    # age: {term: rate_per_1000}
    25: {10: 8,  15: 10, 20: 13, 25: 17, 30: 22},
    30: {10: 10, 15: 13, 20: 17, 25: 22, 30: 28},
    35: {10: 14, 15: 18, 20: 24, 25: 31, 30: 40},
    40: {10: 20, 15: 27, 20: 36, 25: 47, 30: 60},
    45: {10: 32, 15: 43, 20: 57, 25: 74},
    50: {10: 52, 15: 70, 20: 93},
}

# Modal (frequency) loading factors
FREQUENCY_FACTORS = {
    "Annual":      1.00,
    "Half-yearly": 1.02,
    "Quarterly":   1.03,
    "Monthly":     1.05,
}

FREQUENCY_DIVISORS = {
    "Annual":      1,
    "Half-yearly": 2,
    "Quarterly":   4,
    "Monthly":     12,
}


# ────────────────────────────────────────────────
# Core Calculator Functions
# ────────────────────────────────────────────────
def _nearest_age(age: int, rate_table: dict) -> int:
    """Return the nearest available age in a rate table."""
    ages = sorted(rate_table.keys())
    return min(ages, key=lambda a: abs(a - age))


def calculate_endowment(
    age: int,
    sum_assured: float,
    term: int,
    frequency: str = "Annual",
) -> dict:
    """
    Calculate endowment plan premium and estimated maturity value.
    Returns dict with premium_per_period, annual_premium, maturity_value.
    """
    base_age = _nearest_age(age, ENDOWMENT_RATES)
    available_terms = sorted(ENDOWMENT_RATES[base_age].keys())
    base_term = min(available_terms, key=lambda t: abs(t - term))

    rate = ENDOWMENT_RATES[base_age][base_term]
    annual_premium = (sum_assured / 1_000) * rate
    factor = FREQUENCY_FACTORS.get(frequency, 1.0)
    divisor = FREQUENCY_DIVISORS.get(frequency, 1)
    premium_per_period = (annual_premium * factor) / divisor

    # Simplified bonus estimate: ~4% of sum assured per year
    bonus = sum_assured * 0.04 * term
    maturity_value = sum_assured + bonus

    return {
        "premium_per_period": round(premium_per_period, 2),
        "annual_premium": round(annual_premium, 2),
        "maturity_value": round(maturity_value, 2),
        "term_used": base_term,
        "age_used": base_age,
        "frequency": frequency,
    }


def calculate_term(
    age: int,
    sum_assured: float,
    term: int,
    frequency: str = "Annual",
) -> dict:
    """
    Calculate term insurance premium.
    No maturity value (pure protection).
    """
    base_age = _nearest_age(age, TERM_RATES)
    available_terms = sorted(TERM_RATES[base_age].keys())
    base_term = min(available_terms, key=lambda t: abs(t - term))

    rate = TERM_RATES[base_age][base_term]
    annual_premium = (sum_assured / 1_000) * rate
    factor = FREQUENCY_FACTORS.get(frequency, 1.0)
    divisor = FREQUENCY_DIVISORS.get(frequency, 1)
    premium_per_period = (annual_premium * factor) / divisor

    return {
        "premium_per_period": round(premium_per_period, 2),
        "annual_premium": round(annual_premium, 2),
        "maturity_value": 0,
        "term_used": base_term,
        "age_used": base_age,
        "frequency": frequency,
    }


# ────────────────────────────────────────────────
# Streamlit Sidebar Widget
# ────────────────────────────────────────────────
def render_calculator_sidebar():
    """
    Render the Premium & Benefit Calculator in the Streamlit sidebar.
    Call this from ui_components or directly in the main app.
    """
    st.divider()
    st.subheader("💰 Premium Calculator")

    # Auto-expand if triggered by a payout/claim question from the user
    _auto_expand = st.session_state.get("show_calculator", False)
    with st.expander("Calculate Your Premium (click to expand)", expanded=_auto_expand):
        plan_type = st.selectbox(
            "Plan Type",
            ["Endowment Plan", "Term Life Plan"],
            key="calc_plan_type",
        )

        col1, col2 = st.columns(2)
        with col1:
            age = st.number_input(
                "Your Age",
                min_value=18, max_value=55, value=30, step=1,
                key="calc_age",
            )
        with col2:
            term = st.number_input(
                "Policy Term (years)",
                min_value=5, max_value=30, value=20, step=5,
                key="calc_term",
            )

        sum_assured = st.number_input(
            "Sum Assured (Rs.)",
            min_value=50_000,
            max_value=10_000_000,
            value=500_000,
            step=50_000,
            format="%d",
            key="calc_sum_assured",
        )

        frequency = st.selectbox(
            "Payment Frequency",
            ["Monthly", "Quarterly", "Half-yearly", "Annual"],
            key="calc_frequency",
        )

        if st.button("🔢 Calculate", use_container_width=True, type="primary", key="calc_btn"):
            if plan_type == "Endowment Plan":
                result = calculate_endowment(age, sum_assured, term, frequency)
            else:
                result = calculate_term(age, sum_assured, term, frequency)

            freq_label = frequency.lower()
            st.markdown(
                f"""
                <div style="
                  background: linear-gradient(135deg, #141c34, #101e3a);
                  border: 1px solid rgba(200,168,75,0.35);
                  border-radius: 12px;
                  padding: 1rem 1.2rem;
                  margin-top: 0.8rem;
                ">
                  <div style="color:#C8A84B; font-weight:700; font-size:0.9rem; margin-bottom:0.5rem;">
                    📊 Estimated Premium
                  </div>
                  <div style="font-size:1.6rem; font-weight:700; color:#e8edf8;">
                    Rs. {result['premium_per_period']:,.0f}
                    <span style="font-size:0.85rem; color:#8fa3c8; font-weight:400;">/ {freq_label}</span>
                  </div>
                  {"" if result['maturity_value'] == 0 else f'''
                  <hr style="border-color:rgba(255,255,255,0.07); margin:0.6rem 0;">
                  <div style="font-size:0.82rem; color:#8fa3c8;">
                    Estimated Maturity Value: 
                    <strong style="color:#C8A84B;">Rs. {result['maturity_value']:,.0f}</strong>
                    (includes approx. bonus)
                  </div>
                  '''}
                  <div style="font-size:0.72rem; color:#4a5a7a; margin-top:0.6rem;">
                    * Estimates based on standard rates. Actual premiums may vary after underwriting.
                    Contact us at 011 2 348 348 for a personalised quote.
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
