# 🏦 Janashakthi Life Insurance — AI Agent Conversion Analysis

> **Current Agent:** KAST Crypto Banking Support (Savi)  
> **Target:** Janashakthi Life Insurance PLC Customer Assistant  
> **Stack:** Streamlit + Gemini 2.5 Flash + RAG + Supabase + Slack/Email + Voice

---

## 📊 Executive Summary

| Feature Requested | Current Status | Effort Required |
|---|---|---|
| Policy Information Assistant | 🟡 Partial (RAG engine exists, wrong domain) | Low–Medium |
| Premium & Benefit Calculator | 🔴 Not present | Medium |
| Claim Guidance (step-by-step) | 🟡 Partial (routing logic exists) | Low–Medium |
| Policy Status Checker | 🔴 Not present (mock API needed) | Medium |
| Human Handoff | ✅ Fully built (email + Slack) | **Already done!** |

---

## ✅ What You Already Have (Reuse As-Is)

These parts of the current implementation are **solid infrastructure** that directly maps to the new use case.

### 1. 🤖 Gemini AI Core + RAG System
**File:** `app34_slack_and_email_with_voice.py` — `RAGSystem` class (lines 194–272)

The RAG (Retrieval-Augmented Generation) pipeline is **domain-agnostic**. It:
- Reads `instructions.txt` and builds a semantic knowledge base
- Uses `sentence-transformers/all-MiniLM-L6-v2` for embeddings
- Chunks and retrieves the most relevant policy content per query

**What to do:** Replace the contents of `instructions.txt` with Janashakthi's product knowledge (see below).

---

### 2. 🚨 Human Handoff — ✅ COMPLETE
**This is your biggest win.** Both handoff methods are fully production-ready:

| Method | Implementation | What it does |
|---|---|---|
| **Email Handoff** | `EmailManager` class | Emails a support team with issue ID, session, user description |
| **Slack Handoff** | `SlackManager` class | Posts to Slack channel with priority, interactive thread reply buttons |
| **Contact Collection** | Session state + sidebar form | Captures user email or Slack ID |
| **Team Reply Routing** | `check_team_replies_all_issues()` | Polls for team responses and notifies user |
| **Issue Tracking** | Supabase `issues` table | Full audit trail per issue, per session |

> [!IMPORTANT]
> For Janashakthi, you only need to **reconfigure the teams** in Supabase (e.g., "Claims Team", "Policy Support", "Agent Network") and the handoff works immediately.

---

### 3. 📦 Session & Issue Management
- Multi-issue tracking per session ✅
- Priority levels (Critical / High / Normal) ✅
- Issue status lifecycle (`ongoing → solved / not_solved`) ✅
- Persistent storage via Supabase ✅
- Session reset / new session management ✅

---

### 4. 🎤 Voice Input/Output
`voice_handler.py` provides speech-to-text and text-to-speech — useful for older customers who may prefer speaking over typing.

---

### 5. 🖥️ Streamlit UI Framework
The chat interface, sidebar, platform switcher (Email/Slack), and styling system in `ui_components.py` and `styles.css` are fully reusable. Only **branding/copy** needs updating.

---

## 🟡 What Needs to Be Changed (Existing Features, New Domain)

### Change 1 — Replace `instructions.txt` (System Prompt)
**Current:** KAST banking routing tree with Concierge/Tech-Ops/External-Partners/Dev teams  
**Replace with:** Janashakthi insurance knowledge base covering:

```
## Janashakthi Life Insurance PLC — AI Agent Instructions

COMPANY: Janashakthi Life Insurance PLC
WEBSITE: https://www.janashakthi.com/
PRODUCTS: Life insurance, endowment plans, unit-linked plans, term insurance, riders

### ROUTING TEAMS
Level 1 — Policy Helpdesk: General policy questions, premium queries, product info
Level 2 — Claims Team: Claim initiation, document requirements, status updates
Level 3 — Underwriting/Senior Support: Complex cases, large claims, complaints

### POLICY KNOWLEDGE BASE
- [List all policy names, coverage details, premium tables, maturity values]
- [Claim procedures and document checklists per policy type]
- [FAQ: nominee updates, loan against policy, surrender value, etc.]
```

