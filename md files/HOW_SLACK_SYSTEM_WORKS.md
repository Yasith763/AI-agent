# How Slack System Works - Complete Explanation

---

## What is the Slack Support System?

The Slack system is a **real-time messaging-based customer support workflow** where:
- Users report issues through the chatbot
- System posts issues to Slack channels with interactive buttons
- Team members click buttons to update status (✅ Acknowledge, 📊 In Progress, ❌ Cannot Solve)
- System monitors Slack threads for text replies and button clicks
- Users get instant updates in chatbot

Think of it like a **smart Slack bot** that automatically:
1. Routes issues to appropriate team channels
2. Creates interactive cards with status buttons
3. Tracks team responses in real-time
4. Syncs everything back to the user

---

## Simple Analogy

Imagine the Slack system like a **digital task board with instant notifications:**

| Traditional Support | Your Slack System |
|---------------------|-------------------|
| Email ticket → wait hours | Slack message → instant notification |
| No visibility into status | Interactive buttons show progress |
| Manual status updates | One-click status changes |
| Lost in thread chaos | Organized by issue ID |
| No real-time tracking | Live updates every 30 seconds |

**The Flow:**
```
User → Chatbot (Savi) → Slack Channel Post → Team Sees Notification → 
Team Clicks Button/Replies → System Detects → User Gets Update ✅
```

---

## Complete Slack System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    SLACK SUPPORT FLOW                            │
└─────────────────────────────────────────────────────────────────┘

1. USER INTERACTION (Streamlit)
   User: "Dashboard shows wrong data"
   ↓
   
2. AI ANALYSIS (Gemini + RAG)
   • Analyzes problem
   • Finds keywords: "dashboard", "data"
   • Matches to team: Data Analytics
   • Extracts: #data-team channel
   ↓
   
3. ISSUE CREATION (Session State + Supabase)
   • Creates Issue ID: I001
   • Stores in database
   • Tracks status: "ongoing"
   ↓
   
4. SLACK MESSAGE POSTING (Slack SDK)
   • Uses Slack WebClient
   • Posts to #data-team
   • Creates interactive buttons
   • Saves thread timestamp
   ↓
   
5. TEAM SEES NOTIFICATION
   • Slack desktop/mobile notification
   • Beautiful card with issue details
   • Three action buttons visible
   • Can reply in thread or click button
   ↓
   
6. TEAM INTERACTION (Two Ways)
   
   A. BUTTON CLICKS:
   • Team clicks "✅ Acknowledge"
   • Slack sends webhook to Flask server
   • Flask saves to Supabase slack_interactions table
   • System detects on next check
   
   B. TEXT REPLIES:
   • Team types reply in thread
   • System checks thread via Slack API
   • Detects new messages
   • Parses status keywords
   ↓
   
7. STATUS UPDATE (Supabase + User Notification)
   • System checks every 30 seconds
   • Queries Slack threads + interaction table
   • Updates issue status
   • Notifies user in chatbot
```

---

## Core Components

### 1. SlackManager Class

**Location:** `app22_both.py` lines 1395-1747

**Purpose:**
- Send messages to Slack channels
- Create interactive button blocks
- Check for thread replies
- Parse team responses
- Detect status from messages

**Key Methods:**

```python
class SlackManager:
    def __init__(self, supabase_service):
        self.client = WebClient(token=SLACK_BOT_TOKEN)
        self.supabase_service = supabase_service
    
    def send_to_slack(team_config, message, issue_id, session_id):
        # Send message with interactive buttons
        
    def check_for_replies(issue_id):
        # Check Slack thread for new messages
        
    def _create_interactive_blocks(issue_id, session_id, message):
        # Create button UI blocks
        
    def _detect_status_from_reply(message_text):
        # Parse status from team reply
```

---

### 2. Slack SDK Integration

**What is it?**
- Official Python library for Slack API
- Provides `WebClient` for posting messages
- Handles authentication with bot token
- Supports interactive components (buttons)

**Setup:**

```python
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

# Initialize with bot token
client = WebClient(token="xoxb-your-bot-token")

# Post a message
response = client.chat_postMessage(
    channel="#tech-support",
    text="New issue reported!",
    blocks=[...]  # Interactive UI blocks
)

