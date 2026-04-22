# 🔄 KAST Support Bot - Escalation & Priority Flow Diagram

## 📊 Complete Message Processing Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                     USER SENDS MESSAGE                           │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                  STEP 1: MESSAGE TYPE CHECK                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ Is this the FIRST message in conversation?               │  │
│  └────────────┬─────────────────────────────┬───────────────┘  │
│               │ YES                          │ NO                │
│               ▼                              ▼                   │
│    Send Greeting Only          Continue to Analysis             │
│    "Hello! I'm Savi from       (Proceed to Step 2)              │
│     KAST Support..."                                             │
│    ❌ NO JSON OUTPUT                                             │
│    ❌ NO ROUTING                                                 │
└─────────────────────────────────────────────────────────────────┘
                                               │
                                               ▼
┌─────────────────────────────────────────────────────────────────┐
│              STEP 2: PARALLEL ANALYSIS (AI Processing)           │
│                                                                   │
│  ┌─────────────────────────┐    ┌──────────────────────────┐   │
│  │   LEVEL ANALYSIS        │    │   PRIORITY ANALYSIS       │   │
│  │   (Which team?)         │    │   (How urgent?)           │   │
│  └───────────┬─────────────┘    └────────────┬─────────────┘   │
│              │                                 │                 │
│              ▼                                 ▼                 │
│  ┌──────────────────────┐         ┌──────────────────────────┐ │
│  │ Analyze Keywords     │         │ Check Financial Impact   │ │
│  │ Check Complexity     │         │ Check Security Concerns  │ │
│  │ Identify Source      │         │ Check Service Outage     │ │
│  │ (KAST vs Partner)    │         │ Check Account Access     │ │
│  └──────────────────────┘         └──────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                 STEP 3: ROUTING DECISION TREE                    │
│                                                                   │
│                  Is it General Question?                         │
│                          │                                        │
│          ┌───────YES─────┴─────NO─────┐                         │
│          ▼                              ▼                        │
│   ROUTE TO LEVEL 1              Is it Technical Issue?           │
│   ┌──────────────┐                     │                        │
│   │  CONCIERGE   │        ┌────YES─────┴────NO────┐             │
│   │ #concierge   │        ▼                        ▼            │
│   │              │   Determine Source        Complex/Dev?       │
│   │ Priority: 1-3│        │                        │            │
│   └──────────────┘        │                  ┌─────YES─────┐    │
│                           │                  ▼              │    │
│            ┌──────────────┴──────────┐  ROUTE TO LEVEL 3   │    │
│            ▼                          ▼  ┌──────────────┐  │    │
│    KAST Platform Issue?    External Partner Issue?  │      DEV         │  │    │
│            │                          │  │  #dev        │  │    │
│      ┌─────YES─────┐        ┌────YES─┴──┤              │  │    │
│      ▼             │        ▼            │ Priority: 1-3│  │    │
│  ROUTE TO LEVEL 2A │  ROUTE TO LEVEL 2B └──────────────┘  │    │
│  ┌──────────────┐  │  ┌──────────────┐                    │    │
│  │  TECH-OPS    │  │  │ EXTERNAL-    │                    │    │
│  │  #tech-ops   │  │  │ PARTNERS     │                    │    │
│  │              │  │  │ #external-   │                    │    │
│  │ Priority: 1-3│  │  │  partners    │                    │    │
│  └──────────────┘  │  │              │                    │    │
│                    │  │ Priority: 1-3│◄───────────────────┘    │
│                    │  └──────────────┘                          │
│                    │                                             │
│                    └─────────────────────────────────────────────┤
│                                                                   │
│  WHEN IN DOUBT: Default to Level 1 (Concierge)                  │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│           STEP 4: PRIORITY ASSIGNMENT (RESPONSE TIME)            │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ PRIORITY 1 - CRITICAL 🔴 (Answer within 1 hour)          │  │
│  │ • Cannot access funds / Unauthorized transactions         │  │
│  │ • Account completely locked                               │  │
│  │ • Security breach / Fraud alerts                          │  │
│  │ • Platform down / Critical service outage                 │  │
│  │ • Money stuck in failed transaction                       │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ PRIORITY 2 - HIGH 🟡 (Answer within 24 hours)            │  │
│  │ • Feature malfunctions / Non-critical bugs                │  │
│  │ • KYC verification delayed                                │  │
│  │ • Card delivery delays                                    │  │
│  │ • External partner integration issues                     │  │
│  │ • Transaction processing delays (money not stuck)         │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ PRIORITY 3 - NORMAL 🟢 (Answer within 2 days)            │  │
│  │ • General how-to questions                                │  │
│  │ • Product information inquiries                           │  │
│  │ • Account setup questions                                 │  │
│  │ • Feature explanations                                    │  │
│  │ • Minor UI glitches                                       │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  RULE: When in doubt, choose HIGHER priority (safer)            │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              STEP 5: JSON OUTPUT + USER RESPONSE                 │
│                                                                   │
│  Generate JSON with:                                             │
│  {                                                                │
│    "team_name": "Concierge/Tech-Ops/External-Partners/Dev",     │
│    "slack_channel": "#concierge/#tech-ops/#external-partners/...",│
│    "summary": "Brief issue description",                         │
│    "level": 1/2/3,                                               │
│    "priority": 1/2/3,  ← ALWAYS INCLUDED                        │
│    "sub_team": "tech-ops/external-partners" (if Level 2),       │
│    "partner_name": "Partner name" (if External-Partners)         │
│  }                                                                │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ RESPONSE FORMAT (3 PARTS):                               │  │
│  │                                                            │  │
│  │ 1️⃣ FRIENDLY INTRO                                         │  │
│  │    "I understand you're having trouble with [issue]..."   │  │
│  │                                                            │  │
│  │ 2️⃣ TEAM NOTIFICATION                                      │  │
│  │    "✅ I've notified [Team Name] - Issue: [ID]..."        │  │
│  │    (Use [ID] as placeholder, NOT session_id)             │  │
│  │                                                            │  │
│  │ 3️⃣ CONTACT INFO REQUEST (if not provided)                │  │
│  │    "💬 Want real-time updates? Provide your Slack ID!"   │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│            STEP 6: ISSUE CREATED & TEAM NOTIFIED                 │
│                                                                   │
│  System Actions:                                                 │
│  • Creates issue in database (Issue ID: I001, I002, etc.)       │
│  • Sends notification to team's Slack channel                   │
│  • Includes priority indicator (🔴/🟡/🟢)                       │
│  • Stores user contact info if provided                         │
│  • Sets response time expectation based on priority             │
└─────────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   TEAM WORKING ON ISSUE                          │
│                                                                   │
│  Team can:                                                       │
│  • Reply in Slack thread                                        │
│  • Click status buttons (✅ Solved, 📊 In Progress, etc.)       │
│  • Request more information                                     │
│  • Escalate to another team                                     │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔼 ESCALATION FLOW DIAGRAM

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        ESCALATION PATHWAYS                                   │
│                                                                               │
│                                                                               │
│                         ┌──────────────────┐                                │
│                         │   LEVEL 1        │                                │
│                         │   CONCIERGE      │                                │
│                         │   #concierge     │                                │
│                         └────────┬─────────┘                                │
│                                  │                                           │
│              ┌───────────────────┴────────────────┐                         │
│              │                                     │                         │
│     Issue is Technical                   Issue is Technical                 │
│     (KAST Platform)                      (External Partner)                 │
│              │                                     │                         │
│              ▼                                     ▼                         │
│   ┌──────────────────┐                 ┌──────────────────┐                │
│   │   LEVEL 2A       │◄────────┐       │   LEVEL 2B       │                │
│   │   TECH-OPS       │         │       │   EXTERNAL-      │                │
│   │   #tech-ops      │    Redirect     │   PARTNERS       │                │
│   │                  │    (Wrong Team) │   #external-     │                │
│   │ Can handle:      │         │       │    partners      │                │
│   │ • App crashes    │         │       │                  │                │
│   │ • KAST system    │         └───────┤ Can handle:      │                │
│   │   errors         │      Redirect   │ • Auth0 issues   │                │
│   │ • Platform bugs  │   (Wrong Team)  │ • Sumsub KYC     │                │
│   │ • DB issues      │                 │ • Twilio SMS     │                │
│   └────────┬─────────┘                 │ • Card issuers   │                │
│            │                            │ • Crypto partners│                │
│            │                            └────────┬─────────┘                │
│            │                                     │                           │
│            │              Both teams can escalate│                           │
│            │              if issue too complex   │                           │
│            │                                     │                           │
│            └──────────────┬──────────────────────┘                          │
│                           │                                                  │
│                           ▼                                                  │
│                ┌──────────────────┐                                         │
│                │   LEVEL 3        │                                         │
│                │   DEV            │                                         │
│                │   #dev           │                                         │
│                │                  │                                         │
│                │ Can handle:      │                                         │
│                │ • Complex bugs   │                                         │
│                │ • DB corruption  │                                         │
│                │ • Security flaws │                                         │
│                │ • Feature dev    │                                         │
│                │ • Architecture   │                                         │
│                └──────────────────┘                                         │
│                         │                                                    │
│                         ▼                                                    │
│                  FINAL RESOLUTION                                           │
│                  (No further escalation)                                    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Escalation Triggers:

