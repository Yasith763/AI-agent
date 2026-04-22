# How Email System Works - Complete Explanation

---

## What is the Email Support System?

The email system is a **traditional email-based customer support workflow** where:
- Users report issues through the chatbot
- System forwards issues to support teams via email
- Teams respond via email
- System checks for email replies and updates user

Think of it like a **smart email routing system** that automatically:
1. Categorizes user problems
2. Sends to the right team
3. Monitors for responses
4. Updates user with team replies

---

## Simple Analogy

Imagine the email system like a **post office with smart mail carriers:**

| Traditional Support | Your Email System |
|---------------------|-------------------|
| User calls support → on hold | User chats with Savi → instant |
| Agent manually forwards | Savi auto-routes to right team |
| User waits for callback | User gets email updates |
| No tracking | Every issue tracked with ID |
| Lost in inbox | Organized database records |

**The Flow:**
```
User → Chatbot (Savi) → Automatic Routing → Team Email Inbox → 
Team Responds → System Checks Inbox → User Gets Update
```

---

## Complete Email System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    EMAIL SUPPORT FLOW                            │
└─────────────────────────────────────────────────────────────────┘

1. USER INTERACTION (Streamlit)
   User: "I can't login to my account"
   ↓
   
2. AI ANALYSIS (Gemini + RAG)
   • Analyzes problem
   • Finds keywords: "login", "account"
   • Matches to team: Technical Support
   • Extracts: tech@company.com
   ↓
   
3. ISSUE CREATION (Session State + Supabase)
   • Creates Issue ID: I001
   • Stores in database
   • Tracks status: "ongoing"
   ↓
   
4. EMAIL SENDING (SMTP)
   • Connects to Gmail SMTP
   • Composes formatted email
   • Sends to tech@company.com
   • Subject: "Issue #I001 - Can't login"
   ↓
   
5. TEAM RECEIVES EMAIL
   • Team inbox gets notification
   • Email contains: Issue ID, description, user info
   • Team investigates and responds
   ↓
   
6. EMAIL CHECKING (IMAP)
   • System monitors savichatbot@gmail.com
   • Searches for "Issue I001" in subject/body
   • Detects keywords: "solved", "ongoing", "cannot fix"
   ↓
   
7. STATUS UPDATE (Supabase + User Notification)
   • Parses team reply
   • Updates issue status
   • Saves to database
   • Notifies user via email or chatbot
```

---

## Core Components

### 1. EmailManager Class

**Location:** `app22_both.py` lines 911-1027

**Purpose:**
- Send emails to support teams
- Check for email replies
- Parse email status from responses

**Key Methods:**

```python
class EmailManager:
    def __init__(self):
        self.system_email = "savichatbot@gmail.com"
        self.system_password = os.getenv("SYSTEM_PASSWORD")
    
    def send_email(to_email, subject, body):
        # Send email using Gmail SMTP
        
    def check_email_replies(issue_id, team_email, lookback_days=7):
        # Check inbox for team responses
        
    def _detect_status_from_email(text):
        # Detect status: solved/not_solved/ongoing
```

---

### 2. SMTP Email Sending

**How it Works:**

```python
def send_email(self, to_email, subject, body):
    """Send email using SMTP."""
    
    # Create email message
    msg = MIMEMultipart()
    msg['From'] = "savichatbot@gmail.com"
    msg['To'] = "tech@company.com"
    msg['Subject'] = "Issue #I001 - Can't login"
    msg.attach(MIMEText(body, 'plain'))
    
    # Connect to Gmail SMTP server
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()  # Secure connection
    server.login(self.system_email, self.system_password)
    
    # Send email
    server.send_message(msg)
    server.quit()
    
    return True
```

**SMTP Flow:**

```
System Email: savichatbot@gmail.com
    ↓
Gmail SMTP Server (smtp.gmail.com:587)
    ↓
TLS Encryption (starttls)
    ↓
Authentication (login with app password)
    ↓
Send to team@company.com
    ↓