# Get thread timestamp for tracking
thread_ts = response['ts']
```

---

### 3. Interactive Buttons (Slack Blocks)

**What are Blocks?**
- Slack's UI framework for rich messages
- Supports buttons, dropdowns, text sections
- Enables interactive workflows

**Button Types in Your System:**

| Button | Action | Color | Value |
|--------|--------|-------|-------|
| ✅ Acknowledge | Mark issue as seen | Default | `acknowledge_{issue_id}` |
| 📊 In Progress | Show actively working | Default | `in_progress_{issue_id}` |
| ❌ Cannot Solve | Mark as unsolvable | Danger (red) | `cannot_solve_{issue_id}` |

**Block Structure:**

```python
blocks = [
    {
        "type": "header",
        "text": {
            "type": "plain_text",
            "text": "🚨 New Support Request: Issue I001"
        }
    },
    {
        "type": "section",
        "fields": [
            {
                "type": "mrkdwn",
                "text": "*Issue ID:*\n`I001`"
            },
            {
                "type": "mrkdwn",
                "text": "*Session ID:*\n`abc123`"
            }
        ]
    },
    {
        "type": "divider"
    },
    {
        "type": "section",
        "text": {
            "type": "mrkdwn",
            "text": "*Issue Description:*\nDashboard shows wrong data"
        }
    },
    {
        "type": "actions",
        "elements": [
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "✅ Acknowledge"},
                "value": "acknowledge_I001",
                "action_id": "acknowledge_issue"
            },
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "📊 In Progress"},
                "value": "in_progress_I001",
                "action_id": "in_progress_issue"
            },
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "❌ Cannot Solve"},
                "value": "cannot_solve_I001",
                "action_id": "cannot_solve_issue",
                "style": "danger"
            }
        ]
    }
]
```

**Result in Slack:**

```
┌────────────────────────────────────────────────────────┐
│ 🚨 New Support Request: Issue I001                    │
├────────────────────────────────────────────────────────┤
│ Issue ID: I001          Session ID: abc123            │
├────────────────────────────────────────────────────────┤
│ Issue Description:                                     │
│ Dashboard shows wrong data                             │
├────────────────────────────────────────────────────────┤
│ [✅ Acknowledge]  [📊 In Progress]  [❌ Cannot Solve] │
├────────────────────────────────────────────────────────┤
│ Reported: 2026-02-10 10:30:00 | Click to update status│
└────────────────────────────────────────────────────────┘
```

---

## Step-by-Step Slack Flow

### Phase 1: User Reports Issue

```
┌──────────────────────────────────────────────────────────────┐
│  STEP 1: User Interaction                                    │
│                                                              │
│  User: "Dashboard shows wrong data"                          │
│                                                              │
│  Streamlit captures input                                    │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 2: AI Analysis                                         │
│                                                              │
│  Gemini AI analyzes message:                                 │
│  • Detects problem: "data issue"                             │
│  • RAG searches instructions for "dashboard"                 │
│  • Finds routing rule: "dashboard → Data Analytics"          │
│                                                              │
│  AI outputs JSON:                                            │
│  {                                                           │
│    "team_name": "Data Analytics",                            │
│    "slack_channel": "#data-team",                            │
│    "summary": "Dashboard data incorrect"                     │
│  }                                                           │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 3: Issue Creation                                      │
│                                                              │
│  create_new_issue():                                         │
│  • Generate Issue ID: I001                                   │
│  • Store in session_state.active_issues                      │
│  • Save to Supabase database                                 │
│                                                              │
│  Issue Data:                                                 │
│  {                                                           │
│    "id": "I001",                                             │
│    "description": "Dashboard shows wrong data",              │
│    "team_name": "Data Analytics",                            │
│    "platform": "slack",                                      │
│    "status": "ongoing",                                      │
│    "user_slack_id": "@user123",                              │
│    "created_at": "2026-02-10T10:30:00"                       │
│  }                                                           │
└──────────────────────────────────────────────────────────────┘
```

---

### Phase 2: Posting to Slack

```
┌──────────────────────────────────────────────────────────────┐
│  STEP 4: Create Interactive Blocks                           │
│                                                              │
│  _create_interactive_blocks(issue_id="I001")                 │
│                                                              │
│  Blocks Components:                                          │
│  • Header: "🚨 New Support Request: Issue I001"              │
│  • Fields: Issue ID, Session ID                              │
│  • Description: Full user message                            │
│  • Buttons: Acknowledge, In Progress, Cannot Solve           │
│  • Context: Timestamp, instructions                          │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 5: Post to Slack Channel                               │
│                                                              │
│  client.chat_postMessage():                                  │
│                                                              │
│  Parameters:                                                 │
│  • channel: "#data-team"                                     │
│  • text: "New issue: Dashboard shows wrong data"             │
│  • blocks: [interactive UI blocks]                           │
│                                                              │
│  Response:                                                   │
│  {                                                           │
│    "ok": true,                                               │
│    "channel": "C12345678",                                   │
│    "ts": "1707563400.123456",  ← Thread timestamp           │
│    "message": {...}                                          │
│  }                                                           │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 6: Save Thread Info                                    │
│                                                              │
│  • Store thread_ts: "1707563400.123456"                      │
│  • Update issue: slack_thread_ts = thread_ts                 │
│  • Save to Supabase for tracking                             │
│  • Notify user: "✅ Notified Data Analytics on Slack"        │
└──────────────────────────────────────────────────────────────┘
```

---

### Phase 3: Team Interaction (Two Methods)

#### Method A: Button Clicks

```
┌──────────────────────────────────────────────────────────────┐
│  STEP 7A: Team Clicks Button                                 │
│                                                              │
│  Team Member in Slack:                                       │
│  • Sees notification on desktop/mobile                       │
│  • Opens #data-team channel                                  │
│  • Sees interactive card for Issue I001                      │
│  • Clicks "✅ Acknowledge" button                            │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 8A: Slack Sends Webhook                                │
│                                                              │
│  Slack servers → Your Flask endpoint                         │
│  POST https://your-ngrok-url/slack/interactions              │
│                                                              │
│  Payload:                                                    │
│  {                                                           │
│    "type": "block_actions",                                  │
│    "user": {"id": "U12345", "name": "john"},                 │
│    "actions": [                                              │
│      {                                                       │
│        "action_id": "acknowledge_issue",                     │
│        "value": "acknowledge_I001",                          │
│        "text": {"text": "✅ Acknowledge"}                    │
│      }                                                       │
│    ],                                                        │
│    "message": {...},                                         │
│    "response_url": "https://hooks.slack.com/..."             │
│  }                                                           │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 9A: Flask Processes Button Click                       │
│                                                              │
│  slack_interaction_handler.py:                               │
│                                                              │
│  1. Parse payload                                            │
│  2. Extract: button_type = "acknowledge"                     │
│  3. Extract: issue_id = "I001"                               │
│  4. Save to Supabase slack_interactions table                │
│                                                              │
│  Database Insert:                                            │
│  {                                                           │
│    "issue_id": "I001",                                       │
│    "interaction_type": "button_click",                       │
│    "button_type": "acknowledge",                             │
│    "slack_user_id": "U12345",                                │
│    "created_at": "2026-02-10T10:31:00"                       │
│  }                                                           │
│                                                              │
│  5. Return acknowledgment to Slack                           │
└──────────────────────────────────────────────────────────────┘
```

#### Method B: Text Replies

```
┌──────────────────────────────────────────────────────────────┐
│  STEP 7B: Team Writes Reply                                  │
│                                                              │
│  Team Member in Slack:                                       │
│  • Clicks "Reply in thread" under issue card                 │
│  • Types: "Looking into this now, will update soon"          │
│  • Sends message                                             │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 8B: Message Stored in Slack                            │
│                                                              │
│  Slack API stores thread message:                            │
│  • Parent thread_ts: "1707563400.123456"                     │
│  • Reply timestamp: "1707563460.789012"                      │
│  • Text: "Looking into this now..."                          │
│  • User: U12345 (john)                                       │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 9B: System Checks Thread (Next Poll)                   │
│                                                              │
│  check_for_replies(issue_id="I001"):                         │
│                                                              │
│  1. Get thread_ts from issue: "1707563400.123456"            │
│  2. Call Slack API: conversations.replies()                  │
│  3. Get all messages in thread                               │
│  4. Filter: messages after our bot's post                    │
│  5. Detect new reply from john                               │
│  6. Parse status keywords: "looking into" → "ongoing"        │
│  7. Return reply info                                        │
└──────────────────────────────────────────────────────────────┘
```

---

### Phase 4: Status Update & User Notification

```
┌──────────────────────────────────────────────────────────────┐
│  STEP 10: System Detects Updates                             │
│                                                              │
│  check_team_replies_all_issues():                            │
│  (Runs every 30 seconds automatically)                       │
│                                                              │
│  For Issue I001:                                             │
│  • Check Slack thread for new messages ✅                    │
│  • Check Supabase slack_interactions for button clicks ✅    │
│                                                              │
│  Found:                                                      │
│  • Button click: "acknowledge" from john                     │
│  • Text reply: "Looking into this now..."                    │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 11: Update Issue Status                                │
│                                                              │
│  update_issue_status(issue_id="I001", status="acknowledged") │
│                                                              │
│  • Update session_state.active_issues[I001]                  │
│  • Update Supabase issues table                              │
│  • Store reply in team_replies array                         │
│  • Mark as checked                                           │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 12: Notify User                                        │
│                                                              │
│  send_team_reply_to_user():                                  │
│                                                              │
│  Option 1: Chatbot notification (real-time)                  │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│  🔔 Update from Data Analytics on Issue I001                 │
│                                                              │
│  Status: 📋 Acknowledged                                     │
│                                                              │
│  Team Reply:                                                 │
│  "Looking into this now, will update soon"                   │
│                                                              │
│  - John (Data Analytics)                                     │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│                                                              │
│  Option 2: Direct Slack message to user                      │
│  • If user provided Slack ID                                 │
│  • Bot sends DM with update                                  │
│  • Contains issue summary + status                           │
└──────────────────────────────────────────────────────────────┘
```

---

## Slack Bot Configuration

### Required Setup

#### 1. Create Slack App

1. **Go to Slack API Dashboard**
   - Visit: https://api.slack.com/apps
   - Click "Create New App"
   - Choose "From scratch"
   - Name: "Savi Support Bot"
   - Workspace: Select your workspace

2. **Enable Bot Features**
   - Go to "OAuth & Permissions"
   - Add Bot Token Scopes:
     - `chat:write` - Send messages
     - `chat:write.public` - Post to public channels
     - `channels:read` - View public channels
     - `channels:history` - Read public channel messages
     - `groups:read` - View private channels (if needed)
     - `groups:history` - Read private channel messages
     - `im:write` - Send direct messages
     - `users:read` - Get user info

3. **Install to Workspace**
   - Click "Install to Workspace"
   - Authorize permissions
   - Copy "Bot User OAuth Token" (starts with `xoxb-`)

---

#### 2. Configure Interactive Components

**Why Needed?**
- Buttons send webhook events to your server
- Slack needs to know where to send them

**Setup Steps:**

1. **Go to "Interactivity & Shortcuts"**
   - Enable Interactivity
   - Request URL: `https://your-ngrok-url/slack/interactions`
   - Example: `https://abc123.ngrok.io/slack/interactions`

