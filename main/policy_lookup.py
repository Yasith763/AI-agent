"""
policy_lookup.py
Janashakthi Life Insurance — Policy Status Checker

Provides:
  - extract_policy_id(text)   → detect policy numbers in chat
  - check_policy_status(pid)  → look up Supabase or return mock data
  - format_policy_card(info)  → HTML card for display in chat
"""

import re

# ────────────────────────────────────────────────
# Mock Policy Database (for demo / MVP)
# Replace with real Supabase queries in production
# ────────────────────────────────────────────────
MOCK_POLICIES = {
    "LF123456": {
        "holder_name": "K. Perera",
        "plan_name": "Janashakthi Endowment Plan (20-year)",
        "status": "Active",
        "premium_amount": "Rs. 2,500 / month",
        "sum_assured": "Rs. 500,000",
        "next_due_date": "2026-06-01",
        "commencement_date": "2010-06-01",
        "maturity_date": "2030-06-01",
        "nominee": "S. Perera (Spouse)",
    },
    "LF789012": {
        "holder_name": "P. Fernando",
        "plan_name": "Janashakthi Term Life Plan (15-year)",
        "status": "Active",
        "premium_amount": "Rs. 1,200 / month",
        "sum_assured": "Rs. 1,000,000",
        "next_due_date": "2026-07-15",
        "commencement_date": "2018-07-15",
        "maturity_date": "2033-07-15",
        "nominee": "A. Fernando (Child)",
    },
    "LF345678": {
        "holder_name": "S. Silva",
        "plan_name": "Janashakthi Savings Plan (10-year)",
        "status": "Lapsed",
        "premium_amount": "Rs. 3,000 / quarter",
        "sum_assured": "Rs. 300,000",
        "next_due_date": "N/A (Lapsed)",
        "commencement_date": "2015-03-10",
        "maturity_date": "2025-03-10",
        "nominee": "M. Silva (Parent)",
    },
    "LF901234": {
        "holder_name": "R. Jayasinghe",
        "plan_name": "Janashakthi Children's Education Plan",
        "status": "Matured",
        "premium_amount": "Fully paid",
        "sum_assured": "Rs. 250,000",
        "next_due_date": "Matured — payout pending",
        "commencement_date": "2004-01-20",
        "maturity_date": "2026-01-20",
        "nominee": "T. Jayasinghe (Child)",
    },
    "LF111111": {
        "holder_name": "N. Wickramasinghe",
        "plan_name": "Janashakthi Unit-Linked Plan (Balanced Fund)",
        "status": "Active",
        "premium_amount": "Rs. 5,000 / month",
        "sum_assured": "Rs. 600,000",
        "next_due_date": "2026-07-01",
        "commencement_date": "2020-07-01",
        "maturity_date": "2035-07-01",
        "nominee": "D. Wickramasinghe (Spouse)",
    },
    "LF222222": {
        "holder_name": "A. Gunawardena",
        "plan_name": "Janashakthi Term Insurance Plan (15-year)",
        "status": "Lapsed",
        "premium_amount": "Rs. 850 / month (lapsed)",
        "sum_assured": "Rs. 2,000,000",
        "next_due_date": "N/A (Lapsed)",
        "commencement_date": "2019-03-15",
        "maturity_date": "2034-03-15",
        "nominee": "B. Gunawardena (Parent)",
    },
}

# ────────────────────────────────────────────────
# Regex — Detect Janashakthi Policy Numbers
# Format: LF followed by 6 digits (e.g., LF123456)
# Adjust pattern if real policy format differs
# ────────────────────────────────────────────────
POLICY_PATTERN = re.compile(r'\b[A-Z]{2}\d{6}\b', re.IGNORECASE)


def extract_policy_id(text: str) -> str | None:
    """
    Scan user message for a policy number.
    Returns the first match (uppercased) or None.
    """
    match = POLICY_PATTERN.search(text)
    return match.group().upper() if match else None