Email delivered to team inbox ✅
```

---

### 3. IMAP Reply Checking

**How it Works:**

```python
def check_email_replies(self, issue_id, team_email, lookback_days=7):
    """Check for email replies for a specific issue."""
    
    # Connect to Gmail IMAP
    mail = imaplib.IMAP4_SSL('imap.gmail.com')
    mail.login(self.system_email, self.system_password)
    mail.select('INBOX')
    
    # Search for emails from team
    search_from = f'FROM "{team_email}"'
    status, messages = mail.search(None, search_from)
    
    # Check each email
    for email_id in messages[0].split():
        # Fetch email
        status, data = mail.fetch(email_id, '(RFC822)')
        email_message = email.message_from_bytes(data[0][1])
        
        # Check if it references our issue ID
        subject = email_message['Subject']
        body = get_email_body(email_message)
        
        if f"Issue {issue_id}" in subject or f"Issue {issue_id}" in body:
            # Found a reply!
            status = detect_status_from_email(body)
            
            return {
                "found": True,
                "team_message": body,
                "status": status,
                "email_id": email_id
            }
    
    return {"found": False}
```

**IMAP Flow:**

```
Connect to imap.gmail.com (SSL)
    ↓
Login to savichatbot@gmail.com
    ↓
Select INBOX folder
    ↓
Search: FROM "tech@company.com"
    ↓
For each email:
  • Check subject for "Issue I001"
  • Check body for "Issue I001"
  • Parse status keywords
    ↓
If match found:
  • Extract reply text
  • Detect status (solved/ongoing/not_solved)
  • Return to system
```

---

### 4. Email Status Detection

**Keyword-Based Status Parsing:**

```python
def _detect_status_from_email(self, text):
    """Detect status from email text."""
    text_lower = text.lower()
    
    # Check for "solved" keywords
    if any(keyword in text_lower for keyword in 
           ["solved", "resolved", "fixed", "completed", "done", "closed"]):
        return "solved"
    
    # Check for "cannot solve" keywords
    elif any(keyword in text_lower for keyword in 
             ["not solved", "cannot fix", "unable", "failed", 
              "cannot help", "wont fix"]):
        return "not_solved"
    
    # Check for "in progress" keywords
    elif any(keyword in text_lower for keyword in 
             ["working on", "in progress", "investigating", 
              "looking into", "will update"]):
        return "ongoing"
    
    else:
        return "acknowledged"