2. **Test the Endpoint**
   - Slack sends verification challenge
   - Your Flask server must respond correctly
   - See "Verified ✓" when working

3. **Important Notes:**
   - ngrok URL changes on restart (use paid plan for static URL)
   - Update Request URL whenever ngrok restarts
   - Test buttons after updating URL

---

#### 3. Environment Variables

```bash
# .env file

# Slack Bot Token (starts with xoxb-)
SLACK_BOT_TOKEN=xoxb-1234567890-1234567890123-abcdefghijklmnopqrstuvwx

# Optional: Webhook URL (legacy method)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/T00000000/B00000000/XXXXXXXXXXXXXXXXXXXX
```

---

### Flask Webhook Server

**File:** `slack_interaction_handler.py`

**Purpose:**
- Receives button click events from Slack
- Parses interaction payload
- Saves to Supabase database

**Code:**

```python
from flask import Flask, request, jsonify
from supabase import create_client
import json
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# Initialize Supabase
supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

@app.route('/slack/interactions', methods=['POST'])
def handle_interaction():
    """Handle Slack interactive button clicks."""
    try:
        # Parse payload
        payload = json.loads(request.form.get('payload'))
        
        # Extract info
        action = payload['actions'][0]
        action_value = action['value']  # "acknowledge_I001"
        user = payload['user']
        
        # Parse button type and issue ID
        button_type, issue_id = action_value.split('_', 1)
        
        # Save to database
        supabase.table('slack_interactions').insert({
            'issue_id': issue_id,
            'interaction_type': 'button_click',
            'button_type': button_type,
            'slack_user_id': user['id'],
            'slack_user_name': user['name'],
            'created_at': 'now()'
        }).execute()
        
        # Acknowledge to Slack
        return jsonify({
            "text": f"✅ Status updated to: {button_type.replace('_', ' ').title()}"
        }), 200
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy"}), 200

if __name__ == '__main__':
    app.run(port=5000, debug=True)
```