> [!TIP]
> The richer you make `instructions.txt`, the better the RAG responses. Paste the actual product brochures, FAQ documents, and claim guides directly into this file.

---

### Change 2 — Rebrand the Agent (Low Effort)
| What | Where to Change | Current Value | New Value |
|---|---|---|---|
| Agent name | `instructions.txt` + `ui_components.py` line 66 | "Savi" | e.g., "Shakthi" or "Sakhi" |
| Company name | `instructions.txt` + `render_header()` | "KAST" | "Janashakthi Life Insurance" |
| Header title | `ui_components.py` line 37 | "Savi - Slack Support Portal" | "Janashakthi — Insurance Assistant" |
| Bot DM name | `app34_...py` line 1258 | `"Savi Support Bot"` | `"Janashakthi Assistant"` |
| System email | `app34_...py` line 92 | `prageethtestuser@gmail.com` | Janashakthi support email |

---

### Change 3 — Reconfigure Teams in Supabase
The current system reads teams from a `teams` table in Supabase. You need to add Janashakthi's support teams:

| Team Name | Platform | Email / Slack Channel | Keywords |
|---|---|---|---|
| Policy Helpdesk | both | helpdesk@janashakthi.lk | policy, premium, coverage, plan, benefit |
| Claims Team | both | claims@janashakthi.lk | claim, accident, death, hospital, documents |
| Policy Status | email | status@janashakthi.lk | active, lapsed, paid, payment, status |
| Agent Network | both | agents@janashakthi.lk | agent, advisor, branch, meet, visit |

---

### Change 4 — Update Problem Detection Keywords
**File:** `app34_...py`, function `is_problem_description()` (line 1299)

Currently detects generic tech-support keywords. Add insurance-specific ones:

```python
problem_keywords = [
    # existing generic ones...
    'claim', 'policy', 'premium', 'maturity', 'coverage', 'benefit',
    'surrender', 'loan', 'nominee', 'death benefit', 'lapsed',
    'renewal', 'receipt', 'certificate', 'document', 'hospital',
    'accident', 'critical illness', 'policy number', 'how much'
]
```

---

## 🔴 What Needs to Be Built (New Features)

### New Feature 1 — Premium & Benefit Calculator
**ROI:** Very High | **Effort:** Medium (2–3 days)

This is the most impactful new feature. Build it as a **Streamlit sidebar widget** or **inline chat trigger**.

**How to implement:**

```python
# New function: calculator.py or inline in app
def calculate_premium_benefit(policy_type, age, sum_assured, term_years, frequency):
    """
    Simple formula-based calculator for common Janashakthi products.
    Use approximate rate tables — no actuarial models needed.
    """
    # Example: Endowment Plan
    rate_per_1000 = RATE_TABLE[policy_type][age][term_years]
    annual_premium = (sum_assured / 1000) * rate_per_1000
    
    if frequency == 'monthly':
        premium = annual_premium / 12 * 1.03  # modal loading
    elif frequency == 'quarterly':
        premium = annual_premium / 4 * 1.015
    else:
        premium = annual_premium
    
    maturity_value = sum_assured + (sum_assured * 0.04 * term_years)  # simplified bonus
    return premium, maturity_value
```

**UI:** Add a "💰 Calculator" tab in the sidebar. Trigger it in chat when user asks "how much will I get" or "what is the premium."

**Gemini Integration:** When the AI detects a calculator intent, it responds with a structured prompt that the app intercepts and routes to the calculator widget — similar to how JSON routing currently works.

---

### New Feature 2 — Policy Information Assistant (FAQ + Dynamic)
**ROI:** Very High | **Effort:** Low (already 80% done via RAG)

