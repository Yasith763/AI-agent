"""
claim_flows.py
Janashakthi Life Insurance — Step-by-Step Claim Guidance

Provides structured multi-step conversational flows for:
  - Death claims
  - Hospital / medical claims
  - Maturity claims
  - Critical illness claims

Usage:
  from claim_flows import detect_claim_intent, get_claim_flow, CLAIM_FLOWS
"""

# ────────────────────────────────────────────────
# Claim Flow Definitions
# Each list entry is one step message sent to user
# ────────────────────────────────────────────────
CLAIM_FLOWS = {
    "death_claim": [
        (
            "🙏 I'm deeply sorry for your loss. I'm here to guide you through the death benefit claim process.\n\n"
            "**First, do you have the original policy document at hand?** If yes, please proceed. "
            "If not, don't worry — we can still help."
        ),
        (
            "📋 **Step 1 — Documents Required for a Death Claim:**\n\n"
            "• ✅ Original policy document\n"
            "• ✅ Death certificate (original or certified copy)\n"
            "• ✅ Claimant's National Identity Card (NIC) — photocopy\n"
            "• ✅ Completed Janashakthi Death Claim Form\n"
            "• ✅ Bank account details of the claimant/nominee\n"
            "• ✅ Medical records (if death due to illness)\n"
            "• ✅ Police report (if death due to accident)\n\n"
            "📥 Claim forms are available at any Janashakthi branch or on https://www.janashakthi.com"
        ),
        (
            "📮 **Step 2 — How to Submit:**\n\n"
            "You can submit your claim documents by:\n"
            "• 🏢 Visiting your nearest Janashakthi branch\n"
            "• 📧 Emailing documents to: **claims@janashakthi.lk**\n"
            "• 📮 Posting to: Janashakthi Life Insurance PLC, No. 65, Dharmapala Mawatha, Colombo 03\n\n"
            "Once all documents are received, processing takes **14–21 working days**."
        ),
        (
            "✅ **Step 3 — What happens next:**\n\n"
            "After submission, our Claims Team will:\n"
            "1. Acknowledge receipt within 2 working days\n"
            "2. Review your documents and verify the claim\n"
            "3. Contact you if any additional documents are needed\n"
            "4. Process payment to your bank account upon approval\n\n"
            "🤝 Would you like me to connect you directly with our **Claims Team** for personal assistance?"
        ),
    ],

    "hospital_claim": [
        (
            "🏥 I hope you're on the road to recovery! Let me guide you through making a hospital/medical claim.\n\n"
            "**Was the hospitalization planned (surgery/treatment) or an emergency?**\n"
            "Either way, you're covered — let's get your claim started."
        ),
        (
            "📋 **Documents Required for a Hospital Claim:**\n\n"
            "• ✅ Original policy document\n"
            "• ✅ Hospital discharge summary\n"
            "• ✅ Original medical bills and receipts\n"
            "• ✅ Attending doctor's certificate (hospital letterhead)\n"
            "• ✅ Completed Janashakthi Medical Claim Form\n"
            "• ✅ Your NIC copy\n"
            "• ✅ Bank account details\n\n"
            "⏰ **Please submit within 30 days of discharge** to avoid delays."
        ),
        (
            "📮 **How to Submit:**\n\n"
            "• 🏢 Visit any Janashakthi branch with original documents\n"
            "• 📧 Email scanned copies to: **claims@janashakthi.lk**\n\n"
            "Processing time: **7–14 working days** after all documents are received.\n\n"
            "💡 **Tip:** Keep your original bills — do not give originals unless instructed by our team."
        ),
        (
            "✅ **Next Steps:**\n\n"
            "Our Claims Team will review your submission and:\n"
            "• Confirm receipt within 1–2 working days\n"
            "• Reach out if anything is missing\n"
            "• Transfer reimbursement to your account upon approval\n\n"
            "🤝 Would you like me to connect you with our **Claims Team** directly for support?"
        ),
    ],

    "maturity_claim": [
        (
            "🎉 Congratulations — your policy is maturing! This is an exciting milestone.\n\n"
            "Has Janashakthi already sent you a maturity notice? "
            "(We typically send this 30 days before the maturity date.)"
        ),
        (
            "📋 **Documents Required for Maturity Payout:**\n\n"
            "• ✅ Original policy document\n"
            "• ✅ Your National Identity Card (NIC) — original + photocopy\n"
            "• ✅ Bank account details (for direct transfer)\n"
            "• ✅ Completed Maturity Claim Form (available at branch)\n\n"
            "📌 If you've lost your original policy document, we can arrange a duplicate — just let us know."
        ),
        (
            "📮 **How to Claim Your Maturity Benefit:**\n\n"
            "• 🏢 Visit your nearest Janashakthi branch with documents\n"
            "• 📧 Email scanned documents to: **helpdesk@janashakthi.lk**\n\n"
            "Once all documents are verified, your maturity amount will be transferred within **7–14 working days**.\n\n"
            "💰 **Your payout includes:** Sum Assured + all accumulated bonuses."
        ),
        (
            "✅ **What to Expect:**\n\n"
            "1. Our team verifies your policy and documents\n"
            "2. Maturity amount is calculated (sum assured + bonuses)\n"
            "3. Payment sent to your bank account\n\n"
            "🤝 Would you like me to connect you with our **Policy Helpdesk** to confirm your maturity amount?"
        ),
    ],

    "critical_illness_claim": [
        (
            "💙 I'm sorry to hear you're facing a critical illness. Please know we're here to support you fully.\n\n"
            "To activate your Critical Illness Rider benefit, I'll guide you step by step. "
            "**Do you have your policy document with the Critical Illness Rider attached?**"
        ),
        (
            "📋 **Documents Required for a Critical Illness Claim:**\n\n"
            "• ✅ Original policy document\n"
            "• ✅ Medical specialist's diagnosis report (on hospital letterhead)\n"
            "• ✅ Confirmed diagnosis by a specialist physician\n"
            "• ✅ Hospital discharge summary (if hospitalized)\n"
            "• ✅ Completed Critical Illness Claim Form\n"
            "• ✅ Your NIC copy\n"
            "• ✅ Bank account details\n\n"
            "💡 Covered conditions include cancer, heart attack, stroke, kidney failure, and 30+ others."
        ),
        (
            "📮 **How to Submit:**\n\n"
            "• 🏢 Visit your nearest Janashakthi branch\n"
            "• 📧 Email documents to: **claims@janashakthi.lk**\n\n"
            "Critical illness claims are treated with **Priority 1** — our fastest processing track."
        ),
        (
            "✅ **After Submission:**\n\n"
            "• Claims team reviews within 5 working days\n"
            "• Medical team may request a second opinion (at our expense)\n"
            "• Lump sum benefit paid to your bank upon approval\n\n"
            "🤝 Let me connect you with our **Claims Team** right away — they'll handle this personally."
        ),
    ],
}

