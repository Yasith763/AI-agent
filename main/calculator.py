"""
calculator.py
Janashakthi Life Insurance — Premium & Benefit Calculator
 
Provides formula-based estimates for common Janashakthi products.
These are approximate figures — actual premiums depend on underwriting.
 
Usage:
  from calculator import calculate_endowment, calculate_term, render_calculator_sidebar
"""
 
import streamlit as st
 
# ────────────────────────────────────────────────
# Approximate Rate Tables (per Rs. 1,000 sum assured / year)
# ────────────────────────────────────────────────
ENDOWMENT_RATES = {
    25: {10: 95,  15: 58,  20: 40,  25: 30,  30: 24},
    30: {10: 102, 15: 62,  20: 44,  25: 33,  30: 27},
    35: {10: 112, 15: 68,  20: 49,  25: 38,  30: 32},
    40: {10: 128, 15: 78,  20: 57,  25: 45,  30: 39},
    45: {10: 150, 15: 93,  20: 69,  25: 55,  30: 48},
    50: {10: 180, 15: 115, 20: 88,  25: 70,  30: 62},
}

TERM_RATES = {
    25: {10: 8,  15: 10, 20: 13, 25: 17, 30: 22},
    30: {10: 10, 15: 13, 20: 17, 25: 22, 30: 28},
    35: {10: 14, 15: 18, 20: 24, 25: 31, 30: 40},
    40: {10: 20, 15: 27, 20: 36, 25: 47, 30: 60},
    45: {10: 32, 15: 43, 20: 57, 25: 74, 30: 90},
    50: {10: 52, 15: 70, 20: 93, 25: 120, 30: 150},
}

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

FREQUENCY_OPTIONS = ["Monthly", "Quarterly", "Half-yearly", "Annual"]


# ────────────────────────────────────────────────
# Core Calculation Functions
# ────────────────────────────────────────────────
def _nearest_age(age: int, rate_table: dict) -> int:
    ages = sorted(rate_table.keys())
    return min(ages, key=lambda a: abs(a - age))


def calculate_endowment(age, sum_assured, term, frequency="Annual", bonus_rate=4.5):
    base_age   = _nearest_age(age, ENDOWMENT_RATES)
    base_term  = min(sorted(ENDOWMENT_RATES[base_age].keys()), key=lambda t: abs(t - term))
    rate       = ENDOWMENT_RATES[base_age][base_term]
    annual_prem = (sum_assured / 1_000) * rate
    factor     = FREQUENCY_FACTORS.get(frequency, 1.0)
    divisor    = FREQUENCY_DIVISORS.get(frequency, 1)
    prem_per_period   = (annual_prem * factor) / divisor
    accumulated_bonus = sum_assured * (bonus_rate / 100.0) * base_term
    maturity_value    = sum_assured + accumulated_bonus
    total_premiums    = annual_prem * base_term
    return {
        "premium_per_period": round(prem_per_period, 2),
        "annual_premium":     round(annual_prem, 2),
        "total_premiums":     round(total_premiums, 2),
        "accumulated_bonus":  round(accumulated_bonus, 2),
        "maturity_value":     round(maturity_value, 2),
        "term_used":          base_term,
        "age_used":           base_age,
        "frequency":          frequency,
    }


def calculate_term(age, sum_assured, term, frequency="Annual"):
    base_age  = _nearest_age(age, TERM_RATES)
    base_term = min(sorted(TERM_RATES[base_age].keys()), key=lambda t: abs(t - term))
    rate      = TERM_RATES[base_age][base_term]
    annual_prem = (sum_assured / 1_000) * rate
    factor    = FREQUENCY_FACTORS.get(frequency, 1.0)
    divisor   = FREQUENCY_DIVISORS.get(frequency, 1)
    return {
        "premium_per_period": round((annual_prem * factor) / divisor, 2),
        "annual_premium":     round(annual_prem, 2),
        "total_premiums":     round(annual_prem * base_term, 2),
        "accumulated_bonus":  0,
        "maturity_value":     0,
        "term_used":          base_term,
        "age_used":           base_age,
        "frequency":          frequency,
    }


# ────────────────────────────────────────────────
# Helper: read prefill values from session state
# ────────────────────────────────────────────────
def _prefill(key: str, widget_key: str, default):
    """
    Return session_state prefill value if present, else default.
    Fix: If a prefill value exists, also update the widget's key in session_state
    to ensure Streamlit reflects the change immediately.
    """
    val = st.session_state.pop(key, None)
    if val is not None:
        st.session_state[widget_key] = val
        return val
    return st.session_state.get(widget_key, default)