```

**Example Detections:**

| Team Email Reply | Detected Status |
|------------------|-----------------|
| "We've **fixed** the login issue!" | ✅ solved |
| "**Cannot fix** this, it's a known bug" | ❌ not_solved |
| "**Investigating** the problem now" | 🔄 ongoing |
| "**Acknowledged**, will look into it" | 📋 acknowledged |

---

## Step-by-Step Email Flow

### Phase 1: User Reports Issue

```
┌──────────────────────────────────────────────────────────────┐
│  STEP 1: User Interaction                                    │
│                                                              │
│  User: "I can't login to my account"                         │
│                                                              │
│  Streamlit captures input                                    │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 2: AI Analysis                                         │
│                                                              │
│  Gemini AI analyzes message:                                 │
│  • Detects problem: "login issue"                            │
│  • RAG searches instructions for "login"                     │
│  • Finds routing rule: "login → Technical Support"           │
│                                                              │
│  AI outputs JSON:                                            │
│  {                                                           │
│    "team_name": "Technical Support",                         │
│    "email": "tech@company.com",                              │
│    "summary": "User cannot login to account"                 │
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
│    "description": "I can't login to my account",             │
│    "team_name": "Technical Support",                         │
│    "platform": "email",                                      │
│    "status": "ongoing",                                      │
│    "user_email": "user@example.com",                         │
│    "created_at": "2026-02-10T10:30:00"                       │
│  }                                                           │
└──────────────────────────────────────────────────────────────┘
```

---

### Phase 2: Email Sending

```
┌──────────────────────────────────────────────────────────────┐
│  STEP 4: Compose Email                                       │
│                                                              │
│  send_issue_to_team(issue_id="I001")                         │
│                                                              │
│  Email Details:                                              │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│  From: savichatbot@gmail.com                            │
│  To: tech@company.com                                        │
│  Subject: Customer Support Request - Session abc123 - I001   │
│                                                              │
│  Body:                                                       │
│  Issue ID: I001                                              │
│  Session ID: abc123                                          │
│  Reported Time: 2026-02-10 10:30:00                          │
│  User Email: user@example.com                                │
│                                                              │
│  Issue Description:                                          │
│  I can't login to my account                                 │
│                                                              │
│  Full User Message:                                          │
│  I can't login to my account. I keep getting                 │
│  "invalid password" error even though I'm sure               │
│  it's correct.                                               │
│                                                              │
│  Please reply to savichatbot@gmail.com with:            │
│  - Status update (solved/not_solved/ongoing)                 │
│  - Resolution details                                        │
│  - Reference: Issue I001 | Session abc123                    │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 5: SMTP Send                                           │
│                                                              │
│  email_manager.send_email():                                 │
│                                                              │
│  1. Connect to smtp.gmail.com:587                            │
│  2. Start TLS encryption                                     │
│  3. Login with app password                                  │
│  4. Send message                                             │
│  5. Close connection                                         │
│                                                              │
│  Result: ✅ Email sent successfully                          │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 6: Update Tracking                                     │
│                                                              │
│  • Update issue: emails_sent = 1                             │
│  • Save to Supabase: email_id stored                         │
│  • Notify user: "✅ Forwarded to Technical Support (I001)"   │
└──────────────────────────────────────────────────────────────┘
```

---

### Phase 3: Team Response & Reply Checking

```
┌──────────────────────────────────────────────────────────────┐
│  STEP 7: Team Works on Issue                                 │
│                                                              │
│  Technical Support team:                                     │
│  • Receives email in tech@company.com inbox                  │
│  • Investigates login issue                                  │
│  • Finds problem: password reset needed                      │
│  • Composes reply email                                      │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 8: Team Sends Reply                                    │
│                                                              │
│  Team Reply Email:                                           │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│  From: tech@company.com                                      │
│  To: savichatbot@gmail.com                              │
│  Subject: Re: Customer Support Request - Issue I001          │
│                                                              │
│  Body:                                                       │
│  Hi,                                                         │
│                                                              │
│  We've **resolved** the login issue for Issue I001.          │
│                                                              │
│  The problem was a stuck password reset token. We've         │
│  cleared it and sent a new password reset link to            │
│  user@example.com.                                           │
│                                                              │
│  Please try logging in again. If you still have issues,      │
│  let us know!                                                │
│                                                              │
│  Best,                                                       │
│  Technical Support Team                                      │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 9: System Checks for Replies                           │
│                                                              │
│  check_team_replies_all_issues():                            │
│  (Runs every 30 seconds automatically)                       │
│                                                              │
│  1. Connect to IMAP: imap.gmail.com                          │
│  2. Login to savichatbot@gmail.com                      │
│  3. Search inbox for emails FROM tech@company.com            │
│  4. For each email:                                          │
│     • Check subject for "Issue I001"                         │
│     • Check body for "Issue I001"                            │
│     • If match found:                                        │
│       - Extract email body text                              │
│       - Run status detection                                 │
│       - Parse: "resolved" → status = "solved"                │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 10: Status Update                                      │
│                                                              │
│  update_issue_status(issue_id="I001", status="solved")       │
│                                                              │
│  • Update session_state.active_issues[I001]                  │
│  • Update Supabase database                                  │
│  • Store team reply in team_replies array                    │
│  • Mark email as checked                                     │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 11: Notify User                                        │
│                                                              │
│  send_team_reply_to_user():                                  │
│                                                              │
│  Option 1: Email to user                                     │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│  From: savichatbot@gmail.com                            │
│  To: user@example.com                                        │
│  Subject: ✅ Resolved: Support Request #abc123               │
│                                                              │
│  Good news! Your issue I001 has been resolved.               │
│                                                              │
│  Technical Support replied:                                  │
│  "We've resolved the login issue... [full reply]"            │
│                                                              │
│  Status: ✅ Solved                                           │
│  Session: abc123                                             │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│                                                              │
│  Option 2: Chatbot notification                              │
│  • User sees in chat: "✅ Update from Technical Support"     │
│  • Full reply displayed in chat bubble                       │
└──────────────────────────────────────────────────────────────┘
```

---

## Email Configuration

### Required Environment Variables

```bash
# .env file

# Gmail account for sending/receiving
SYSTEM_EMAIL=savichatbot@gmail.com
SYSTEM_PASSWORD=your_app_password_here  # NOT your regular password!

# Gmail SMTP settings (hardcoded in app)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587