# ────────────────────────────────────────────────
# Intent Detection Keywords
# ────────────────────────────────────────────────
_DEATH_KEYWORDS = [
    "passed away", "died", "death", "deceased", "demise",
    "dead", "lost my", "father died", "mother died", "husband died",
    "wife died", "parent died", "death claim", "death benefit",
]
_HOSPITAL_KEYWORDS = [
    "hospitalized", "hospital", "medical claim", "surgery", "operation",
    "admitted", "discharge", "medical bills", "treatment", "illness claim",
    "icu", "emergency", "medical expenses",
]
_MATURITY_KEYWORDS = [
    "maturity", "policy matured", "matured", "endowment maturity",
    "policy ending", "final payout", "surrender", "policy payout",
]
_CRITICAL_KEYWORDS = [
    "critical illness", "cancer", "heart attack", "stroke",
    "kidney failure", "serious illness", "major illness", "critical",
    "diagnosed with", "critical illness claim",
]


def detect_claim_intent(text: str) -> str | None:
    """
    Detect claim type from user message.
    Returns one of: 'death_claim', 'hospital_claim',
                    'maturity_claim', 'critical_illness_claim', or None.
    """
    lower = text.lower()
    if any(kw in lower for kw in _DEATH_KEYWORDS):
        return "death_claim"
    if any(kw in lower for kw in _CRITICAL_KEYWORDS):
        return "critical_illness_claim"
    if any(kw in lower for kw in _HOSPITAL_KEYWORDS):
        return "hospital_claim"
    if any(kw in lower for kw in _MATURITY_KEYWORDS):
        return "maturity_claim"
    return None


def get_claim_flow(claim_type: str) -> list[str]:
    """
    Return the list of step messages for the given claim type.
    Returns empty list if claim_type not found.
    """
    return CLAIM_FLOWS.get(claim_type, [])