**Running the Server:**

```bash
# Terminal 1: Flask
cd "/Users/yasith.imalka/Documents/AI agent/merged"
source "../venv/bin/activate"
python3 slack_interaction_handler.py

# Terminal 2: ngrok
ngrok http 5000

# Copy ngrok URL (https://abc123.ngrok.io)
# Update Slack app Request URL:
# https://abc123.ngrok.io/slack/interactions
```

---

## Code Deep Dive

### 1. Posting to Slack with Buttons

```python
def send_to_slack(self, team_config, message, issue_id=None, session_id=None):
    """Send message to Slack using webhook or SDK with interactive buttons."""
    
    # Use Slack SDK for interactive messages
    if self.client and team_config.get('slack_channel'):
        try:
            # Create interactive blocks
            blocks = self._create_interactive_blocks(
                issue_id, 
                session_id, 
                message
            )
            
            # Post to Slack
            response = self.client.chat_postMessage(
                channel=team_config['slack_channel'],
                text=f"New support request: Issue {issue_id}",
                blocks=blocks
            )
            
            # Save thread timestamp for tracking
            if response['ok']:
                thread_ts = response['ts']
                
                # Update issue with thread info
                if issue_id in st.session_state.active_issues:
                    st.session_state.active_issues[issue_id]['slack_thread_ts'] = thread_ts
                    st.session_state.active_issues[issue_id]['slack_message_ts'] = thread_ts
                
                # Save to database
                self.supabase_service.save_chat_message(
                    role="system",
                    message=f"Posted to {team_config['slack_channel']}",
                    platform="slack",
                    slack_channel=team_config['slack_channel']
                )
                
                return True
                
        except SlackApiError as e:
            st.error(f"Slack error: {e.response['error']}")
            return False
    
    return False
```