# Gmail IMAP settings (hardcoded in app)
IMAP_SERVER=imap.gmail.com
IMAP_PORT=993
```

---

### Gmail App Password Setup

**Why App Password?**
- Regular Gmail passwords don't work with SMTP/IMAP
- Google requires "App Passwords" for third-party apps
- More secure than regular password

**How to Create:**

1. **Go to Google Account Settings**
   - Visit: https://myaccount.google.com/

2. **Enable 2-Step Verification**
   - Security → 2-Step Verification → Turn On
   - Required for app passwords

3. **Generate App Password**
   - Security → App passwords
   - Select app: "Mail"
   - Select device: "Other (Custom name)"
   - Name it: "Savi Support Bot"
   - Click "Generate"

4. **Copy 16-Character Password**
   - Example: `abcd efgh ijkl mnop`
   - Paste in `.env`: `SYSTEM_PASSWORD=abcdefghijklmnop`

5. **Done!**
   - Your app can now send/receive emails

---

## Code Deep Dive

### 1. Sending Email to Team

```python
def send_issue_to_team(issue_id: str, user_message: str):
    """Send issue to team via email."""
    
    # Get issue from active issues
    issue = st.session_state.active_issues[issue_id]
    
    # Find team configuration
    team_config = find_matching_team(
        team_name_input=issue['team_name'],
        platform='email'
    )
    
    if not team_config or not team_config.get('email'):
        st.error("Team email not found")
        return False
    
    # Compose email
    subject = f"Customer Support Request - Session {st.session_state.session_id} - Issue {issue_id}"
    
    email_body = f"""
    Issue ID: {issue_id}
    Session ID: {st.session_state.session_id}
    Reported Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    User Email: {issue['user_email'] or 'Not provided yet'}
    
    Issue Description:
    {issue['description']}
    
    Full User Message:
    {user_message}
    
    ---
    Please reply to {SYSTEM_EMAIL} with status update.
    Reference: Issue {issue_id} | Session {st.session_state.session_id}
    """
    
    # Send via EmailManager
    success = email_manager.send_email(
        team_config['email'], 
        subject, 
        email_body
    )
    
    if success:
        # Update tracking
        issue['emails_sent'] += 1
        issue['last_updated'] = datetime.now().isoformat()
        
        # Save to Supabase
        supabase_service.save_chat_message(
            role="system",
            message=f"Forwarded to {team_config['team_name']} via email",
            team_name=team_config['team_name'],
            routed_email=team_config['email']
        )
        
        return True
    
    return False
```

---

### 2. Checking for Email Replies

```python
def check_email_replies(self, issue_id, team_email, lookback_days=7):
    """Check for email replies for a specific issue."""
    
    try:
        # Connect to Gmail IMAP
        mail = imaplib.IMAP4_SSL('imap.gmail.com')
        mail.login(self.system_email, self.system_password)
        mail.select('INBOX')
        
        # Calculate date range
        since_date = (datetime.now() - timedelta(days=lookback_days)).strftime("%d-%b-%Y")
        
        # Search for emails from team
        search_criteria = f'(FROM "{team_email}" SINCE {since_date})'
        status, messages = mail.search(None, search_criteria)
        
        if status != 'OK' or not messages[0]:
            return {"found": False}
        
        # Check each email (newest first)
        email_ids = messages[0].split()
        for email_id in reversed(email_ids):
            # Fetch email
            status, data = mail.fetch(email_id, '(RFC822)')
            
            if status != 'OK':
                continue
            
            # Parse email
            email_message = email.message_from_bytes(data[0][1])
            subject = email_message['Subject'] or ""
            
            # Get email body
            body = ""
            if email_message.is_multipart():
                for part in email_message.walk():
                    if part.get_content_type() == "text/plain":
                        body = part.get_payload(decode=True).decode()
                        break
            else:
                body = email_message.get_payload(decode=True).decode()
            
            # Check if this email references our issue
            if f"Issue {issue_id}" in subject or f"Issue {issue_id}" in body:
                # Found a reply!
                detected_status = self._detect_status_from_email(body)
                
                return {
                    "found": True,
                    "team_message": body.strip(),
                    "status": detected_status,
                    "email_id": email_id.decode(),
                    "subject": subject,
                    "platform": "email"
                }
        
        # No matching reply found
        return {"found": False}
        
    except Exception as e:
        st.error(f"Email check error: {str(e)}")
        return {"found": False}
    
    finally:
        try:
            mail.logout()
        except:
            pass
```

---

### 3. Automatic Reply Checking

```python
def check_team_replies_all_issues():
    """Check for team replies for ALL active issues."""
    found_replies = []
    
    for issue_id, issue in st.session_state.active_issues.items():
        if issue['platform'] == 'email' and issue.get('team_name'):
            # Find team email
            team_config = find_matching_team(
                team_name_input=issue['team_name'],
                platform='email'
            )
            
            if team_config and team_config.get('email'):
                # Skip if already checked
                if issue.get('email_checked'):
                    continue
                
                # Check for replies
                reply_info = email_manager.check_email_replies(
                    issue_id,
                    team_config['email'],
                    lookback_days=7
                )
                
                if reply_info.get("found"):
                    # Mark as checked
                    issue['email_checked'] = True
                    
                    # Add to found replies
                    reply_info['issue_id'] = issue_id
                    reply_info['team_name'] = issue['team_name']
                    found_replies.append(reply_info)
                    
                    # Update status
                    update_issue_status(
                        issue_id,
                        reply_info['status'],
                        reply_info['team_message']
                    )
                    
                    # Save to database
                    if supabase_service.use_supabase:
                        supabase_service.save_team_reply(
                            issue_id=issue_id,
                            team_message=reply_info['team_message'],
                            status=reply_info['status'],
                            platform='email',
                            email_id=reply_info.get('email_id')
                        )
    
    return found_replies