**Level 1 → Level 2A (Tech-Ops):**
- User reports KAST app crash, platform error, system bug
- Concierge cannot resolve with basic account checks
- Issue appears to be KAST internal technical problem

**Level 1 → Level 2B (External-Partners):**
- User reports KYC stuck, SMS not received, email delays
- Issue clearly involves external partner (Auth0, Sumsub, Twilio, etc.)
- Concierge identifies partner-related problem

**Level 2A ↔ Level 2B (Redirect):**
- Tech-Ops discovers issue is actually partner-side (e.g., card issuer problem)
- External-Partners discovers issue is actually KAST platform-side
- Teams coordinate and redirect to correct team

**Level 2 → Level 3 (Dev):**
- Issue requires code changes or database repairs
- Complex multi-system failure
- Security vulnerability discovered
- Feature request requiring development
- Tech-Ops or External-Partners cannot resolve with existing tools

---

## 📋 ESCALATION RESPONSE EXAMPLES

### Example 1: Concierge → Tech-Ops

**User:** "The KAST app crashes every time I open transaction history"

**Concierge Team Reply in Slack:**
```
"Escalating to Tech-Ops for KAST system investigation. 
Issue appears to be app-side crash, not user account issue."
```

**Bot Action:**
- Creates new issue for Tech-Ops team
- Sends notification: "🔼 Your issue has been escalated to Tech-Ops for advanced support. Issue: I007. They'll continue from where Concierge left off!"