---

### 2. Checking for Thread Replies

```python
def check_for_replies(self, issue_id):
    """Check for new replies in Slack thread for a specific issue."""
    
    if not self.client or issue_id not in st.session_state.active_issues:
        return []
    
    issue = st.session_state.active_issues[issue_id]
    if not issue.get('slack_thread_ts'):
        return []
    
    # Get team configuration
    teams = self.supabase_service.get_teams_from_supabase('slack')
    team_config = None
    for team in teams:
        if team['team_name'] == issue['team_name']:
            team_config = team
            break
    
    if not team_config:
        return []
    
    try:
        # Get all messages in thread
        result = self.client.conversations_replies(
            channel=team_config['slack_channel'],
            ts=issue['slack_thread_ts']
        )
        
        if not result['ok']:
            return []
        
        messages = result['messages']
        
        # Skip first message (our bot's post)
        team_replies = []
        checked_timestamps = issue.get('slack_replies_checked', [])
        
        for msg in messages[1:]:  # Skip first (our post)
            msg_ts = msg['ts']
            
            # Skip if already processed
            if msg_ts in checked_timestamps:
                continue
            
            # Skip bot messages
            if msg.get('bot_id'):
                continue
            
            # Get user info
            user_id = msg.get('user')
            team_member_name = self.get_team_member_name(user_id)
            
            # Detect status from message
            status = self._detect_status_from_reply(msg['text'])
            
            # Add to replies
            team_replies.append({
                "found": True,
                "team_message": msg['text'],
                "status": status,
                "team_member": team_member_name,
                "slack_ts": msg_ts,
                "platform": "slack"
            })
            
            # Mark as checked
            checked_timestamps.append(msg_ts)
        
        # Update checked list
        issue['slack_replies_checked'] = checked_timestamps
        
        return team_replies
        
    except SlackApiError as e:
        st.sidebar.error(f"Slack API error: {e.response['error']}")
        return []
```