# Auto-check every 30 seconds
current_time = time.time()
if current_time - st.session_state.last_check_time > 30:
    replies = check_team_replies_all_issues()
    st.session_state.last_check_time = current_time
    
    if replies:
        for reply in replies:
            send_team_reply_to_user(reply)
```

---

## Database Integration

### Issue Storage in Supabase

```sql
-- issues table schema
CREATE TABLE issues (
    id TEXT PRIMARY KEY,               -- "I001"
    session_id TEXT,                   -- "abc123"
    description TEXT,                  -- User's problem
    team_id TEXT,                      -- Team UUID
    platform TEXT,                     -- "email"
    status TEXT,                       -- "ongoing"/"solved"/"not_solved"
    user_email TEXT,                   -- "user@example.com"
    created_at TIMESTAMP,              -- When created
    last_updated TIMESTAMP,            -- Last status change
    metadata JSONB                     -- Extra data
);

-- team_replies table schema
CREATE TABLE team_replies (
    id UUID PRIMARY KEY,
    issue_id TEXT,                     -- "I001"
    team_message TEXT,                 -- Reply content
    status TEXT,                       -- "solved"
    platform TEXT,                     -- "email"
    email_id TEXT,                     -- IMAP email ID
    full_text TEXT,                    -- Complete email
    created_at TIMESTAMP
);
```

### Saving Issue to Database

```python
def create_issue(self, issue_id, description, team_id, 
                platform='email', user_email=None):
    """Create a new issue in Supabase."""
    
    data = {
        "id": issue_id,
        "session_id": st.session_state.session_id,
        "description": description,
        "team_id": team_id,
        "platform": platform,
        "status": "ongoing",
        "user_email": user_email,
        "created_at": datetime.now().isoformat(),
        "last_updated": datetime.now().isoformat()
    }
    
    result = supabase_client.table("issues").insert(data).execute()
    return result
```

---

## User Experience Flow

### Complete Conversation Example

```
User Interface (Streamlit Chat)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

USER:
Hi, I can't login to my account

SAVI (Agent):
I understand you're having login issues. Let me help! 😊

✅ I've forwarded this to Technical Support (Issue: I001). 
They'll investigate and get back to you!

📧 To keep you updated, could you please share your email address?

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

USER:
user@example.com

SAVI:
Thank you! 📧 I've saved your email: user@example.com

You'll receive updates via email as Technical Support works on 
your issue I001.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[30 seconds later - automatic check finds team reply]

SYSTEM NOTIFICATION:
🔔 New update from Technical Support on Issue I001

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

TEAM REPLY (Technical Support):
We've resolved the login issue for Issue I001.

The problem was a stuck password reset token. We've cleared it 
and sent a new password reset link to user@example.com.

Please try logging in again. If you still have issues, let us know!

Status: ✅ Solved

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Email Templates

### 1. Issue Notification to Team

```
Subject: Customer Support Request - Session abc123 - Issue I001

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚨 NEW SUPPORT REQUEST
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Issue ID: I001
Session ID: abc123
Reported Time: 2026-02-10 10:30:00
User Email: user@example.com

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ISSUE DESCRIPTION:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

I can't login to my account

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FULL USER MESSAGE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

I can't login to my account. I keep getting "invalid password" 
error even though I'm sure it's correct. I've tried resetting 
my password twice but still no luck.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Please address this issue and reply to prageethtestuser@gmail.com 
with:

• Status update (solved/not_solved/ongoing)
• Resolution details
• Reference: Issue I001 | Session abc123

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

### 2. User Notification Email

```
Subject: ✅ Resolved: Support Request #abc123

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎉 GOOD NEWS - YOUR ISSUE HAS BEEN RESOLVED!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Hi user@example.com,

Your support request has been resolved by our Technical Support team.

Issue ID: I001
Session: abc123
Status: ✅ Solved

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TEAM RESPONSE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