---

### Example 2: Tech-Ops → External-Partners (Redirect)

**Initial Route:** Tech-Ops (card transaction issue)

**Tech-Ops Team Reply:**
```
"Redirecting to External-Partners - appears to be REAP card issuer 
issue, not KAST platform problem. Card authorization declined by issuer."
```

**Bot Action:**
- Creates new issue for External-Partners
- Notifies user: "🔄 Your issue has been redirected to External-Partners team for REAP card issuer investigation. Issue: I008."

---

### Example 3: External-Partners → Dev (Escalation)

**User:** "KYC verification keeps failing with strange error code"

**External-Partners Team Reply:**
```
"Escalating to Dev - Sumsub integration returning unexpected error codes. 
May require API integration debugging or webhook investigation."
```

**Bot Action:**
- Creates new issue for Dev team
- Notifies user: "🔼 Your issue has been escalated to Development Team for deep technical investigation. Issue: I009. Our engineers will review the integration issue!"

---

## ⏱️ PRIORITY IMPACT ON ESCALATION

```
┌───────────────────────────────────────────────────────────────┐
│  PRIORITY 1 (🔴 CRITICAL) - 1 HOUR RESPONSE TIME              │
│                                                                 │
│  Escalation is IMMEDIATE:                                      │
│  • Team has max 30 minutes to assess                          │
│  • If cannot resolve → escalate within 30 minutes             │
│  • Dev team gets immediate notification                       │
│  • User gets hourly updates                                   │
│                                                                 │
│  Example: "Cannot access $10,000 in account"                  │
│  Concierge (15 min check) → Tech-Ops (30 min investigation)  │
│  → Dev (immediate fix) = Total < 1 hour                       │
└───────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────┐
│  PRIORITY 2 (🟡 HIGH) - 24 HOUR RESPONSE TIME                │
│                                                                 │
│  Escalation is MEASURED:                                       │
│  • Team has 4-8 hours to investigate                          │
│  • If cannot resolve → escalate within 12 hours              │
│  • User gets daily updates                                    │
│                                                                 │
│  Example: "KYC pending for 3 days"                            │
│  Concierge (2 hours) → External-Partners (12 hours with      │
│  Sumsub coordination) → Resolved within 24 hours              │
└───────────────────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────────────────┐
│  PRIORITY 3 (🟢 NORMAL) - 2 DAY RESPONSE TIME                │
│                                                                 │
│  Escalation is PATIENT:                                        │
│  • Team has 1 day to investigate                              │
│  • If cannot resolve → escalate within 24-36 hours           │
│  • User gets updates every 2 days                             │
│                                                                 │
│  Example: "How do I stake SOL?"                               │
│  Concierge handles (provides instructions) = Resolved at      │
│  Level 1, no escalation needed                                │
└───────────────────────────────────────────────────────────────┘
```

---

## 🎯 KEY TAKEAWAYS

1. **Message Analysis is Parallel**: Level determination and priority assignment happen simultaneously
2. **Priority is Hidden from User**: Users never see "Priority 1/2/3" in chat - it's only for internal team notifications
3. **Escalation is Flexible**: Teams can escalate UP or redirect SIDEWAYS between Level 2 teams
4. **Default is Safe**: When uncertain, start at Level 1 (Concierge) and let natural escalation occur
5. **[ID] is Placeholder**: Always use `[ID]` in responses, system replaces with actual issue ID (I001, I002, etc.)
6. **Contact Info Check**: Always verify if user has provided Slack ID/email before asking again
7. **Response Structure is Mandatory**: Every routing response MUST have: Friendly intro + Team notification + Contact request (if needed)