---

### 3. Checking for Button Clicks

```python
def check_slack_button_interactions(issue_id):
    """Check Supabase for button click interactions."""
    
    if not supabase_service.use_supabase:
        return []
    
    try:
        # Query slack_interactions table
        result = supabase_client.table('slack_interactions')\
            .select('*')\
            .eq('issue_id', issue_id)\
            .eq('interaction_type', 'button_click')\
            .execute()
        
        if not result.data:
            return []
        
        # Convert to reply format
        button_replies = []
        for interaction in result.data:
            button_type = interaction['button_type']
            
            # Map button type to status
            status_map = {
                'acknowledge': 'acknowledged',
                'in_progress': 'ongoing',
                'cannot_solve': 'not_solved'
            }
            
            status = status_map.get(button_type, 'acknowledged')
            
            # Create reply info
            button_replies.append({
                "found": True,
                "team_message": f"✅ {button_type.replace('_', ' ').title()} (via button click)",
                "status": status,
                "team_member": interaction.get('slack_user_name', 'Team Member'),
                "platform": "slack",
                "interaction_id": interaction['id']
            })
        
        return button_replies
        
    except Exception as e:
        st.error(f"Button check error: {str(e)}")
        return []
```

---

### 4. Combined Reply Checking

```python
def check_team_replies_all_issues():
    """Check for team replies for ALL active issues."""
    found_replies = []
    
    for issue_id, issue in st.session_state.active_issues.items():
        if issue['platform'] == 'slack':
            # Method 1: Check thread replies
            thread_replies = slack_manager.check_for_replies(issue_id)
            
            # Method 2: Check button clicks
            button_replies = check_slack_button_interactions(issue_id)
            
            # Combine both sources
            all_replies = thread_replies + button_replies
            
            for reply in all_replies:
                reply['issue_id'] = issue_id
                reply['team_name'] = issue['team_name']
                found_replies.append(reply)
                
                # Update issue status
                update_issue_status(
                    issue_id,
                    reply['status'],
                    reply['team_message']
                )
                
                # Save to database
                if supabase_service.use_supabase:
                    supabase_service.save_team_reply(
                        issue_id=issue_id,
                        team_message=reply['team_message'],
                        status=reply['status'],
                        platform='slack',
                        slack_ts=reply.get('slack_ts')
                    )
    
    return found_replies
```

---

## Database Schema

### Slack-Specific Tables

```sql
-- slack_interactions table
CREATE TABLE slack_interactions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    issue_id TEXT NOT NULL,              -- "I001"
    interaction_type TEXT,                -- "button_click"
    button_type TEXT,                     -- "acknowledge" | "in_progress" | "cannot_solve"
    slack_user_id TEXT,                   -- "U12345"
    slack_user_name TEXT,                 -- "john"
    slack_message TEXT,                   -- Optional message
    slack_ts TEXT,                        -- Thread timestamp
    created_at TIMESTAMP DEFAULT NOW()
);

-- Index for fast lookups
CREATE INDEX idx_slack_interactions_issue 
ON slack_interactions(issue_id);

-- team_replies table (shared with email)
CREATE TABLE team_replies (
    id UUID PRIMARY KEY,
    issue_id TEXT,                        -- "I001"
    team_message TEXT,                    -- Reply content
    status TEXT,                          -- "acknowledged" | "ongoing" | "solved"
    platform TEXT,                        -- "slack"
    slack_ts TEXT,                        -- Thread timestamp
    full_text TEXT,                       -- Complete message
    created_at TIMESTAMP
);
```

---

## User Experience Flow

### Complete Conversation Example

