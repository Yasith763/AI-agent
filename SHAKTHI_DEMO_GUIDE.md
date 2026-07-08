# 🤖 Shakthi — Janashakthi Insurance AI Assistant
## Complete Feature Demo Guide

> **POC Version** · Built with Streamlit + Google Gemini 2.5 Flash + RAG  
> **Run Command:** `streamlit run main/app34_slack_and_email_with_voice.py`

---

## 📋 Table of Contents

1. [Platform Switching (Email / Slack)](#1-platform-switching-email--slack)
2. [Smart Greeting & Identity](#2-smart-greeting--identity)
3. [RAG-Powered Plan Knowledge Base](#3-rag-powered-plan-knowledge-base)
4. [Quick Questions (FAQ Panel)](#4-quick-questions-faq-panel)
5. [Policy ID Lookup & Rich Cards](#5-policy-id-lookup--rich-cards)
6. [Interactive Claim Guidance (Claim Flows)](#6-interactive-claim-guidance-claim-flows)
7. [3-Level Team Routing & Escalation](#7-3-level-team-routing--escalation)
8. [Priority Classification & SLAs](#8-priority-classification--slas)
9. [Insurance Calculator](#9-insurance-calculator)
10. [Voice Input & Voice Responses](#10-voice-input--voice-responses)
11. [RAG Inspector (Debug Panel)](#11-rag-inspector-debug-panel)
12. [Context-Aware Follow-Up](#12-context-aware-follow-up)
13. [🎯 Recommended 10-Minute Demo Script](#-recommended-10-minute-demo-script)
14. [⚙️ Technical Stack & Project Structure](#%EF%B8%8F-technical-stack--project-structure)

---

## 1. Platform Switching (Email / Slack)

### What it does
Shakthi supports two main notification channels: **Email** and **Slack**. The sidebar selector allows toggling the live system channel.
* **Email Platform**: Requires user email. Routing outputs JSON with `"email"` destinations (e.g., `helpdesk@janashakthi.lk`).
* **Slack Platform**: Requires user Slack ID. Routing outputs JSON with `"slack_channel"` targets (e.g., `#policy-helpdesk`).

### How to Demo
1. **Switch to Email Mode**:
   * Click **📧 Email Support** in the sidebar.
   * Notice the status text in the top-right updates to show "Email needed" (or "Email set" if previously entered).
   * Type in the chat: `How do I change my policy address?`
   * Shakthi will explain that she's connecting you to the Policy Helpdesk and asks: *"Could you share your email address?"*
   * Type: `testuser@gmail.com`
   * Watch the sidebar status update instantly to `✓ Email set`.
2. **Switch to Slack Mode**:
   * Click **💬 Slack Support** in the sidebar.
   * The status changes to "Slack ID needed".
   * Ask the same or a different question. Shakthi will now request your Slack username/ID instead of email.
   * Enter a Slack ID (e.g. `@john_doe`). The status updates to `✓ Slack ID set`.

---

## 2. Smart Greeting & Identity

### What it does
Shakthi greets users warmly and identifies herself as the Janashakthi Life Insurance assistant. Crucially, basic greetings (e.g., "Hi", "Hello") **do not trigger JSON routing or ask for contact details**, providing a clean, human-like starting experience.

### How to Demo
Type any greeting in the chat:
```text
Hello
```
or
```text
Hey Shakthi, good morning!
```
**Expected Response:**
> "Hello! 😊 I'm Shakthi, your Janashakthi Life Insurance assistant. How can I help you today?"  
*(No backend JSON ticket is rendered, and no contact information is requested.)*

---

## 3. RAG-Powered Plan Knowledge Base

### What it does
Shakthi leverages semantic vector search to find specific answers from 6 text documents containing insurance rules, plans, claims, and benefits.

| Knowledge File | Covers |
| :--- | :--- |
| `plan_endowment.txt` | Endowment plans, bonus accumulation, surrender rules, and maturity details |
| `plan_term_life.txt` | Term insurance plans, benefits, pure protection rules |
| `plan_ulip.txt` | Unit-Linked Insurance Plans (ULIPs), fund choices, and premium structures |
| `plan_childrens_and_savings.txt` | Savings policies, children's educational plans, premium waiver benefits |
| `faq_claims.txt` | Requirements, timelines, and procedures for claims |
| `faq_riders_premiums_benefits.txt` | Optional riders (e.g. Critical Illness), grace periods, reinstatement windows |

### How to Demo
Ask a specific product question to trigger RAG search:
```text
What happens to a children's savings plan if the parent passes away?
```
**Expected Response:**
Shakthi reads from `plan_childrens_and_savings.txt` and explains the **Premium Waiver Benefit**:
> The policy remains active, all future premiums are waived (paid by Janashakthi), and the child still receives the full maturity benefit at the end of the term.

---

## 4. Quick Questions (FAQ Panel)

### What it does
An FAQ panel in the sidebar provides **8 clickable buttons** containing frequent inquiries. Clicking any button immediately submits that query to the chat feed without requiring typing.

### How to Demo
Click any of the following buttons in the sidebar under **"📋 Quick Questions"**:
* 🏦 **What is an Endowment Plan?** (RAG retrieval answer)
* 🔍 **Check my policy status** (Triggers prompt asking for policy ID)
* 💰 **What is surrender value?** (Explains surrender calculations)
* 📅 **How to reinstate a lapsed policy?** (Details grace periods and windows)
* 🏥 **What documents for a hospital claim?** (Triggers step-by-step claims flow)

---

## 5. Policy ID Lookup & Rich Cards

### What it does
When a user provides a policy ID matching the pattern of **`LF` + 6 digits** (e.g., `LF123456`), Shakthi bypasses normal LLM generation, fetches the status from a mock database, and displays a beautifully styled HTML/CSS Policy Status Card.

### Mock Database Accounts
Use these exact policy numbers to test different account statuses:
* **`LF123456`** — **Active** | Holder: K. Perera | Janashakthi Endowment Plan (20-year)
* **`LF345678`** — **Lapsed** | Holder: S. Silva | Janashakthi Savings Plan (10-year)
* **`LF901234`** — **Matured** | Holder: R. Shakthisinghe | Janashakthi Children's Education Plan
* **`LF111111`** — **Active** | Holder: N. Wickramasinghe | Unit-Linked Plan (Balanced Fund)
* **`LF222222`** — **Lapsed** | Holder: A. Gunawardena | Term Insurance Plan (15-year)
* **`LF789012`** — **Active** | Holder: P. Fernando | Term Life Plan (15-year)

### How to Demo
1. Type:
   ```text
   Can you check policy LF123456?
   ```
2. **Expected Response:** Shakthi outputs a card containing:
   * Policyholder Name & Number
   * Status Tag: `✅ Active` (green)
   * Sum Assured, Monthly Premium, Next Due Date, and Nominee details.
3. Type:
   ```text
   Check status for LF345678
   ```
4. **Expected Response:** Shakthi displays the card with status `⚠️ Lapsed` (red) and adds:
   * *"This policy is lapsed. I can guide you on reinstatement options."*

---

## 6. Interactive Claim Guidance (Claim Flows)

### What it does
If the user indicates they want to make a claim (Death, Hospitalization, Maturity, or Critical Illness), Shakthi initiates an **interactive step-by-step guidance flow**. Instead of dumping all instructions at once, she leads the user through the process, prompting them at each stage.

### How to Demo
1. **Trigger the flow**:
   ```text
   My father passed away last week. He had a policy and I need to file a claim.
   ```
2. **Step 1 (Empathy & Prerequisite)**:
   Shakthi responds: *"I'm deeply sorry for your loss. I'm here to guide you through the death benefit claim process. First, do you have the original policy document at hand?"*
3. **Step 2 (Documents Checklist)**:
   Reply: `Yes, I do.`  
   Shakthi responds with a checklist of required files (death certificate, claimant's NIC, death claim form, etc.).
4. **Step 3 (Submission Methods)**:
   Reply: `Got it. How do I submit them?`  
   Shakthi outlines channels: visiting a branch, emailing `claims@janashakthi.lk`, or mailing the physical forms.
5. **Step 4 (Escalation Prompt)**:
   Reply: `Okay, what are the next steps?`  
   Shakthi describes the verification timelines and asks: *"Would you like me to connect you directly with our Claims Team for personal assistance?"*
6. **Ticket Routing**:
   Reply: `Yes, please.`  
   Shakthi completes the flow, issues a Level 2 ticket to the Claims Team, and flags it as **Priority 1 (Critical)**.

---

## 7. 3-Level Team Routing & Escalation

### What it does
Shakthi analyzes user inquiries and automatically categorizes them into one of three support tiers, printing a structured notification ticket (Slack channel or email route) in the UI.

```
┌────────────────────────────────────────────────────────┐
│               SUPPORT LEVEL PIPELINE                   │
├────────────────────────────────────────────────────────┤
│  LEVEL 1: Policy Helpdesk (General plans, premiums)   │
│  LEVEL 2: Claims Team (Death, Hospitalization claims)  │
│  LEVEL 3: Senior Support (Disputes, Appeals, Complaints)│
└────────────────────────────────────────────────────────┘
```

### How to Demo
* **Level 1 Route**:
  ```text
  How do I change the nominee on my plan?
  ```
  → *Routes to Policy Helpdesk (#policy-helpdesk / helpdesk@janashakthi.lk)*
* **Level 2 Route**:
  ```text
  I want to submit bills for my hospitalization.
  ```
  → *Routes to Claims Team (#claims-team / claims@janashakthi.lk)*
* **Level 3 Route**:
  ```text
  My claim was rejected and I want to appeal the decision.
  ```
  → *Routes to Senior Support (#senior-support / support@janashakthi.lk)*

---

## 8. Priority Classification & SLAs

### What it does
Every ticket is automatically assigned a priority level from 1 to 3 with corresponding service-level agreements (SLAs).

| Priority | Description | SLA | Examples |
| :--- | :--- | :--- | :--- |
| **🔴 Priority 1** | Critical / Urgent | **1 Hour** | Death claim, active hospitalization, urgent payment failure |
| **🟡 Priority 2** | High | **24 Hours** | Lapsed policies, submitted claim status follow-ups |
| **🟢 Priority 3** | Normal | **2 Days** | Plan comparisons, nominee documentation questions, FAQ |

### How to Demo
Observe the priority field in the JSON ticket output for these prompts:
1. `What is the surrender value of an endowment plan?` → **Priority 3** (Normal)
2. `My policy lapsed 2 weeks ago and I need to reinstate it` → **Priority 2** (High)
3. `I'm in the ICU right now and need to submit medical bills` → **Priority 1** (Critical)

---

## 9. Inline Insurance Calculator

### What it does
When a user asks about returns, payouts, or calculates premiums, Shakthi performs **live interactive premium and maturity calculations directly in the chat**. She will automatically prompt the user for any missing parameters (like Age, Policy Term, or Sum Assured) and then output a beautiful summary card with the final calculated estimate. 
*(The sidebar widget also slides open as an alternative tool).*

### How to Demo
1. Ask in chat:
   ```text
   How much would a Rs. 500,000 policy cost?
   ```
2. **Expected Behavior**: Shakthi detects the calculator intent but notices missing information. She responds:
   > "I'd be happy to calculate your premium! To give you an accurate estimate, could you please tell me your age and the policy term in years?"
3. Reply with your age:
   ```text
   my age is 30, I want an endowment plan
   ```
4. Shakthi tracks the parameters and asks for the remaining missing detail:
   > "Thanks! Just one more thing — could you share the policy term in years?"
5. Reply with just the number:
   ```text
   20
   ```
6. **Expected Output**: Shakthi parses the context and outputs a rich HTML calculation card in the chat showing:
   * Policy Details Used (30 yrs, Rs. 500k, 20 yrs)
   * Premium Estimate (Monthly & Annual)
   * Accumulated Bonuses & Estimated Maturity Payout

---
# Change for testing purpose 

## 10. Voice Input & Voice Responses

### What it does
Shakthi supports fully hands-free interaction:
* **Microphone Input**: Speak questions directly using web/desktop audio capture.
* **Audio Upload**: Upload pre-recorded `.wav`, `.mp3`, or `.m4a` files.
* **Voice Readback (TTS)**: Reads response messages out loud.

### How to Demo
1. Check the **🔊 Read replies aloud** checkbox under the voice section.
2. Click **🎤 Voice Input**. Speak clearly: *"Tell me about Unit Linked Plans."*
3. Watch Shakthi transcribe the text, post it to the feed, and read the generated explanation back aloud.
4. Try uploading an audio file using the **📁 Upload Audio** box to see instant transcription and processing.

---

## 11. RAG Inspector (Debug Panel)

### What it does
A built-in debugging panel located at the bottom of the sidebar. It displays live metrics (indexed chunks, source files) and allows you to test vector searches in real-time.

### How to Demo
1. Expand the **🔍 RAG INSPECTOR** section at the bottom of the sidebar.
2. Observe the current index size (e.g., *6 files, ~150 chunks*).
3. Under **🧪 LIVE QUERY TEST**, type:
   ```text
   critical illness conditions
   ```
4. Click **Search**.
5. Observe the top-scoring chunks retrieved, their cosine similarity values (e.g., `0.78`), and the file source (`faq_riders_premiums_benefits.txt`).

---

## 12. Context-Aware Follow-Up

### What it does
Shakthi keeps track of the active policy number and the last 3 turns of conversation, allowing seamless conversational follow-ups.

### How to Demo
1. Ask about a policy:
   ```text
   Check status for LF123456
   ```
2. Shakthi displays the card for the 20-year Endowment plan.
3. Follow up with:
   ```text
   Can I get a loan against this?
   ```
   *Shakthi remembers the plan type is an Endowment policy and answers based on endowment loan eligibility rules.*
4. Follow up with:
   ```text
   What riders can I attach to it?
   ```
   *Shakthi answers with applicable riders for the endowment plan.*

---

## 🎯 Recommended 10-Minute Demo Script

Follow this sequence for the ultimate feature showcase:

| Time | Action | Feature Shown | Expected Reaction / Notes |
| :--- | :--- | :--- | :--- |
| **0:00** | Open the Streamlit App | Premium Dark UI | Point out the modern, dark glassmorphism layout and custom styled components. |
| **0:30** | Type `Hello` | Smart Greeting | Welcomes the user cleanly. No backend routing tags are outputted. |
| **1:00** | Click FAQ Button: `🏦 What is an Endowment Plan?` | FAQ Auto-submit & RAG | Shows fast, automated RAG search of the policy text documents. |
| **2:00** | Type: `Show details for policy LF345678` | Policy Cards | Shows the styled Red Card for a `Lapsed` policy. |
| **3:00** | Type: `How do I reinstate it?` | Contextual Follow-up | Shakthi remembers policy context and explains how to activate a lapsed account. |
| **4:00** | Type: `How much will I get at maturity?` | Insurance Calculator | Trigger word auto-opens the sidebar calculator. Perform a quick calculation. |
| **5:30** | Type: `My husband passed away. I need to make a claim.` | Interactive Claim Flow | Showcases the empathetic multi-step claim guide. Reply through steps 1-4. |
| **7:30** | Complete Claim Flow (Yes to connect) | Team Routing & SLAs | Shows Level 2 Claims Team ticket creation with **Priority 1 (Critical)** status. |
| **8:30** | Open **RAG Inspector** in the sidebar | Debug Panel | Type `reinstatement period` to show cosine similarity scores and vector matching. |
| **9:30** | Switch Platform to Slack in sidebar | Platform Switching | Shows dynamic changes in contact requests and Slack ticket format. |

---

## ⚙️ Technical Stack & Project Structure

### Backend & AI Components
* **Framework**: Streamlit (custom HSL color palette, custom CSS)
* **LLM**: Google Gemini 2.5 Flash
* **Vector Embeddings**: `sentence-transformers/all-MiniLM-L6-v2` (runs locally, 384-dimensions)
* **Vector Similarity**: Cosine Similarity via NumPy
* **Voice STT**: SpeechRecognition library (Speech-to-Text)
* **Voice TTS**: Pyttsx3 / gTTS (Text-to-Speech)
* **Database**: Supabase client connection (optional backend store)

### Project Directory Layout
```text
AI-agent/
│
├── main/
│   ├── app34_slack_and_email_with_voice.py   # Main Streamlit Application
│   ├── ui_components.py                       # Glassmorphism HTML/CSS blocks & panels
│   ├── styles.css                             # Custom stylesheet for Streamlit overrides
│   ├── policy_lookup.py                       # Policy pattern check & Mock policy DB
│   ├── claim_flows.py                         # Multi-step conversational claim states
│   ├── calculator.py                          # Premium & Maturity calculation logic
│   ├── voice_handler.py                       # STT / TTS operations
│   ├── instructions.txt                       # Agent system prompt & routing rules
│   │
│   └── knowledge_base/                        # RAG Plain-text reference library
│       ├── plan_endowment.txt
│       ├── plan_term_life.txt
│       ├── plan_ulip.txt
│       ├── plan_childrens_and_savings.txt
│       ├── faq_claims.txt
│       └── faq_riders_premiums_benefits.txt
│
└── md files/                                  # Under-the-hood developer manuals
    ├── HOW_RAG_SYSTEM_WORKS.md
    ├── HOW_EMAIL_SYSTEM_WORKS.md
    ├── HOW_SLACK_SYSTEM_WORKS.md
    └── HOW_VOICE_INTEGRATION_WORKS.md
```
