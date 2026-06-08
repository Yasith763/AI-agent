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
    Return an HTML card string (wrapped in VAULTCARD sentinels) for display in
    chat via st.markdown.

    The sentinels tell the UI renderer to emit this block verbatim instead of
    running it through markdown formatting — without them, the per-line
    newline→<br> conversion stretches the card into a broken, gap-filled layout.
    Styling lives in the Vault design system (.vault-policy-card / .vpc-* rules).
    """
    status = info.get("status", "Unknown")
    status_color = {
        "Active":  "#34D399",   # green
        "Lapsed":  "#F87171",   # red
        "Matured": "#D4AF6A",   # gold
    }.get(status, "#94A3B8")

    shield_svg = (
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M12 2l7 4v5c0 5-7 9-7 9S5 16 5 11V6l7-4z"/>'
        '<path d="M9 12l2 2 4-4"/></svg>'
    )

    def cell(label: str, value, span: bool = False) -> str:
        cls = "vpc-cell vpc-span" if span else "vpc-cell"
        return (
            f'<div class="{cls}">'
            f'<span class="vpc-k">{label}</span>'
            f'<span class="vpc-v">{value if value not in (None, "") else "N/A"}</span>'
            f'</div>'
        )

    grid = (
        cell("Plan", info.get("plan_name", "N/A"), span=True)
        + cell("Sum Assured", info.get("sum_assured", "N/A"))
        + cell("Premium", info.get("premium_amount", "N/A"))
        + cell("Next Due", info.get("next_due_date", "N/A"))
        + cell("Maturity", info.get("maturity_date", "N/A"))
        + cell("Nominee", info.get("nominee", "N/A"), span=True)
    )

    return (
        "<!--VAULTCARD-->"
        '<div class="vault-policy-card">'
        '<div class="vpc-head">'
        '<div class="vpc-id">'
        f'<span class="vpc-icon">{shield_svg}</span>'
        '<div>'
        f'<div class="vpc-name">{info.get("holder_name", "N/A")}</div>'
        f'<div class="vpc-no">Policy {policy_id}</div>'
        '</div>'
        '</div>'
        f'<span class="vpc-status" style="color:{status_color};'
        f'background:{status_color}1a;border:1px solid {status_color}40;">'
        f'<span class="vpc-dot"></span>{status}</span>'
        '</div>'
        f'<div class="vpc-grid">{grid}</div>'
        '</div>'
        "<!--/VAULTCARD-->"
    )