We've resolved the login issue for Issue I001.

The problem was a stuck password reset token. We've cleared it 
and sent a new password reset link to user@example.com.

Please try logging in again. If you still have issues, let us know!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

If you have any more questions or need further assistance, 
feel free to start a new chat session at:
https://your-app-url.streamlit.app

Thank you for using Savi Support!

Best regards,
Savi AI Support System
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## Troubleshooting

### Common Issues

#### 1. "SMTP Authentication Error"

**Cause:** Wrong password or app password not enabled

**Solution:**
```bash
# Check .env file
SYSTEM_PASSWORD=abcdefghijklmnop  # Must be app password, not regular password

# Verify 2-Step Verification is enabled
# Generate new app password if needed
```

---

#### 2. "IMAP Connection Failed"

**Cause:** IMAP not enabled in Gmail settings

**Solution:**
1. Go to Gmail Settings
2. Click "Forwarding and POP/IMAP"
3. Enable IMAP
4. Save Changes

---

#### 3. "No Replies Found" (but team replied)

**Cause:** Issue ID not in subject or body

**Solution:**
- Tell team to include "Issue I001" in subject or body
- Check `lookback_days` (default 7 days)
- Verify team email matches database

```python
# Increase lookback period
reply_info = email_manager.check_email_replies(
    issue_id,
    team_email,
    lookback_days=30  # Check last 30 days
)
```

---

#### 4. "Status Not Detected Correctly"

**Cause:** Team reply doesn't use recognized keywords

**Solution:**
Add more keywords to detection function:

```python
def _detect_status_from_email(self, text):
    text_lower = text.lower()
    
    # Add custom keywords
    if any(keyword in text_lower for keyword in 
           ["solved", "resolved", "fixed", "completed", "CUSTOM_KEYWORD"]):
        return "solved"
    # ...
```

---

## Performance Considerations

### Email Checking Frequency

```python
# Current: Check every 30 seconds
if current_time - st.session_state.last_check_time > 30:
    check_team_replies_all_issues()

# For high-volume systems, increase interval
if current_time - st.session_state.last_check_time > 60:  # Every minute
    check_team_replies_all_issues()
```

### IMAP Connection Pooling

```python
# Current: New connection per check
# Better: Reuse connection

class EmailManager:
    def __init__(self):
        self.imap_connection = None
    
    def get_imap_connection(self):
        if not self.imap_connection:
            self.imap_connection = imaplib.IMAP4_SSL('imap.gmail.com')
            self.imap_connection.login(self.system_email, self.system_password)
        return self.imap_connection
```

---

## Security Best Practices

### 1. Environment Variables

```bash
# ✅ GOOD - Store credentials in .env
SYSTEM_PASSWORD=app_password_here

# ❌ BAD - Hardcode in code
system_password = "app_password_here"
```

### 2. App Passwords

```bash
# ✅ GOOD - Use app password
SYSTEM_PASSWORD=abcdefghijklmnop

# ❌ BAD - Use regular Gmail password
SYSTEM_PASSWORD=MyPassword123
```

### 3. Email Validation

```python
# Validate user email before saving
import re

def is_valid_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

if is_valid_email(user_input):
    st.session_state.user_email = user_input
else:
    st.error("Invalid email format")
```

---

## Summary - Key Points

### Email System Overview:

1. **SMTP Sending:** Gmail SMTP (port 587) with TLS encryption
2. **IMAP Checking:** Gmail IMAP (port 993) with SSL
3. **Authentication:** App passwords (NOT regular passwords)
4. **Auto-Check:** Every 30 seconds for new replies
5. **Status Detection:** Keyword-based parsing
6. **Database:** Supabase for persistent storage
7. **User Notification:** Email or chatbot

### Data Flow:

```
User Problem → AI Routes → Email Sent → Team Receives → 
Team Responds → System Checks → Status Updated → User Notified ✅
```

### Files Involved:

```
app22_both.py
├── EmailManager class (lines 911-1027)
├── send_issue_to_team() (lines 2189-2262)
├── check_team_replies_all_issues() (lines 2296-2349)
└── send_team_reply_to_user() (lines 2352-2507)

.env
├── SYSTEM_EMAIL=savichatbot@gmail.com
└── SYSTEM_PASSWORD=app_password

Supabase Tables
├── issues (issue tracking)
├── team_replies (team responses)
└── chat_history (conversation log)
```

---

**Version:** 1.0.0  
**Last Updated:** February 10, 2026  
**Status:** Production Ready