# ────────────────────────────────────────────────
# Sidebar Widget
# ────────────────────────────────────────────────
def render_calculator_sidebar(auto_expand: bool = False):
    """
    Render the Premium & Benefit Calculator in the Streamlit sidebar.

    auto_expand : bool
        Pass True to open the expander automatically (set by chat trigger).
    """
    st.divider()
    st.subheader("💰 Premium & Benefit Calculator")

    # Read any prefill values extracted from chat BEFORE widgets render
    prefill_age       = _prefill("calc_prefill_age",       "calc_age",           30)
    prefill_sum       = _prefill("calc_prefill_sum",       "calc_sum_assured",   500_000)
    prefill_term      = _prefill("calc_prefill_term",      "calc_term",          20)
    prefill_plan      = _prefill("calc_prefill_plan",      "calc_plan_type",     "Endowment Plan")
    prefill_frequency = _prefill("calc_prefill_frequency", "calc_frequency",     "Monthly")
    prefill_bonus     = _prefill("calc_prefill_bonus",     "calc_bonus_rate",   4.5)

    # Map plan string to selectbox index
    plan_options = ["Endowment Plan", "Term Life Plan"]
    plan_index   = plan_options.index(prefill_plan) if prefill_plan in plan_options else 0

    # Map frequency string to selectbox index
    freq_index   = FREQUENCY_OPTIONS.index(prefill_frequency) \
                   if prefill_frequency in FREQUENCY_OPTIONS else 0

    with st.expander("🧮 Insurance Calculator (click to expand)", expanded=auto_expand):

        # ── Prefill banner ─────────────────────────────────────────
        # Show a small notice when values were extracted from chat
        if auto_expand and any([
            st.session_state.get("_calc_had_prefill_age"),
            st.session_state.get("_calc_had_prefill_sum"),
            st.session_state.get("_calc_had_prefill_term"),
            st.session_state.get("_calc_had_prefill_bonus"),
        ]):
            st.markdown(
                """<div style="background:rgba(212,175,106,0.08);border:1px solid rgba(212,175,106,0.3);
                border-left:3px solid #D4AF6A;border-radius:6px;padding:0.5rem 0.75rem;
                font-size:0.76rem;color:#C8A84B;margin-bottom:0.6rem;">
                ✨ <strong>Values pre-filled from your message.</strong>
                You can adjust them below before calculating.
                </div>""",
                unsafe_allow_html=True,
            )
            # Clear flags so banner only shows once
            st.session_state.pop("_calc_had_prefill_age", None)
            st.session_state.pop("_calc_had_prefill_sum", None)
            st.session_state.pop("_calc_had_prefill_term", None)
            st.session_state.pop("_calc_had_prefill_bonus", None)

        # ── Plan type ──────────────────────────────────────────────
        plan_type = st.selectbox(
            "Plan Type",
            plan_options,
            index=plan_index,
            key="calc_plan_type",
        )

        col1, col2 = st.columns(2)
        with col1:
            age = st.number_input(
                "Your Age",
                min_value=18, max_value=55,
                value=int(prefill_age),
                step=1,
                key="calc_age",
                help="Extracted from your message, or edit manually.",
            )
        with col2:
            term = st.number_input(
                "Policy Term (years)",
                min_value=5, max_value=30,
                value=int(prefill_term),
                step=5,
                key="calc_term",
                help="Extracted from your message, or edit manually.",
            )

        sum_assured = st.number_input(
            "Sum Assured (Rs.)",
            min_value=50_000,
            max_value=10_000_000,
            value=int(prefill_sum),
            step=50_000,
            format="%d",
            key="calc_sum_assured",
            help="Extracted from your message, or edit manually.",
        )

        frequency = st.selectbox(
            "Payment Frequency",
            FREQUENCY_OPTIONS,
            index=freq_index,
            key="calc_frequency",
        )

        if plan_type == "Endowment Plan":
            bonus_rate = st.number_input(
                "Estimated Annual Bonus Rate (%)",
                min_value=0.0, max_value=20.0,
                value=float(prefill_bonus),
                step=0.5,
                key="calc_bonus_rate",
                help="Janashakthi reversionary bonus rate. Default 4.5% is illustrative.",
            )
        else:
            bonus_rate = 4.5
 
        # ── Calculate ──────────────────────────────────────────────
        if st.button("🔢 Calculate", use_container_width=True, type="primary", key="calc_btn"):
 
            if plan_type == "Endowment Plan":
                result = calculate_endowment(age, sum_assured, term, frequency, bonus_rate)
            else:
                result = calculate_term(age, sum_assured, term, frequency)
 
            freq_label = frequency.lower()
 
            # ── Source notice (shows which values came from chat) ──
            note_parts = []
            if result["age_used"] != age:
                note_parts.append(f"Age snapped to {result['age_used']} (nearest in rate table)")
            if result["term_used"] != term:
                note_parts.append(f"Term snapped to {result['term_used']} years (nearest in rate table)")
            if note_parts:
                st.caption("ℹ️ " + " · ".join(note_parts))
 
            # ── Result card ────────────────────────────────────────
            if plan_type == "Endowment Plan":
                st.markdown(f"""
                <div style="
                  background:linear-gradient(135deg,#141c34,#101e3a);
                  border:1px solid rgba(200,168,75,0.40);
                  border-radius:12px;padding:1.1rem 1.25rem;margin-top:0.6rem;">
 
                  <div style="color:#C8A84B;font-weight:700;font-size:0.9rem;margin-bottom:0.8rem;">
                    📊 Calculation Results — Endowment Plan
                  </div>
 
                  <div style="display:flex;justify-content:space-between;margin-bottom:0.35rem;">
                    <span style="font-size:0.82rem;color:#8fa3c8;">
                      Estimated {freq_label.title()} Premium
                    </span>
                    <span style="font-size:0.95rem;font-weight:700;color:#e8edf8;">
                      Rs.&nbsp;{result['premium_per_period']:,.0f}
                    </span>
                  </div>
 
                  <div style="display:flex;justify-content:space-between;margin-bottom:0.35rem;">
                    <span style="font-size:0.82rem;color:#8fa3c8;">Annual Premium</span>
                    <span style="font-size:0.88rem;color:#e8edf8;">
                      Rs.&nbsp;{result['annual_premium']:,.0f}
                    </span>
                  </div>
 
                  <hr style="border-color:rgba(255,255,255,0.07);margin:0.6rem 0;">
 
                  <div style="display:flex;justify-content:space-between;margin-bottom:0.35rem;">
                    <span style="font-size:0.82rem;color:#8fa3c8;">Total Premiums Paid</span>
                    <span style="font-size:0.88rem;color:#e8edf8;">
                      Rs.&nbsp;{result['total_premiums']:,.0f}
                    </span>
                  </div>
 
                  <div style="display:flex;justify-content:space-between;margin-bottom:0.35rem;">
                    <span style="font-size:0.82rem;color:#8fa3c8;">
                      Accumulated Bonuses&nbsp;({bonus_rate}%&nbsp;p.a.)
                    </span>
                    <span style="font-size:0.88rem;color:#C8A84B;font-weight:600;">
                      Rs.&nbsp;{result['accumulated_bonus']:,.0f}
                    </span>
                  </div>
 
                  <div style="display:flex;justify-content:space-between;
                              padding-top:0.5rem;margin-top:0.4rem;
                              border-top:1px solid rgba(200,168,75,0.25);">
                    <span style="font-size:0.9rem;font-weight:700;color:#e8edf8;">
                      🎯 Estimated Maturity Payout
                    </span>
                    <span style="font-size:1.1rem;font-weight:700;color:#C8A84B;">
                      Rs.&nbsp;{result['maturity_value']:,.0f}
                    </span>
                  </div>
 
                  <div style="font-size:0.7rem;color:#4a5a7a;margin-top:0.75rem;line-height:1.45;">
                    * Estimates based on standard actuarial rates.
                    Actual values depend on declared bonuses and underwriting.
                    Call <strong style="color:#6a8ab0;">011&nbsp;2&nbsp;348&nbsp;348</strong>
                    for a personalised quote.
                  </div>
                </div>
                """, unsafe_allow_html=True)
 
            else:
                # Term plan — no maturity value
                st.markdown(f"""
                <div style="
                  background:linear-gradient(135deg,#141c34,#101e3a);
                  border:1px solid rgba(200,168,75,0.35);
                  border-radius:12px;padding:1rem 1.2rem;margin-top:0.6rem;">
 
                  <div style="color:#C8A84B;font-weight:700;font-size:0.9rem;margin-bottom:0.5rem;">
                    📊 Estimated Premium — Term Life Plan
                  </div>
                  <div style="font-size:1.6rem;font-weight:700;color:#e8edf8;">
                    Rs.&nbsp;{result['premium_per_period']:,.0f}
                    <span style="font-size:0.85rem;color:#8fa3c8;font-weight:400;">
                      /&nbsp;{freq_label}
                    </span>
                  </div>
                  <div style="font-size:0.82rem;color:#8fa3c8;margin-top:0.4rem;">
                    Annual Premium:
                    <strong style="color:#e8edf8;">Rs.&nbsp;{result['annual_premium']:,.0f}</strong>
                    &nbsp;·&nbsp;
                    Total over {result['term_used']} yrs:
                    <strong style="color:#e8edf8;">Rs.&nbsp;{result['total_premiums']:,.0f}</strong>
                  </div>
                  <div style="font-size:0.72rem;color:#4a5a7a;margin-top:0.6rem;">
                    * Pure protection — no maturity payout.
                    Call <strong style="color:#6a8ab0;">011&nbsp;2&nbsp;348&nbsp;348</strong>
                    for a personalised quote.
                  </div>
                </div>
                """, unsafe_allow_html=True)