def check_policy_status(policy_id: str, supabase_client=None) -> dict | None:
    """
    Look up policy by ID.
    1. Try Supabase 'policies' table (if available)
    2. Fall back to MOCK_POLICIES for demo
    """
    pid = policy_id.upper().strip()

    # ── Try Supabase first ──
    if supabase_client:
        try:
            response = (
                supabase_client.table("policies")
                .select("*")
                .eq("policy_id", pid)
                .limit(1)
                .execute()
            )
            if response.data:
                return response.data[0]
        except Exception:
            pass  # Fall through to mock data

    # ── Fall back to mock data ──
    return MOCK_POLICIES.get(pid, None)


def get_policy_summary_for_context(policy_id: str, info: dict) -> str:
    """
    Return a short plain-text summary of the policy.
    Used when injecting policy context into the Gemini prompt.
    """
    return (
        f"Policy {policy_id}: {info.get('plan_name', 'N/A')} | "
        f"Holder: {info.get('holder_name', 'N/A')} | "
        f"Status: {info.get('status', 'N/A')} | "
        f"Premium: {info.get('premium_amount', 'N/A')} | "
        f"Sum Assured: {info.get('sum_assured', 'N/A')} | "
        f"Next Due: {info.get('next_due_date', 'N/A')} | "
        f"Maturity: {info.get('maturity_date', 'N/A')}"
    )


def format_policy_card(policy_id: str, info: dict) -> str:
    """
    Return an HTML card string for display in Streamlit via st.markdown.
    """
    status = info.get("status", "Unknown")
    status_color = {
        "Active":  "#00c896",
        "Lapsed":  "#ef4444",
        "Matured": "#C8A84B",
    }.get(status, "#8fa3c8")

    status_emoji = {
        "Active":  "✅",
        "Lapsed":  "⚠️",
        "Matured": "🏁",
    }.get(status, "ℹ️")

    return f"""
<div style="
  background: linear-gradient(135deg, #141c34, #101e3a);
  border: 1px solid rgba(200,168,75,0.35);
  border-radius: 14px;
  padding: 1.2rem 1.4rem;
  margin: 0.6rem 0;
  box-shadow: 0 4px 20px rgba(0,0,0,0.4);
  font-family: Inter, sans-serif;
">
  <div style="display:flex; align-items:center; gap:0.6rem; margin-bottom:0.8rem;">
    <span style="font-size:1.4rem;">🏦</span>
    <div>
      <div style="font-size:0.9rem; font-weight:700; color:#e8edf8;">
        {info.get('holder_name', 'N/A')}
      </div>
      <div style="font-size:0.75rem; color:rgba(200,168,75,0.8);">
        Policy No: <strong>{policy_id}</strong>
      </div>
    </div>
    <span style="
      margin-left:auto;
      background:{status_color}22;
      color:{status_color};
      border:1px solid {status_color}55;
      border-radius:20px;
      padding:0.15rem 0.7rem;
      font-size:0.72rem;
      font-weight:600;
    ">{status_emoji} {status}</span>
  </div>
  <hr style="border-color:rgba(255,255,255,0.07); margin:0.5rem 0;">
  <table style="width:100%; font-size:0.82rem; color:#8fa3c8; border-collapse:collapse;">
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Plan</td>
      <td style="padding:0.3rem 0;">{info.get('plan_name', 'N/A')}</td>
    </tr>
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Sum Assured</td>
      <td style="padding:0.3rem 0;">{info.get('sum_assured', 'N/A')}</td>
    </tr>
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Premium</td>
      <td style="padding:0.3rem 0;">{info.get('premium_amount', 'N/A')}</td>
    </tr>
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Next Due Date</td>
      <td style="padding:0.3rem 0;">{info.get('next_due_date', 'N/A')}</td>
    </tr>
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Maturity Date</td>
      <td style="padding:0.3rem 0;">{info.get('maturity_date', 'N/A')}</td>
    </tr>
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Nominee</td>
      <td style="padding:0.3rem 0;">{info.get('nominee', 'N/A')}</td>
    </tr>
  </table>
</div>
"""