The RAG system + Gemini already handles this. The key steps:

1. **Populate `instructions.txt`** with full product knowledge (policy names, benefits, premiums, riders, exclusions, claim limits). The richer this file, the better.
2. **Add policy lookup by Policy ID:** A simple text pattern match:

```python
# Detect "my policy number is [XXXXXXXX]"
import re

def extract_policy_id(text):
    match = re.search(r'\b[A-Z]{2,3}\d{6,10}\b', text)  # adjust pattern
    return match.group() if match else None

# When policy_id detected → query Supabase policies table or mock API
def get_policy_info(policy_id):
    if supabase_service.use_supabase:
        response = supabase_client.table('policies').select('*').eq('policy_id', policy_id).execute()
        return response.data[0] if response.data else None
    return None  # fallback to FAQ mode
```

3. **Add a Supabase `policies` table** (or use mock data for demo):

| Column | Type | Description |
|---|---|---|
| `policy_id` | text | Unique policy number |
| `holder_name` | text | Policyholder name |
| `plan_name` | text | Product name |
| `status` | text | active / lapsed / matured |
| `premium_amount` | numeric | Monthly/annual premium |
| `sum_assured` | numeric | Death/maturity benefit |
| `next_due_date` | date | Next premium due |
| `commencement_date` | date | Policy start date |

---

### New Feature 3 — Claim Guidance (Step-by-Step Flow)
**ROI:** High | **Effort:** Low (1–2 days)

The existing routing already handles "I want to make a claim" → routes to Claims Team. What's needed is a **structured multi-step conversation flow** before the handoff.

**Implementation approach — state machine extension:**

```python
# Add new state to session_state
# Current states: 'ongoing', 'solved', 'not_solved', 'acknowledged'
# New states: 'claim_guidance_step1', 'claim_guidance_step2', etc.

CLAIM_FLOWS = {
    'death_claim': [
        "I'm sorry for your loss. I'll guide you through the death claim process.",
        "Step 1: You'll need the original policy document. Do you have it?",
        "Step 2: Required documents:\n• Death certificate (original)\n• Claimant's NIC copy\n• Completed claim form\n• Medical records (if applicable)",
        "Step 3: Submit to nearest branch or email claims@janashakthi.lk",
        "Processing time is typically 14 working days.",
        "Would you like me to connect you to our Claims Team now?"
    ],
    'hospital_claim': [...],
    'maturity_claim': [...]
}
```

**Trigger detection in `get_gemini_response()`:** When user says "I want to claim" or "my father passed away" or "I was hospitalized," the AI outputs a special JSON flag:

```json
{"intent": "claim_guidance", "claim_type": "death_claim"}
```

The app intercepts this and starts the guided flow.

---

### New Feature 4 — Policy Status Checker
**ROI:** High | **Effort:** Medium (depends on backend access)

**For demo / MVP (mock data):**

```python
MOCK_POLICIES = {
    "LF123456": {
        "holder": "K. Perera",
        "plan": "Janashakthi Endowment Plan",
        "status": "Active",
        "premium": "Rs. 2,500/month",
        "next_due": "2026-06-01",
        "sum_assured": "Rs. 500,000"
    }
}

def check_policy_status(policy_id):
    return MOCK_POLICIES.get(policy_id.upper(), None)
```

**For production:** Connect to Janashakthi's existing policy management system (if they expose an API or database). The Supabase layer already provides the connection pattern.

**Chat trigger:** When user provides a policy number (detected by regex), automatically call `check_policy_status()` and display results in chat — no AI routing needed for this.

---

## 🗺️ Complete Implementation Roadmap