```
User Interface (Streamlit Chat)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

USER:
Dashboard shows wrong data

SAVI (Agent):
I understand the dashboard data looks wrong. Let me get the right team! 😊

✅ I've notified Data Analytics on Slack (#data-team) - Issue: I001. 
They'll respond using interactive buttons.

💬 Want real-time updates? Provide your Slack ID!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

USER:
@user123

SAVI:
Perfect! 💬 I've saved your Slack ID: @user123

You'll get direct messages on Slack as the team updates your issue I001.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[In Slack #data-team channel - Team's view]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚨 New Support Request: Issue I001

Issue ID: I001          Session ID: abc123

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Issue Description:
Dashboard shows wrong data
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[✅ Acknowledge]  [📊 In Progress]  [❌ Cannot Solve]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Reported: 2026-02-10 10:30:00 | Click a button to update status
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[Team member clicks "✅ Acknowledge" button]
✅ Status updated to: Acknowledge

[Team member types in thread]
john: Looking into the dashboard query. It seems like a caching issue.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[30 seconds later - chatbot detects updates]

SYSTEM NOTIFICATION:
🔔 New update from Data Analytics on Issue I001

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

TEAM REPLY (Data Analytics):
✅ Acknowledged the issue (via button click)

Looking into the dashboard query. It seems like a caching issue.

- john (Data Analytics)

Status: 📋 Acknowledged

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[Team member clicks "📊 In Progress" button]

SYSTEM NOTIFICATION:
🔔 Status update on Issue I001

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

TEAM REPLY:
📊 In Progress (via button click)

- john (Data Analytics)

Status: 🔄 Ongoing

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Slack Message Formatting

### Markdown Support

Slack supports its own markdown flavor:

```python
# Bold
"*This is bold text*" → This is bold text

# Italic
"_This is italic_" → This is italic

# Strike-through
"~Strikethrough~" → Strikethrough

# Code
"`code snippet`" → code snippet

# Code block
"```\ncode\nblock\n```" → 
```
code
block
```

# Link
"<https://example.com|Link Text>" → Link Text

# User mention
"<@U12345>" → @username

