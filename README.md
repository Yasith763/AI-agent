# 🏦 Shakthi — Janashakthi Life Insurance AI Assistant

> An intelligent, multi-channel customer support chatbot for **Janashakthi Life Insurance PLC**, powered by **Google Gemini AI** with RAG (Retrieval-Augmented Generation), voice support, policy lookup, guided claim flows, and a premium calculator.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red?logo=streamlit)
![Gemini](https://img.shields.io/badge/Google_Gemini-AI-orange?logo=google)
![Supabase](https://img.shields.io/badge/Supabase-Database-green?logo=supabase)
![Slack](https://img.shields.io/badge/Slack-Integration-purple?logo=slack)

---

## ✨ Features

### 🤖 AI-Powered Conversations
- **Google Gemini AI** for natural language understanding and response generation
- **RAG (Retrieval-Augmented Generation)** — searches `instructions.txt` knowledge base using semantic similarity to provide contextually accurate answers
- Deep insurance domain knowledge: products, premiums, claims, benefits, riders

### 📋 3-Level Support Routing
Automatically routes customers to the right team based on their query:

| Level | Team | Handles | Priority |
|-------|------|---------|----------|
| 1 | **Policy Helpdesk** | General inquiries, product info, premium queries, account updates | Normal (3) |
| 2 | **Claims Team** | Death claims, hospital claims, maturity payouts, claim status | High (1-2) |
| 3 | **Senior Support** | Complaints, disputes, claim appeals, regulatory matters | Varies |

### 🔍 Policy Status Checker
- Automatically detects policy numbers (e.g. `LF123456`) in chat messages
- Looks up policy status from Supabase database (with mock data fallback for demos)
- Displays a rich, styled **policy info card** in the chat showing: status, plan, sum assured, premium, next due date, maturity date, and nominee

### 📝 Guided Claim Flows
Step-by-step guided conversations for 4 claim types:
- ☠️ **Death Claims** — document checklist, submission guide, processing timeline
- 🏥 **Hospital/Medical Claims** — discharge summary, bills, 30-day submission rule
- 🏁 **Maturity Claims** — payout documents, bank details, timeline
- 💙 **Critical Illness Claims** — specialist reports, priority processing

After the final step, automatically creates a **Claims Team issue** and sends the team notification.

### 💬 Multi-Channel Support
| Platform | How It Works |
|----------|-------------|
| **Email** | Routes issues via Gmail SMTP/IMAP; monitors for team replies every 30 seconds |
| **Slack** | Posts interactive Slack messages with ✅ Acknowledge / 📊 In Progress / ❌ Cannot Resolve buttons; sends team replies via DM |

### 🎙️ Voice Support
- **Speech-to-Text** input (via `SpeechRecognition` + PyAudio microphone)
- **Text-to-Speech** responses (via `gTTS` online or `pyttsx3` offline)
- Toggle voice responses on/off per session

### 💰 Premium & Benefit Calculator
Sidebar calculator for estimating insurance premiums:
- **Endowment Plan** — premium + estimated maturity value with bonus
- **Term Life Plan** — pure protection premium
- Supports Monthly / Quarterly / Half-yearly / Annual frequencies
- Configurable: age, term, sum assured

### 🎨 Premium UI
- Dark mode with Janashakthi's **Deep Blue (#003B8E)** and **Gold (#C8A84B)** brand palette
- Animated agent avatar, glassmorphism-style cards, smooth micro-animations
- Responsive chat bubbles with timestamps
- Google Fonts (Inter)

---

## 🏗️ Project Structure

```
AI agent/
├── main/
│   ├── app34_slack_and_email_with_voice.py  # 🧠 Main application (core logic)
│   ├── ui_components.py                      # 🎨 All Streamlit UI rendering
│   ├── styles.css                            # 🎨 Custom CSS theme
│   ├── instructions.txt                      # 📖 Shakthi's knowledge base (RAG source)
│   ├── policy_lookup.py                      # 🔍 Policy ID detection & status lookup
│   ├── claim_flows.py                        # 📝 Step-by-step claim guidance flows
│   ├── calculator.py                         # 💰 Premium & benefit calculator
│   ├── voice_handler.py                      # 🎙️ STT/TTS voice features
│   ├── requirements.txt                      # 📦 Python dependencies
│   ├── .env.example                          # ⚙️ Environment variable template
│   └── .env                                  # 🔐 Your secrets (do NOT commit!)
├── md files/
│   └── janashakthi_gap_analysis.md          # 📊 Feature gap analysis document
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- A Gmail account with [App Password](https://myaccount.google.com/apppasswords) enabled
- A [Slack App](https://api.slack.com/apps) with `chat:write`, `im:write`, `users:read` scopes
- A [Supabase](https://supabase.com) project
- A [Google AI Studio](https://aistudio.google.com/app/apikey) API key

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/AI-agent.git
cd "AI agent"
```

### 2. Create & Activate a Virtual Environment

```bash
# Create the virtual environment
python -m venv venv
```

**Activate it:**

```powershell
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
```

```bash
# Windows (Command Prompt)
venv\Scripts\activate.bat

# macOS / Linux
source venv/bin/activate
```

> ✅ You'll see `(venv)` at the start of your terminal prompt when it's active.
> 
> ⚠️ **Windows PowerShell tip:** If you get an execution policy error, run:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### 3. Install Dependencies
```bash
pip install -r main/requirements.txt
```

> **Note on PyAudio (Windows):** If `pip install PyAudio` fails, download the matching `.whl` from [Christoph Gohlke's site](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio) and install manually.

### 4. Configure Environment Variables
```bash
cp main/.env.example main/.env
```

Edit `main/.env` and fill in your credentials:
```env
GEMINI_API_KEY=your_gemini_api_key_here
SYSTEM_PASSWORD=your_gmail_app_password_here
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token-here
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your_supabase_anon_key_here
```

### 5. Set Up Supabase Tables
Create the following tables in your Supabase project:

```sql
-- Teams table (routing destinations)
CREATE TABLE teams (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  team_name TEXT NOT NULL,
  email TEXT,
  slack_channel TEXT,
  keywords TEXT[],
  platform TEXT DEFAULT 'both'
);

-- Insert Janashakthi teams
INSERT INTO teams (team_name, email, slack_channel, keywords, platform) VALUES
('Policy Helpdesk', 'helpdesk@janashakthi.lk', '#policy-helpdesk',
 ARRAY['policy','premium','coverage','plan','benefit','renewal','receipt'], 'both'),
('Claims Team', 'claims@janashakthi.lk', '#claims-team',
 ARRAY['claim','death','hospital','accident','maturity','critical illness'], 'both'),
('Senior Support', 'support@janashakthi.lk', '#senior-support',
 ARRAY['complaint','dispute','rejected','appeal','escalate','regulatory'], 'both');

-- Issues table (active support tickets)
CREATE TABLE issues (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  issue_id TEXT UNIQUE NOT NULL,
  session_id TEXT,
  description TEXT,
  team_id UUID REFERENCES teams(id),
  platform TEXT,
  priority INTEGER DEFAULT 2,
  status TEXT DEFAULT 'ongoing',
  user_email TEXT,
  user_slack_id TEXT,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- Chat messages (conversation history)
CREATE TABLE chat_messages (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  session_id TEXT,
  role TEXT,
  message TEXT,
  platform TEXT,
  team_name TEXT,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Policies table (for Policy Status Checker)
CREATE TABLE policies (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  policy_id TEXT UNIQUE NOT NULL,
  holder_name TEXT,
  plan_name TEXT,
  status TEXT,
  premium_amount TEXT,
  sum_assured TEXT,
  next_due_date TEXT,
  commencement_date TEXT,
  maturity_date TEXT,
  nominee TEXT
);
```

### 6. Run the Application

Make sure your virtual environment is active (you should see `(venv)` in the terminal), then run:

```powershell
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
streamlit run main/app34_slack_and_email_with_voice.py
```

```bash
# macOS / Linux
source venv/bin/activate
streamlit run main/app34_slack_and_email_with_voice.py
```

Open your browser at: **http://localhost:8501**

> 🌐 Also accessible on your local network at: **http://\<your-ip\>:8501**

---

### ⚡ Quick Start (returning users)

Once the project is already set up, just run these 3 commands:

```powershell
# 1. Go to project folder
cd "path\to\AI-agent"

# 2. Activate venv
.\venv\Scripts\Activate.ps1

# 3. Run the app
streamlit run main/app34_slack_and_email_with_voice.py
```

> 🛑 To stop the app, press **Ctrl + C** in the terminal.

---

## 🧪 Testing the Chatbot

### Sample Customer Queries

#### Policy Helpdesk (Level 1)
```
"What is an endowment plan?"
"How much is the premium for a 20-year life insurance policy?"
"My policy lapsed 2 weeks ago. Can I reinstate it?"
"I want to update my nominee details."
```

#### Claims Team (Level 2) — triggers guided flow
```
"My mother passed away and she had a policy with Janashakthi."
"I was hospitalized for 5 days last month and want to claim."
"My policy is maturing next month. How do I get my payout?"
"I was just diagnosed with cancer. Does my policy cover this?"
```

#### Senior Support (Level 3)
```
"My claim was rejected and I want to appeal."
"I have a complaint about my insurance agent."
"Janashakthi has not paid my claim for 3 months. I need to escalate this."
```

#### Policy Status Checker (automatic)
```
"My policy number is LF123456. Can you check the status?"
"What is the status of policy LF789012?"
```
> Demo policies available: `LF123456`, `LF789012`, `LF345678`, `LF901234`

---

## ⚙️ Configuration

### Customising the Knowledge Base
Edit `main/instructions.txt` to update:
- Product information and features
- Team routing rules and keywords
- Response templates and tone
- Contact information

The RAG system automatically re-indexes the file on each session start. Use the **🔄 Refresh Knowledge Base** button in the sidebar to reload mid-session.

### Adding Real Policies
Insert real policy records into the `policies` Supabase table, or extend `MOCK_POLICIES` in `main/policy_lookup.py` for demos.

### Customising Claim Flows
Edit step messages in `main/claim_flows.py` under `CLAIM_FLOWS`. Each flow is a list of strings — add, remove, or reorder steps as needed.

### Adjusting Calculator Rates
Update the rate tables in `main/calculator.py`:
- `ENDOWMENT_RATES` — rate per Rs. 1,000 sum assured per year, by age and term
- `TERM_RATES` — same structure for term insurance

---

## 🔒 Security Notes

- **Never commit `.env`** — it's in `.gitignore` by default
- Use Gmail **App Passwords**, not your real Google password
- The Supabase **anon key** is used client-side; set appropriate Row Level Security (RLS) policies
- Voice audio files are stored temporarily and auto-cleared after playback

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| Frontend | Streamlit + Vanilla CSS |
| AI / LLM | Google Gemini (gemini-1.5-flash) |
| RAG | sentence-transformers + numpy cosine similarity |
| Database | Supabase (PostgreSQL) |
| Email | Gmail SMTP (send) + IMAP (receive/monitor) |
| Slack | Slack SDK (Bot API) |
| Voice STT | SpeechRecognition + PyAudio |
| Voice TTS | gTTS (online) / pyttsx3 (offline) |
| Env Config | python-dotenv |

---

## 📄 License

This project is proprietary software developed for **Janashakthi Life Insurance PLC**.

---

## 👤 Author

Developed by [Yasith Imalka](https://github.com/Yasith763)

> *"Shakthi" — meaning "victory" in Sinhala — is your guide through every step of the insurance journey.*