```mermaid
gantt
    title Janashakthi Agent Conversion Plan
    dateFormat  YYYY-MM-DD
    section Phase 1 — Quick Wins (Week 1)
    Rebrand UI (name, colors, logo)     :a1, 2026-05-05, 1d
    Rewrite instructions.txt            :a2, 2026-05-05, 2d
    Reconfigure Supabase teams          :a3, 2026-05-07, 1d
    Update keywords list                :a4, 2026-05-08, 1d

    section Phase 2 — Core Features (Week 2)
    Policy Information FAQ (RAG)        :b1, 2026-05-11, 2d
    Policy Status Checker (mock)        :b2, 2026-05-11, 2d
    Claim Guidance Flow                 :b3, 2026-05-13, 2d

    section Phase 3 — New Features (Week 3)
    Premium/Benefit Calculator          :c1, 2026-05-18, 3d
    Policy lookup by ID                 :c2, 2026-05-18, 2d
    Supabase policies table             :c3, 2026-05-20, 1d

    section Phase 4 — Polish (Week 4)
    End-to-end testing                  :d1, 2026-05-25, 2d
    Branding & styling                  :d2, 2026-05-25, 2d
    Demo walkthrough                    :d3, 2026-05-27, 1d
```

---

## 📁 Files to Create / Modify

| File | Action | What |
|---|---|---|
| `instructions.txt` | 🔁 **Replace entirely** | Janashakthi policy knowledge base |
| `app34_slack_and_email_with_voice.py` | ✏️ **Modify** | Rebrand, add keywords, add policy lookup trigger |
| `ui_components.py` | ✏️ **Modify** | Rebrand header, add calculator tab |
| `styles.css` | ✏️ **Modify** | Janashakthi colors (blue/gold) |
| `calculator.py` | 🆕 **Create** | Premium & benefit calculator logic |
| `claim_flows.py` | 🆕 **Create** | Step-by-step claim guidance flows |
| `policy_lookup.py` | 🆕 **Create** | Policy status checker (mock + real API) |
| `requirements.txt` | ✏️ **Minor** | No new dependencies needed for MVP |

---

## ⚡ Priority Quick-Start (Start Here)

If you want something running **this week**, do these 4 things:

> [!IMPORTANT]
> **Day 1:** Replace `instructions.txt` with Janashakthi product knowledge → RAG gives you Policy Information Assistant instantly.

> [!IMPORTANT]
> **Day 2:** Update team names in Supabase to Claims, Policy Helpdesk, Agent Network → Human Handoff is live.

> [!TIP]
> **Day 3:** Add insurance keywords to `is_problem_description()` + rename agent to "Shakthi" / company to "Janashakthi" → Full rebrand done.

> [!TIP]
> **Day 4:** Add the mock `MOCK_POLICIES` dict + regex policy ID detection → Policy Status Checker working for demo.

The Premium Calculator and Claim Guidance flow can be Week 2 work.

---

## 🔑 Architecture Diagram (After Conversion)

```mermaid
graph TD
    U[👤 Customer] -->|Chat| A[Janashakthi AI Assistant]
    A --> R[RAG: Policy Knowledge Base]
    A --> C{Intent Detection}
    C -->|Policy Info| FAQ[📋 FAQ Response from RAG]
    C -->|Policy Status| PS[🔍 Policy Status Lookup]
    C -->|Calculator| CALC[💰 Premium/Benefit Calculator]
    C -->|Claim Guidance| CG[📝 Step-by-Step Claim Flow]
    C -->|Complex/Handoff| HO[🤝 Human Handoff]
    HO -->|Slack| ST[Slack: Claims/Policy Teams]
    HO -->|Email| ET[Email: Support Teams]
    ST -->|Reply| A
    ET -->|Reply| A
    A -->|Update| U
    PS --> DB[(Supabase: Policies Table)]
    HO --> DB2[(Supabase: Issues/Sessions)]
```

---

*Generated: 2026-05-03 | Based on analysis of `app34_slack_and_email_with_voice.py` (2595 lines), `instructions.txt`, `ui_components.py`, `voice_handler.py`, `requirements.txt`*