# Channel mention
"<#C12345>" → #channel-name
```

---

## Troubleshooting

### Common Issues

#### 1. "Missing Scope: chat:write"

**Cause:** Bot token doesn't have required permissions

**Solution:**
1. Go to Slack App → OAuth & Permissions
2. Add missing scopes
3. Reinstall app to workspace
4. Update `SLACK_BOT_TOKEN` in `.env`

---

#### 2. "Channel Not Found"

**Cause:** Bot not invited to channel

**Solution:**
```
1. Go to Slack channel (#data-team)
2. Type: /invite @Savi Support Bot
3. Bot appears in channel members
4. Now can post messages
```

---

#### 3. "Interactive Endpoint Failed"

**Cause:** Flask server not running or ngrok URL outdated

**Solution:**
```bash
# Check Flask is running
curl http://localhost:5000/health
# Should return: {"status": "healthy"}

# Check ngrok is running
curl https://abc123.ngrok.io/health
# Should also return: {"status": "healthy"}

# Update Slack Request URL
# Go to Slack App → Interactivity & Shortcuts
# Update Request URL: https://NEW-ngrok-url/slack/interactions
```

---

#### 4. "Button Clicks Not Detected"

**Cause:** Database not receiving webhook events

**Solution:**
```python
# Check Flask logs for incoming requests
# Should see POST /slack/interactions when button clicked

# Check Supabase table
SELECT * FROM slack_interactions 
WHERE issue_id = 'I001'
ORDER BY created_at DESC;

# If empty, webhook not reaching Flask
# Verify ngrok URL is correct in Slack app settings
```

---

#### 5. "Thread Replies Not Showing"

**Cause:** Thread timestamp not saved or channel permissions

**Solution:**
```python
# Check thread_ts is stored
print(st.session_state.active_issues['I001']['slack_thread_ts'])
# Should show: "1707563400.123456"

# Verify bot has channel permissions
# Required scopes: channels:history or groups:history
```

---

## Performance Considerations

### Auto-Check Frequency

```python
# Current: Check every 30 seconds
if current_time - st.session_state.last_check_time > 30:
    check_team_replies_all_issues()

# For real-time, decrease interval
if current_time - st.session_state.last_check_time > 10:  # Every 10 seconds
    check_team_replies_all_issues()

# For low-traffic, increase interval
if current_time - st.session_state.last_check_time > 60:  # Every minute
    check_team_replies_all_issues()
```

### Rate Limiting

Slack API has rate limits:

```
Tier 1 methods (most common):
• 1 request per second per workspace
• Burst: 10-20 requests

Tier 2 methods (conversations.replies):
• 20 requests per minute

Tier 3 methods (rare):
• 50+ requests per minute
```

**Best Practices:**

```python
import time

def check_with_rate_limit():
    """Check replies with rate limiting."""
    for issue_id in st.session_state.active_issues:
        replies = slack_manager.check_for_replies(issue_id)
        # ... process replies ...
        
        # Rate limit: 1 request per second
        time.sleep(1)
```

---

## Security Best Practices

### 1. Token Security

```bash
# ✅ GOOD - Store in .env
SLACK_BOT_TOKEN=xoxb-secret-token-here

# ❌ BAD - Hardcode in code
slack_token = "xoxb-secret-token-here"
```

### 2. Webhook Verification

```python
import hmac
import hashlib

def verify_slack_request(request):
    """Verify request came from Slack."""
    slack_signing_secret = os.getenv("SLACK_SIGNING_SECRET")
    
    timestamp = request.headers.get('X-Slack-Request-Timestamp')
    slack_signature = request.headers.get('X-Slack-Signature')
    
    # Prevent replay attacks (>5 minutes old)
    if abs(time.time() - int(timestamp)) > 60 * 5:
        return False
    
    # Verify signature
    sig_basestring = f"v0:{timestamp}:{request.get_data().decode()}"
    my_signature = 'v0=' + hmac.new(
        slack_signing_secret.encode(),
        sig_basestring.encode(),
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(my_signature, slack_signature)
```

### 3. User Input Sanitization

```python
def sanitize_slack_message(text):
    """Sanitize user input for Slack."""
    # Remove potentially dangerous characters
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    text = text.replace('&', '&amp;')
    
    return text
```

---

## Advanced Features

### 1. Direct Messages to Users

```python
def send_direct_message(self, user_slack_id, message):
    """Send direct message to a user via bot token."""
    if not self.client or not user_slack_id:
        return False
    
    try:
        # Open DM channel
        response = self.client.conversations_open(
            users=[user_slack_id]
        )
        
        dm_channel = response['channel']['id']
        
        # Send message
        self.client.chat_postMessage(
            channel=dm_channel,
            text=message,
            blocks=[...]  # Can include formatted blocks
        )
        
        return True
        
    except SlackApiError as e:
        st.error(f"DM error: {e.response['error']}")
        return False
```

---

### 2. Threaded Conversations

```python
def reply_in_thread(channel, thread_ts, message):
    """Reply to existing thread."""
    response = client.chat_postMessage(
        channel=channel,
        thread_ts=thread_ts,  # Parent message timestamp
        text=message
    )
    
    return response['ts']
```

---

### 3. Update Message After Button Click

```python
def update_message_after_button_click(response_url, new_text):
    """Update original message when button clicked."""
    import requests
    
    requests.post(response_url, json={
        "replace_original": True,
        "text": new_text,
        "blocks": [
            # Updated blocks showing new status
        ]
    })
```

---

## Summary - Key Points

### Slack System Overview:

1. **Slack SDK:** `WebClient` with bot token for posting/reading
2. **Interactive Buttons:** Three status buttons (Acknowledge, In Progress, Cannot Solve)
3. **Webhook Server:** Flask receives button clicks, saves to Supabase
4. **Thread Tracking:** Stores `thread_ts` to monitor replies
5. **Auto-Check:** Every 30 seconds checks both threads and button interactions
6. **Real-Time Updates:** User sees notifications instantly in chatbot
7. **Database:** Supabase stores button clicks in `slack_interactions` table

### Data Flow:

```
User Problem → AI Routes → Slack Post → Team Sees → 
Team Clicks Button/Replies → System Detects → User Notified ✅
```

### Files Involved:

```
app22_both.py
├── SlackManager class (lines 1395-1747)
├── send_to_slack() - Post with buttons
├── check_for_replies() - Monitor threads
├── _create_interactive_blocks() - Build button UI
└── _detect_status_from_reply() - Parse status

slack_interaction_handler.py
├── Flask server on port 5000
├── /slack/interactions - Webhook endpoint
└── Saves to slack_interactions table

Supabase Tables
├── issues (issue tracking)
├── slack_interactions (button clicks)
└── team_replies (all responses)

.env
└── SLACK_BOT_TOKEN=xoxb-...
```

---

**Version:** 1.0.0  
**Last Updated:** February 10, 2026  
**Status:** Production Ready
