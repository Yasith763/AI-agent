# What is Streamlit & How It Works in Savi Chatbot

---

## 📌 What is Streamlit?

**Streamlit** is an open-source Python framework that turns Python scripts into interactive web applications **without requiring any HTML, CSS, or JavaScript knowledge**.

### Key Characteristics:

- **Pure Python**: Write your entire app in Python
- **Fast Prototyping**: Build web UIs in minutes instead of hours
- **Auto-reload**: Changes to your code instantly update the app
- **Built-in Widgets**: Buttons, sliders, text inputs, file uploaders, etc.
- **Data-focused**: Perfect for data science, ML demos, and dashboards

### Installation:
```bash
pip install streamlit
```

### Running:
```bash
streamlit run app26_slack_and_email_with_voice.py
```

---

## 🔄 How Streamlit Execution Works

### The Rerun Model (CRITICAL TO UNDERSTAND)

Streamlit has a **unique execution model** that's different from traditional web frameworks:

```
User Action (button click, text input, etc.)
    ↓
Entire script reruns from top to bottom
    ↓
UI updates based on new state
    ↓
Wait for next user action
    ↓
Repeat...
```

**Example:**
```python
import streamlit as st

# This runs EVERY time the user interacts with the app!
st.title("Hello")
count = 0  # ❌ This resets to 0 on every rerun!

if st.button("Click me"):
    count += 1  # ❌ This won't work as expected!
    
st.write(f"Count: {count}")  # Always shows 0!
```

### ✅ Solution: Session State

To persist data across reruns:

```python
import streamlit as st

# Initialize session state (only runs once)
if "count" not in st.session_state:
    st.session_state.count = 0

if st.button("Click me"):
    st.session_state.count += 1  # ✅ Persists across reruns
    
st.write(f"Count: {st.session_state.count}")
```

---

## 🤖 How Streamlit Behaves in Your Savi Chatbot

### Your App Structure:

```
app26_slack_and_email_with_voice.py
│
├── Imports & Configuration (Lines 1-110)
│   └── Load environment variables, API keys, etc.
│
├── Service Classes (Lines 111-1900)
│   ├── GoogleDocsService - Fetch instructions from Google Docs
│   ├── RAGSystem - Semantic search for knowledge base
│   ├── SupabaseService - Database operations
│   ├── EmailManager - Send/check emails
│   ├── VoiceHandler - Speech recognition & text-to-speech
│   └── SlackManager - Slack API integration
│
├── Helper Functions (Lines 1901-2700)
│   ├── is_problem_description()
│   ├── find_matching_team()
│   ├── get_gemini_response()
│   └── check_team_replies_all_issues()
│
└── main() Function (Lines 3099-3814)
    └── Streamlit UI - Runs on every interaction
```

### What Happens on Every Rerun:

#### ✅ Persists (Stored in st.session_state):
- `session_id` - Unique ID for current session
- `chat_history` - All chat messages
- `active_issues` - Currently tracked support issues
- `user_email` / `user_slack_id` - User information
- `current_platform` - Email or Slack mode
- `rag_system` - Knowledge base search system
- `processed_reply_ids` - Prevents duplicate reply processing

#### ❌ Recreates on Every Rerun:
- Service class instances (EmailManager, SlackManager, etc.)
- Helper function definitions
- UI components (buttons, text inputs, etc.)
- Temporary variables not in session state

---

## 🎯 How Your App Uses Streamlit

### 1. **Chat Interface**
```python
# main() function creates the chat UI
for msg in st.session_state.chat_history:
    render_message(msg['role'], msg['message'], msg['timestamp'])
```

**Behavior:**
- Every rerun rebuilds the entire chat history
- New messages added to `st.session_state.chat_history`
- UI updates to show new messages

### 2. **Voice Input**
```python
if st.button("🎤 Start Voice Input"):
    st.session_state.voice_input_active = True
    st.rerun()  # Trigger immediate rerun to show recording state
```

**Behavior:**
- Button click → Sets flag in session state
- `st.rerun()` → Forces immediate script rerun
- Next rerun → Shows "Recording..." UI
- After recording → Processes audio → Adds to chat

### 3. **Platform Switching (Email ↔ Slack)**
```python
def switch_platform(platform):
    st.session_state.current_platform = platform
    st.session_state.chat_history = []  # Clear chat
    st.rerun()  # Refresh UI with new platform
```

**Behavior:**
- Updates session state
- Clears platform-specific data
- Forces rerun to rebuild UI for new platform

### 4. **Team Reply Checking**
```python
if st.button("🔄 Force Reply Check"):
    replies = check_team_replies_all_issues()
    for reply in replies:
        send_team_reply_to_user(reply)
```

**Behavior:**
- Button click → Checks Slack threads / email inbox
- Finds new replies → Sends to `st.session_state.processed_reply_ids`
- Prevents re-processing same reply on next rerun

---

## ⚠️ Streamlit Limitations in Your App

### 1. **No Webhook Server** ⚠️ MAJOR LIMITATION

**Problem:**
```
Slack Interactive Buttons → Send POST request to webhook URL
                                    ↓
                            ❌ Streamlit can't receive it!
```

**Why:**
- Streamlit runs as a **client-server** app
- Only responds to user actions in the browser
- Cannot accept external HTTP POST requests from Slack

**Your Solution:**
- ✅ Use **thread replies** instead of buttons
- Team members reply in Slack thread
- App polls thread every 30 seconds or on "Force Reply Check"
- Sends DM to user with team's response

### 2. **No True Background Tasks**

**Problem:**
- Streamlit only runs code when user interacts
- Can't continuously check for email/Slack replies in background

**Your Solution:**
- ✅ Manual "Force Reply Check" button
- ✅ Check on each user message (before AI response)
- ⚠️ Not truly real-time (requires user action to trigger check)

**Alternative (if you need real-time):**
- Deploy a separate Flask/FastAPI server for webhooks
- Use Streamlit only for UI
- Flask handles Slack webhooks → Updates Supabase → Streamlit reads from DB

### 3. **File Uploads are Temporary**

**Problem:**
- Uploaded files stored in memory during rerun
- Lost after session ends

**Your Solution:**
- ✅ Voice recordings processed immediately
- ✅ Transcribed text saved to session state
- ✅ Audio files discarded after processing

---

## 🎨 Streamlit UI Components Used in Your App

### Layout Components:

```python
st.sidebar.title("🎛️ Control Panel")          # Sidebar for controls
st.columns([3, 1])                            # Split screen layout
st.divider()                                  # Visual separator
st.expander("View Active Issues")             # Collapsible sections
```

### Input Widgets:

```python
st.text_input("Your message:")                # Text input box
st.button("Send")                             # Action button
st.file_uploader("Upload audio")              # File upload
st.selectbox("Choose platform", [...])        # Dropdown menu
st.checkbox("Enable voice responses")         # Toggle switch
```

### Display Elements:

```python
st.success("✅ Message sent!")                # Green success banner
st.error("❌ Failed to send")                 # Red error banner
st.warning("⚠️ Please provide email")         # Yellow warning
st.info("ℹ️ Checking for replies...")         # Blue info message
st.markdown("<div>...</div>", unsafe_allow_html=True)  # Custom HTML/CSS
```

### Data Display:

```python
st.dataframe(df)                              # Interactive table
st.metric("Active Issues", 5, delta=2)        # KPI card
st.json({"key": "value"})                     # JSON viewer
```

---

## 🚀 Why Streamlit is Perfect for Your Savi Chatbot

### ✅ Advantages:

1. **Rapid Development**
   - Built entire chatbot UI in Python
   - No need to learn React, Vue, or Angular
   - Focus on business logic, not UI code

2. **Easy Integration**
   - Simple to integrate with:
     - Google Gemini AI
     - Slack SDK
     - Supabase database
     - Speech recognition libraries
     - Email services

3. **Live Reload During Development**
   - Change code → Save → Browser auto-refreshes
   - Instant feedback loop

4. **Built-in State Management**
   - `st.session_state` handles user sessions
   - No need for Redux, Context API, etc.

5. **Great for Internal Tools**
   - Perfect for support agent dashboards
   - Easy to deploy and share with team

### ⚠️ When NOT to Use Streamlit:

1. **Need Real-time External Events**
   - Slack webhooks, payment callbacks, etc.
   - Solution: Use Flask/FastAPI alongside Streamlit

2. **High-traffic Public App**
   - Streamlit is better for internal tools
   - Each user session reruns entire script

3. **Complex Multi-page Navigation**
   - Streamlit supports multi-page, but limited
   - Traditional frameworks (Next.js, Django) better for complex routing

4. **Need Full UI Control**
   - Streamlit has limited CSS customization
   - Can't create fully custom components without JavaScript

---

## 📊 Streamlit vs Traditional Web Frameworks

| Feature | Streamlit | Flask/Django | React/Next.js |
|---------|-----------|--------------|---------------|
| **Language** | Pure Python | Python + Templates | JavaScript/TypeScript |
| **Learning Curve** | ⭐ Easy | ⭐⭐ Medium | ⭐⭐⭐ Hard |
| **Development Speed** | ⚡ Very Fast | 🏃 Medium | 🐢 Slower |
| **UI Customization** | ⚠️ Limited | ✅ Full Control | ✅ Full Control |
| **Webhooks/APIs** | ❌ No | ✅ Yes | ✅ Yes |
| **State Management** | ✅ Built-in | ⚠️ Manual | ⚠️ Complex |
| **Data Science Tools** | ✅ Excellent | ⚠️ Manual | ⚠️ Manual |
| **Best For** | Dashboards, Demos | Full Web Apps | Complex SPAs |

---

## 🔧 Key Streamlit Patterns Used in Your Code

### Pattern 1: Initialize Once, Use Always

```python
# Run only on first load
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]

# Now safe to use in every rerun
st.write(f"Session: {st.session_state.session_id}")
```

### Pattern 2: Prevent Duplicate Processing

```python
# Track processed items globally
if "processed_reply_ids" not in st.session_state:
    st.session_state.processed_reply_ids = set()

# Check before processing
if reply_id not in st.session_state.processed_reply_ids:
    # Process reply
    st.session_state.processed_reply_ids.add(reply_id)
```

### Pattern 3: Conditional UI Rendering

```python
# Show different UI based on state
if st.session_state.voice_input_active:
    st.warning("🎤 Recording... Speak now!")
else:
    if st.button("🎤 Start Voice Input"):
        st.session_state.voice_input_active = True
        st.rerun()
```

### Pattern 4: Platform-Specific Behavior

```python
# Different logic per platform
if st.session_state.current_platform == 'slack':
    slack_manager.send_to_slack(team_config, message)
else:
    email_manager.send_email(team_email, subject, body)
```

---

## 📚 Streamlit Session State in Your App

### Full List of Session Variables:

```python
# Core Session
st.session_state.session_id          # Unique ID for current session
st.session_state.current_platform    # 'email' or 'slack'

# User Information
st.session_state.user_email          # User's email address
st.session_state.user_slack_id       # User's Slack ID (e.g., U0ADCS72E82)

# Chat & Issues
st.session_state.chat_history        # List of {role, message, timestamp}
st.session_state.active_issues       # Dict of issue_id → issue details
st.session_state.issue_counter       # Auto-incrementing issue number
st.session_state.current_issue_id    # Currently focused issue

# Status Tracking
st.session_state.current_state       # 'ongoing', 'waiting', 'resolved'
st.session_state.last_status         # Previous status
st.session_state.last_check_time     # Timestamp of last reply check

# RAG System
st.session_state.rag_system          # Semantic search engine
st.session_state.rag_initialized     # Whether RAG is ready

# Voice Features
st.session_state.voice_input_active  # Recording in progress
st.session_state.last_voice_text     # Last transcribed text
st.session_state.voice_responses_enabled  # TTS enabled
st.session_state.last_audio_file     # Uploaded audio file

# Reply Tracking (Prevents Duplicates)
st.session_state.processed_reply_ids  # Set of already-processed reply IDs
```

---

## 🎓 Learning Resources

### Official Documentation:
- **Streamlit Docs**: https://docs.streamlit.io
- **API Reference**: https://docs.streamlit.io/library/api-reference
- **Session State Guide**: https://docs.streamlit.io/library/advanced-features/session-state

### Your Specific Use Cases:
- **Chat Interface**: https://docs.streamlit.io/knowledge-base/tutorials/build-conversational-apps
- **File Upload**: https://docs.streamlit.io/library/api-reference/widgets/st.file_uploader
- **Custom CSS**: https://docs.streamlit.io/library/api-reference/utilities/st.markdown

---

## ✅ Summary

**Streamlit is:**
- A Python framework for building web UIs without HTML/CSS/JS
- Based on a "rerun on every interaction" model
- Perfect for rapid prototyping and data apps
- Great for your internal support chatbot

**In Your Savi Chatbot:**
- ✅ Handles UI (chat, buttons, sidebars)
- ✅ Manages user sessions with `st.session_state`
- ✅ Integrates with AI, Slack, Email, Voice, Database
- ⚠️ Limited by lack of webhook support (solved with thread replies)
- ⚠️ Not truly real-time (requires user action to trigger checks)

**Key Takeaway:**
Streamlit lets you focus on **business logic** (AI responses, team routing, issue tracking) instead of UI code, making it perfect for a Python-heavy chatbot like Savi!

---

**Your Current Setup:**
```
Streamlit (UI) → Gemini AI (Responses)
             → Slack SDK (Team notifications)
             → Gmail API (Email routing)
             → Supabase (Database)
             → Speech Recognition (Voice input)
             → Google Docs (Instructions)
             → RAG System (Knowledge base)
```

All orchestrated through **pure Python** with Streamlit handling the UI! 🚀
