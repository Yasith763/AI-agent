# 🤖 Savi AI Chatbot - Technical Documentation

> **Version:** app32_slack_and_email_with_voice.py  
> **Last Updated:** March 2026  
> **Platform:** Streamlit-based Multi-Channel Support System

---

## 📋 Table of Contents

1. [Executive Summary](#executive-summary)
2. [System Architecture](#system-architecture)
3. [Core Components](#core-components)
4. [Data Flow](#data-flow)
5. [Key Features](#key-features)
6. [Technology Stack](#technology-stack)
7. [Integration Points](#integration-points)
8. [Security & Authentication](#security--authentication)
9. [Database Schema](#database-schema)
10. [API & External Services](#api--external-services)
11. [Voice Processing Pipeline](#voice-processing-pipeline)
12. [RAG System](#rag-system)
13. [Issue Management Workflow](#issue-management-workflow)
14. [Deployment Guide](#deployment-guide)
15. [Troubleshooting](#troubleshooting)

---

## Executive Summary

**Savi** is an intelligent, multi-channel AI support chatbot that integrates **Email**, **Slack**, and **Voice** communication channels to provide unified customer support. Built on Google's Gemini AI, it features:

- 🎯 **Smart Team Routing** - Automatically routes issues to the right team based on keywords and context
- 🧠 **RAG-Enhanced AI** - Uses Retrieval-Augmented Generation for context-aware responses
- 🎤 **Voice Interface** - Supports voice input/output with speech recognition and text-to-speech
- 📊 **Real-time Tracking** - Issue tracking with Supabase database integration
- 🔄 **Platform Switching** - Seamless switching between Email and Slack platforms
- 📧 **Bi-directional Communication** - Monitors team replies and delivers them to users

---

## System Architecture

### High-Level Architecture Diagram

```mermaid
graph TB
    subgraph "User Interface Layer"
        UI[Streamlit Web UI]
        Voice[Voice Handler]
        Input[Text/Voice Input]
    end
    
    subgraph "Application Core"
        Main[Main Application]
        Session[Session Manager]
        State[State Management]
    end
    
    subgraph "AI Processing Layer"
        Gemini[Google Gemini AI]
        RAG[RAG System]
        Embeddings[Sentence Transformers]
        Instructions[Local Instructions]
    end
    
    subgraph "Communication Channels"
        Email[Email Manager]
        Slack[Slack Manager]
        SMTP[SMTP Server]
        IMAP[IMAP Server]
        SlackAPI[Slack API/Webhooks]
    end
    
    subgraph "Data Layer"
        Supabase[(Supabase Database)]
        Sessions[Sessions Table]
        Issues[Issues Table]
        Teams[Teams Table]
        Users[Users Table]
        Messages[Messages Table]
    end
    
    subgraph "External Services"
        GeminiAPI[Gemini API]
        SpeechAPI[Speech Recognition]
        TTSAPI[Text-to-Speech]
    end
    
    UI --> Main
    Voice --> Main
    Input --> Main
    
    Main --> Session
    Main --> Gemini
    Main --> RAG
    Main --> Email
    Main --> Slack
    
    RAG --> Embeddings
    RAG --> Instructions
    Gemini --> GeminiAPI
    
    Email --> SMTP
    Email --> IMAP
    Slack --> SlackAPI
    
    Session --> Supabase
    Gemini --> Supabase
    Email --> Supabase
    Slack --> Supabase
    
    Supabase --> Sessions
    Supabase --> Issues
    Supabase --> Teams
    Supabase --> Users
    Supabase --> Messages
    
    Voice --> SpeechAPI
    Voice --> TTSAPI
```

### Component Interaction Flow

```mermaid
sequenceDiagram
    participant User
    participant UI as Streamlit UI
    participant Voice as Voice Handler
    participant Agent as AI Agent
    participant RAG as RAG System
    participant Gemini as Gemini AI
    participant Channel as Email/Slack
    participant DB as Supabase DB
    
    User->>UI: Input Message (Text/Voice)
    
    alt Voice Input
        UI->>Voice: Capture Audio
        Voice->>Voice: Speech-to-Text
        Voice-->>UI: Transcribed Text
    end
    
    UI->>Agent: Process Message
    Agent->>DB: Save User Message
    Agent->>RAG: Search Relevant Context
    RAG-->>Agent: Return Context Chunks
    
    Agent->>Gemini: Generate Response + Context
    Gemini-->>Agent: AI Response + Team Routing
    
    Agent->>Agent: Parse Response (JSON + Text)
    
    alt Problem Requires Team
        Agent->>DB: Create Issue
        Agent->>Channel: Send to Team (Email/Slack)
        Channel-->>Agent: Confirmation
        Agent->>DB: Update Issue Status
    end
    
    Agent->>UI: Display Response
    
    alt Voice Response Enabled
        UI->>Voice: Generate Audio
        Voice->>Voice: Text-to-Speech
        Voice-->>UI: Play Audio
    end
    
    UI-->>User: Show Response
    
    loop Background Monitoring
        Agent->>Channel: Check for Team Replies
        Channel-->>Agent: New Reply
        Agent->>DB: Update Issue
        Agent->>UI: Notify User
    end
```

---

## Core Components

### 1. **LocalInstructionsService**

Manages AI behavior instructions from a local `instructions.txt` file.

```python
class LocalInstructionsService:
    - fetch_instructions()         # Load from instructions.txt
    - update_local_instructions()  # Update instructions file
    - get_instruction_summary()    # Get summary of instructions
```

**Purpose:** Provides the AI with domain-specific knowledge and response guidelines.

---

### 2. **RAG System (Retrieval-Augmented Generation)**

Enhances AI responses with relevant context from the instructions knowledge base.

```python
class RAGSystem:
    - build_knowledge_base()           # Build embeddings from instructions
    - chunk_text()                     # Split text into chunks (300 words, 50 overlap)
    - search_relevant_context()        # Find top-k relevant chunks
    - refresh_knowledge_base()         # Rebuild embeddings
```

**Technology:**
- Model: `all-MiniLM-L6-v2` (SentenceTransformer)
- Vector similarity: Cosine similarity
- Chunk size: 300 words with 50-word overlap

**Flow Diagram:**

```mermaid
graph LR
    A[Instructions.txt] --> B[Text Chunking]
    B --> C[Generate Embeddings]
    C --> D[Vector Store]
    
    E[User Query] --> F[Query Embedding]
    F --> G[Similarity Search]
    D --> G
    G --> H[Top-K Chunks]
    H --> I[Context for AI]
```

---

### 3. **SupabaseService**

Handles all database operations with Supabase PostgreSQL.

```python
class SupabaseService:
    - ensure_session()              # Create/update session
    - get_teams_from_supabase()     # Fetch teams by platform
    - save_user_info()              # Save/update user data
    - save_chat_message()           # Log chat messages
    - create_issue()                # Create support issue
    - update_issue_status()         # Update issue state
    - get_issues_by_session()       # Retrieve session issues
```

**Database Tables:**
- `sessions` - Chat sessions
- `users` - User profiles
- `teams` - Support teams configuration
- `issues` - Support tickets/issues
- `messages` - Chat message history

---

### 4. **EmailManager**

Manages email-based communication via SMTP/IMAP.

```python
class EmailManager:
    - send_email()                  # Send email via SMTP
    - check_replies()               # Check IMAP for replies
    - extract_reply_content()       # Parse email replies
    - get_thread_id()               # Extract thread identifiers
```

**Email Flow:**

```mermaid
graph TB
    A[User Issue] --> B{Create Email}
    B --> C[SMTP Send to Team]
    C --> D[Team Email Box]
    
    D --> E[Team Replies]
    E --> F[IMAP Monitor]
    F --> G{Parse Reply}
    G --> H[Extract Content]
    H --> I[Match to Issue ID]
    I --> J[Deliver to User]
```

**Configuration:**
- SMTP Server: Gmail (smtp.gmail.com:587)
- IMAP Server: Gmail (imap.gmail.com:993)
- Security: TLS/SSL

---

### 5. **SlackManager**

Manages Slack integration using Slack SDK and Webhooks.

```python
class SlackManager:
    - send_to_slack_webhook()       # Send message via webhook
    - send_to_slack_sdk()           # Send via Slack SDK
    - check_thread_replies()        # Monitor thread replies
    - send_direct_message()         # Send DM to user
```

**Slack Architecture:**

```mermaid
graph TB
    A[User Issue] --> B{Format Message}
    B --> C{Send Method}
    
    C -->|Webhook| D[Webhook URL]
    C -->|SDK| E[Slack API]
    
    D --> F[Team Channel]
    E --> F
    
    F --> G[Thread Reply]
    G --> H[SDK Monitor]
    H --> I[Parse Reply]
    I --> J{User Has Slack ID?}
    
    J -->|Yes| K[Direct Message]
    J -->|No| L[Show in UI]
```

**Features:**
- Webhook posting to channels
- Thread-based conversations
- Direct message support
- Real-time reply monitoring

---

### 6. **VoiceHandler**

Processes voice input/output using speech recognition and TTS.

```python
class VoiceHandler:
    - recognize_speech_from_mic()   # Convert speech to text
    - recognize_speech_from_file()  # Process audio file
    - generate_speech()             # Text-to-speech conversion
    - clean_text_for_display()      # Remove emoji artifacts
```

**Supported Engines:**
- **Speech Recognition:** Google Speech Recognition API
- **Text-to-Speech:** 
  - pyttsx3 (offline, real-time)
  - gTTS (online, better quality)

**Voice Processing Pipeline:**

```mermaid
graph LR
    subgraph Input
        A[Microphone] --> B[Audio Capture]
        C[Audio File Upload] --> B
    end
    
    B --> D[Speech Recognition]
    D --> E[Transcribed Text]
    E --> F[AI Processing]
    
    F --> G[AI Response Text]
    
    subgraph Output
        G --> H{TTS Engine}
        H -->|pyttsx3| I[Offline TTS]
        H -->|gTTS| J[Online TTS]
        I --> K[Audio Playback]
        J --> K
    end
```

---

## Data Flow

### End-to-End Message Processing

```mermaid
flowchart TD
    Start([User Sends Message]) --> Input{Input Type?}
    
    Input -->|Text| A[Text Input]
    Input -->|Voice| B[Voice Input]
    Input -->|Audio File| C[Audio Upload]
    
    B --> STT[Speech-to-Text]
    C --> STT
    STT --> A
    
    A --> SaveUser[Save User Message to DB]
    SaveUser --> CheckGreeting{Is Greeting?}
    
    CheckGreeting -->|Yes| SimpleResponse[Simple Greeting Response]
    CheckGreeting -->|No| RAG[RAG: Search Relevant Context]
    
    RAG --> BuildPrompt[Build Prompt with Context]
    BuildPrompt --> Gemini[Send to Gemini AI]
    
    Gemini --> ParseResponse[Parse AI Response]
    ParseResponse --> ValidateJSON{Contains Team Routing?}
    
    ValidateJSON -->|No| DisplayOnly[Display Response Only]
    ValidateJSON -->|Yes| CreateIssue[Create Issue in DB]
    
    CreateIssue --> Platform{Platform?}
    
    Platform -->|Email| SendEmail[Send via SMTP]
    Platform -->|Slack| SendSlack[Send via Slack API]
    
    SendEmail --> UpdateStatus[Update Issue Status]
    SendSlack --> UpdateStatus
    
    UpdateStatus --> DisplayResponse[Display Response to User]
    SimpleResponse --> DisplayResponse
    DisplayOnly --> DisplayResponse
    
    DisplayResponse --> VoiceEnabled{Voice Enabled?}
    
    VoiceEnabled -->|Yes| TTS[Generate Audio]
    VoiceEnabled -->|No| End([End])
    
    TTS --> PlayAudio[Play Audio Response]
    PlayAudio --> End
    
    UpdateStatus --> Monitor[Background: Monitor Team Replies]
    Monitor --> CheckReplies{New Reply?}
    CheckReplies -->|Yes| NotifyUser[Notify User of Reply]
    CheckReplies -->|No| Wait[Wait 30s]
    Wait --> Monitor
    NotifyUser --> End
```

---

## Key Features

### 1. **Multi-Platform Support**

| Platform | Communication Method | Reply Monitoring | Real-time |
|----------|---------------------|------------------|-----------|
| **Email** | SMTP/IMAP | IMAP polling (30s) | No |
| **Slack** | Webhooks + SDK | Thread monitoring | Yes |

### 2. **Smart Team Routing**

The system automatically routes issues based on:

1. **Keyword Matching**: Each team has configured keywords
2. **Context Analysis**: AI analyzes the message intent
3. **Platform Availability**: Teams configured for specific platforms
4. **Fallback Logic**: Default team if no match found

**Routing Algorithm:**

```mermaid
graph TD
    A[User Message] --> B[Extract Keywords]
    B --> C{Check Teams}
    
    C --> D[Match Keywords]
    D --> E{Found Match?}
    
    E -->|Yes| F[Select Best Match]
    E -->|No| G[AI Context Analysis]
    
    G --> H{AI Found Team?}
    H -->|Yes| F
    H -->|No| I[Use Default Team]
    
    F --> J[Return Team Config]
    I --> J
    J --> K[Create & Route Issue]
```

### 3. **Issue Priority System**

Issues are assigned priorities (1-3):
- **Priority 1**: Urgent (billing, access issues)
- **Priority 2**: Normal (general inquiries)
- **Priority 3**: Low (feedback, suggestions)

### 4. **Session Management**

Each user session includes:
- Unique Session ID (UUID)
- Platform context (email/slack)
- User contact info (email or Slack ID)
- Active issues tracking
- Chat history
- Last activity timestamp

**Session State Diagram:**

```mermaid
stateDiagram-v2
    [*] --> New: User Starts Chat
    New --> Active: First Message
    Active --> WaitingTeam: Issue Created
    WaitingTeam --> Active: Team Responds
    Active --> Idle: No Activity (30min)
    Idle --> Active: New Message
    Active --> Closed: User Ends Session
    Closed --> [*]
```

---

## Technology Stack

### Programming & Frameworks
- **Python 3.8+**
- **Streamlit** - Web UI framework
- **Google Generative AI (Gemini)** - LLM engine

### AI & ML
- **Google Gemini 2.5 Flash** - Primary AI model
- **Sentence Transformers** - Embedding generation
- **all-MiniLM-L6-v2** - Embedding model
- **NumPy** - Vector operations

### Communication APIs
- **smtplib** - Email sending
- **imaplib** - Email receiving
- **Slack SDK** - Slack integration
- **Slack Webhooks** - Channel posting

### Voice Processing
- **SpeechRecognition** - Speech-to-text
- **pyttsx3** - Offline TTS
- **gTTS** - Online TTS (Google)

### Database & Storage
- **Supabase** - PostgreSQL database
- **Google Sheets API** - Legacy support
- **gspread** - Sheets integration

### Utilities
- **python-dotenv** - Environment variables
- **pandas** - Data manipulation
- **requests** - HTTP client

---

## Integration Points

### 1. **Gemini AI Integration**

```python
# Configuration
genai.configure(api_key=GEMINI_API_KEY)
MODEL = genai.GenerativeModel('gemini-2.5-flash')

# Usage
response = MODEL.generate_content([instructions + prompt])
```

**Prompt Structure:**
```
INSTRUCTIONS (from instructions.txt)
+
SESSION INFO (platform, user, issues)
+
AVAILABLE TEAMS (platform-specific)
+
CHAT HISTORY (last 3 messages)
+
RAG CONTEXT (relevant chunks)
+
USER MESSAGE
```

### 2. **Supabase Integration**

**Connection:**
```python
from supabase import create_client
supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
```

**Common Operations:**
```python
# Insert
response = supabase_client.table('issues').insert(data).execute()

# Query
response = supabase_client.table('teams').select('*').eq('platform', 'email').execute()

# Update
response = supabase_client.table('issues').update({'status': 'resolved'}).eq('id', issue_id).execute()
```

### 3. **Slack Integration**

**Two Methods:**

**A) Webhooks (Simple posting):**
```python
webhook = WebhookClient(webhook_url)
webhook.send(text="Message", blocks=[...])
```

**B) SDK (Advanced features):**
```python
client = WebClient(token=SLACK_BOT_TOKEN)
response = client.chat_postMessage(
    channel='#support',
    text='New issue',
    thread_ts=thread_id
)
```

### 4. **Email Integration**

**SMTP Sending:**
```python
server = smtplib.SMTP('smtp.gmail.com', 587)
server.starttls()
server.login(SYSTEM_EMAIL, SYSTEM_PASSWORD)
server.send_message(msg)
```

**IMAP Receiving:**
```python
mail = imaplib.IMAP4_SSL('imap.gmail.com')
mail.login(SYSTEM_EMAIL, SYSTEM_PASSWORD)
mail.select('inbox')
status, messages = mail.search(None, 'UNSEEN')
```

---

## Security & Authentication

### Environment Variables (.env)

```bash
# Required
GEMINI_API_KEY=your_gemini_api_key
SYSTEM_PASSWORD=your_email_app_password

# Optional
SLACK_BOT_TOKEN=xoxb-your-slack-token
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key
```

### Security Measures

1. **API Keys**: Stored in environment variables, never hardcoded
2. **Email**: Uses app-specific passwords (not account password)
3. **Slack**: OAuth tokens with limited scopes
4. **Database**: Supabase RLS (Row Level Security) policies
5. **Input Validation**: All user inputs validated before processing
6. **Session Isolation**: Each session is isolated with unique ID

### Recommended Slack Scopes

```
chat:write        # Send messages
channels:read     # List channels
channels:history  # Read channel messages
im:write          # Send DMs
users:read        # Read user info
```

---

## Database Schema

### Tables Overview

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : has
    USERS ||--o{ ISSUES : creates
    TEAMS ||--o{ ISSUES : handles
    SESSIONS ||--o{ MESSAGES : contains
    SESSIONS ||--o{ ISSUES : tracks
    
    USERS {
        uuid id PK
        string email
        string slack_id
        timestamp created_at
    }
    
    TEAMS {
        uuid id PK
        string team_name
        string platform
        string email
        string slack_channel
        string webhook_url
        jsonb keywords
        boolean is_active
    }
    
    SESSIONS {
        uuid id PK
        string session_id UK
        string platform
        uuid user_id FK
        string user_email
        string user_slack_id
        string status
        timestamp created_at
        timestamp last_activity
    }
    
    ISSUES {
        uuid id PK
        string issue_id UK
        uuid session_id FK
        uuid team_id FK
        string description
        string status
        string platform
        integer priority
        string email_thread_id
        string slack_thread_ts
        timestamp created_at
        timestamp resolved_at
    }
    
    MESSAGES {
        uuid id PK
        uuid session_id FK
        string role
        text message
        string platform
        string team_name
        string routed_email
        timestamp created_at
    }
```

### Table Details

#### **users**
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE,
    slack_id VARCHAR(100) UNIQUE,
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### **teams**
```sql
CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    team_name VARCHAR(255) NOT NULL,
    platform VARCHAR(50) NOT NULL, -- 'email', 'slack', 'both'
    email VARCHAR(255),
    slack_channel VARCHAR(100),
    webhook_url TEXT,
    keywords JSONB,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### **sessions**
```sql
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(100) UNIQUE NOT NULL,
    platform VARCHAR(50) NOT NULL,
    user_email VARCHAR(255),
    user_slack_id VARCHAR(100),
    status VARCHAR(50) DEFAULT 'ongoing', -- 'ongoing', 'idle', 'closed'
    created_at TIMESTAMP DEFAULT NOW(),
    last_activity TIMESTAMP DEFAULT NOW()
);
```

#### **issues**
```sql
CREATE TABLE issues (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    issue_id VARCHAR(50) UNIQUE NOT NULL,
    session_id VARCHAR(100) REFERENCES sessions(session_id),
    team_id UUID REFERENCES teams(id),
    description TEXT,
    status VARCHAR(50) DEFAULT 'created', -- 'created', 'ongoing', 'resolved'
    platform VARCHAR(50),
    priority INTEGER DEFAULT 2, -- 1=urgent, 2=normal, 3=low
    user_email VARCHAR(255),
    user_slack_id VARCHAR(100),
    email_thread_id VARCHAR(255),
    slack_thread_ts VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW(),
    resolved_at TIMESTAMP
);
```

#### **messages**
```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(100) REFERENCES sessions(session_id),
    role VARCHAR(50) NOT NULL, -- 'user', 'agent', 'team'
    message TEXT NOT NULL,
    platform VARCHAR(50),
    team_name VARCHAR(255),
    routed_email VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);
```

---

## API & External Services

### 1. **Google Gemini API**

**Endpoint:** `generativeai.GenerativeModel`

**Request:**
```python
response = MODEL.generate_content([prompt])
```

**Rate Limits:** 
- 60 requests per minute
- 1500 requests per day (free tier)

**Error Handling:**
- Retry logic with exponential backoff
- Fallback to template responses

---

### 2. **Slack API**

**Base URL:** `https://slack.com/api/`

**Key Methods:**

| Method | Purpose | Rate Limit |
|--------|---------|------------|
| `chat.postMessage` | Send message | Tier 3: 50/min |
| `conversations.history` | Read messages | Tier 3: 50/min |
| `conversations.replies` | Read thread | Tier 3: 50/min |
| `chat.postEphemeral` | Send DM | Tier 4: 100/min |

**Authentication:** Bearer token in headers
```python
headers = {'Authorization': f'Bearer {SLACK_BOT_TOKEN}'}
```

---

### 3. **Email Servers**

**SMTP (Outgoing):**
- Server: `smtp.gmail.com:587`
- Security: STARTTLS
- Authentication: OAuth2 or App Password

**IMAP (Incoming):**
- Server: `imap.gmail.com:993`
- Security: SSL/TLS
- Polling: Every 30 seconds

---

### 4. **Supabase REST API**

**Auto-generated REST endpoints:**
```
GET    /rest/v1/teams?platform=eq.email
POST   /rest/v1/issues
PATCH  /rest/v1/issues?id=eq.{uuid}
DELETE /rest/v1/sessions?session_id=eq.{id}
```

**Authentication:** API Key in headers
```python
headers = {
    'apikey': SUPABASE_KEY,
    'Authorization': f'Bearer {SUPABASE_KEY}'
}
```

---

## Voice Processing Pipeline

### Speech-to-Text Flow

```mermaid
flowchart LR
    A[Audio Input] --> B{Source Type}
    
    B -->|Microphone| C[Record Audio]
    B -->|File Upload| D[Read File]
    
    C --> E[Audio Data]
    D --> E
    
    E --> F[Google Speech API]
    F --> G{Recognition Success?}
    
    G -->|Yes| H[Return Transcription]
    G -->|No| I[Error: Try Again]
    
    H --> J[Display Text]
    J --> K[Process as Regular Input]
```

### Text-to-Speech Flow

```mermaid
flowchart LR
    A[AI Response Text] --> B[Clean Text]
    B --> C{TTS Engine}
    
    C -->|pyttsx3| D[Offline Processing]
    C -->|gTTS| E[Online Processing]
    
    D --> F[Generate Audio File]
    E --> F
    
    F --> G[Save as MP3/WAV]
    G --> H[Auto-play in UI]
    H --> I[Delete Temp File]
```

### Voice Handler Implementation

```python
class VoiceHandler:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.mic_available = self._check_mic()
        self.tts_engine = self._init_tts()
    
    def recognize_speech_from_mic(self, timeout=5):
        """Capture and transcribe speech from microphone"""
        with sr.Microphone() as source:
            # Adjust for ambient noise
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
            
            # Listen for speech
            audio = self.recognizer.listen(source, timeout=timeout)
            
            # Convert to text using Google
            text = self.recognizer.recognize_google(audio)
            return text
    
    def generate_speech(self, text, use_online=True):
        """Convert text to speech audio file"""
        if use_online:
            # gTTS (better quality)
            from gtts import gTTS
            tts = gTTS(text=text, lang='en', slow=False)
            filename = f"response_{uuid.uuid4()}.mp3"
            tts.save(filename)
            return filename
        else:
            # pyttsx3 (offline)
            self.tts_engine.save_to_file(text, filename)
            self.tts_engine.runAndWait()
            return filename
```

---

## RAG System

### Architecture

The RAG (Retrieval-Augmented Generation) system enhances AI responses by providing relevant context from the knowledge base.

```mermaid
graph TB
    subgraph Knowledge Base
        A[instructions.txt] --> B[Text Chunking]
        B --> C[Chunk 1: 300 words]
        B --> D[Chunk 2: 300 words]
        B --> E[Chunk N: 300 words]
    end
    
    subgraph Embedding Generation
        C --> F[Embedding Model]
        D --> F
        E --> F
        F --> G[Vector Database]
    end
    
    subgraph Query Processing
        H[User Query] --> I[Query Embedding]
        I --> J[Cosine Similarity Search]
        G --> J
    end
    
    subgraph Context Retrieval
        J --> K[Top-K Chunks]
        K --> L[Concatenate Context]
        L --> M[Send to Gemini AI]
    end
```

### Embedding Model

**Model:** `all-MiniLM-L6-v2`
- **Dimensions:** 384
- **Performance:** Fast, efficient
- **Use case:** Semantic search, similarity matching

### Chunking Strategy

```python
def chunk_text(text, chunk_size=300, overlap=50):
    """
    Split text into overlapping chunks
    
    Args:
        chunk_size: Number of words per chunk
        overlap: Number of overlapping words between chunks
    
    Returns:
        List of text chunks
    """
    words = text.split()
    chunks = []
    
    for i in range(0, len(words), chunk_size - overlap):
        chunk = ' '.join(words[i:i + chunk_size])
        chunks.append(chunk)
    
    return chunks
```

**Example:**
- Original text: 1000 words
- Chunk size: 300 words
- Overlap: 50 words
- Result: ~5 chunks with context preservation

### Similarity Search

```python
def search_relevant_context(query, top_k=3):
    """
    Find most relevant chunks for a query
    
    Process:
    1. Generate query embedding
    2. Calculate cosine similarity with all chunks
    3. Sort by similarity score
    4. Return top-k chunks
    """
    query_embedding = model.encode(query)
    
    similarities = []
    for chunk_embedding in embeddings:
        # Cosine similarity
        similarity = np.dot(query_embedding, chunk_embedding) / 
                    (np.linalg.norm(query_embedding) * 
                     np.linalg.norm(chunk_embedding))
        similarities.append(similarity)
    
    # Get top-k indices
    top_indices = np.argsort(similarities)[-top_k:][::-1]
    return [knowledge_base[i] for i in top_indices]
```

---

## Issue Management Workflow

### Issue Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Created: User Reports Problem
    Created --> Routing: AI Identifies Team
    Routing --> Sent: Send to Team (Email/Slack)
    Sent --> Ongoing: Team Acknowledges
    Ongoing --> InProgress: Team Working
    InProgress --> Ongoing: Updates
    InProgress --> PendingUser: Waiting for User
    PendingUser --> Ongoing: User Responds
    Ongoing --> Resolved: Team Resolves
    Resolved --> Closed: User Confirms
    Closed --> [*]
    
    Sent --> Failed: Send Error
    Failed --> Retry: Retry Send
    Retry --> Sent: Success
    Retry --> Cancelled: Max Retries
    Cancelled --> [*]
```

### Issue Creation Process

```mermaid
sequenceDiagram
    participant User
    participant AI
    participant IssueManager
    participant TeamRouter
    participant Channel
    participant Database
    
    User->>AI: Report Problem
    AI->>AI: Analyze Intent
    AI->>TeamRouter: Find Matching Team
    TeamRouter-->>AI: Team Config
    
    AI->>IssueManager: Create Issue
    IssueManager->>Database: Insert Issue Record
    Database-->>IssueManager: Issue ID (I001)
    
    IssueManager->>Channel: Send to Team
    
    alt Email Platform
        Channel->>Channel: Format Email
        Channel->>Channel: SMTP Send
    else Slack Platform
        Channel->>Channel: Format Slack Block
        Channel->>Channel: Webhook/SDK Send
    end
    
    Channel-->>IssueManager: Send Confirmation
    IssueManager->>Database: Update Status = 'ongoing'
    IssueManager-->>AI: Issue Created
    AI-->>User: Confirmation Message
```

### Priority Assignment

```python
def determine_priority(user_message):
    """
    Determine issue priority based on keywords
    
    Returns:
        1: Urgent
        2: Normal (default)
        3: Low
    """
    urgent_keywords = ['urgent', 'asap', 'emergency', 'critical', 
                       'down', 'not working', 'broken', 'billing']
    low_keywords = ['feedback', 'suggestion', 'feature request', 
                    'enhancement']
    
    message_lower = user_message.lower()
    
    if any(keyword in message_lower for keyword in urgent_keywords):
        return 1
    elif any(keyword in message_lower for keyword in low_keywords):
        return 3
    else:
        return 2
```

### Reply Monitoring

**Email Monitoring:**
```python
def check_email_replies():
    """Check IMAP inbox for team replies"""
    mail = imaplib.IMAP4_SSL('imap.gmail.com')
    mail.login(SYSTEM_EMAIL, SYSTEM_PASSWORD)
    mail.select('inbox')
    
    # Search for unread emails
    _, messages = mail.search(None, 'UNSEEN')
    
    for msg_num in messages[0].split():
        # Fetch email
        _, msg_data = mail.fetch(msg_num, '(RFC822)')
        email_body = msg_data[0][1]
        message = email.message_from_bytes(email_body)
        
        # Extract issue ID from subject
        subject = message['subject']
        issue_id = extract_issue_id(subject)
        
        if issue_id:
            # Get reply content
            reply_text = extract_reply_content(message)
            
            # Update issue and notify user
            update_issue_reply(issue_id, reply_text)
```

**Slack Monitoring:**
```python
def check_slack_replies(thread_ts, channel_id):
    """Check Slack thread for replies"""
    client = WebClient(token=SLACK_BOT_TOKEN)
    
    response = client.conversations_replies(
        channel=channel_id,
        ts=thread_ts
    )
    
    messages = response['messages']
    
    # Filter out bot's own messages
    team_replies = [msg for msg in messages 
                   if msg.get('user') != bot_user_id 
                   and msg['ts'] != thread_ts]
    
    return team_replies
```

---

## Deployment Guide

### Prerequisites

1. **Python 3.8 or higher**
2. **pip** package manager
3. **Git** (optional)

### Installation Steps

#### 1. Clone/Download the Repository

```bash
git clone <repository-url>
cd <project-directory>
```

#### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

#### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**requirements.txt:**
```
streamlit>=1.28.0
google-generativeai>=0.3.0
python-dotenv>=1.0.0
supabase>=1.0.0
slack-sdk>=3.19.0
sentence-transformers>=2.2.0
numpy>=1.24.0
pandas>=2.0.0
gspread>=5.10.0
google-auth>=2.22.0
SpeechRecognition>=3.10.0
pyttsx3>=2.90
gtts>=2.3.0
requests>=2.31.0
```

#### 4. Configure Environment Variables

Create `.env` file:

```bash
# Required
GEMINI_API_KEY=your_gemini_api_key_here
SYSTEM_PASSWORD=your_gmail_app_password

# Optional but recommended
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_KEY=your_supabase_anon_key
```

#### 5. Create Instructions File

Create `instructions.txt` with AI behavior guidelines:

```
# AI Assistant Instructions

You are Savi, a helpful support assistant...
[Your custom instructions here]
```

#### 6. Run the Application

```bash
streamlit run app32_slack_and_email_with_voice.py
```

The app will open in your browser at `http://localhost:8501`

---

### Docker Deployment (Optional)

**Dockerfile:**
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501

CMD ["streamlit", "run", "app32_slack_and_email_with_voice.py", 
     "--server.port=8501", "--server.address=0.0.0.0"]
```

**Build and Run:**
```bash
docker build -t savi-chatbot .
docker run -p 8501:8501 --env-file .env savi-chatbot
```

---

### Supabase Setup

#### 1. Create Supabase Project

1. Go to [supabase.com](https://supabase.com)
2. Create new project
3. Note the Project URL and Anon Key

#### 2. Create Tables

Run these SQL commands in Supabase SQL Editor:

```sql
-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE,
    slack_id VARCHAR(100) UNIQUE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Teams table
CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    team_name VARCHAR(255) NOT NULL,
    platform VARCHAR(50) NOT NULL CHECK (platform IN ('email', 'slack', 'both')),
    email VARCHAR(255),
    slack_channel VARCHAR(100),
    webhook_url TEXT,
    keywords JSONB,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Sessions table
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(100) UNIQUE NOT NULL,
    platform VARCHAR(50) NOT NULL,
    user_email VARCHAR(255),
    user_slack_id VARCHAR(100),
    status VARCHAR(50) DEFAULT 'ongoing',
    created_at TIMESTAMP DEFAULT NOW(),
    last_activity TIMESTAMP DEFAULT NOW()
);

-- Issues table
CREATE TABLE issues (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    issue_id VARCHAR(50) UNIQUE NOT NULL,
    session_id VARCHAR(100) REFERENCES sessions(session_id),
    team_id UUID REFERENCES teams(id),
    description TEXT,
    status VARCHAR(50) DEFAULT 'created',
    platform VARCHAR(50),
    priority INTEGER DEFAULT 2,
    user_email VARCHAR(255),
    user_slack_id VARCHAR(100),
    email_thread_id VARCHAR(255),
    slack_thread_ts VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW(),
    resolved_at TIMESTAMP
);

-- Messages table
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(100) REFERENCES sessions(session_id),
    role VARCHAR(50) NOT NULL,
    message TEXT NOT NULL,
    platform VARCHAR(50),
    team_name VARCHAR(255),
    routed_email VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_sessions_session_id ON sessions(session_id);
CREATE INDEX idx_issues_session_id ON issues(session_id);
CREATE INDEX idx_issues_status ON issues(status);
CREATE INDEX idx_messages_session_id ON messages(session_id);
CREATE INDEX idx_teams_platform ON teams(platform);
```

#### 3. Insert Sample Teams

```sql
INSERT INTO teams (team_name, platform, email, keywords, is_active) VALUES
('Technical Support', 'email', 'tech@example.com', 
 '["technical", "error", "bug", "not working", "broken"]', true),
 
('Billing Team', 'email', 'billing@example.com', 
 '["billing", "payment", "invoice", "charge", "subscription"]', true),
 
('Product Team', 'slack', null, 
 '["feature", "suggestion", "improvement", "enhancement"]', true);

-- Get slack channel and add webhook
UPDATE teams 
SET slack_channel = '#support-tickets',
    webhook_url = 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL'
WHERE team_name = 'Product Team';
```

---

### Gmail App Password Setup

1. Enable 2-Factor Authentication on Gmail
2. Go to Google Account → Security → 2-Step Verification
3. Scroll to "App passwords"
4. Generate new app password for "Mail"
5. Copy the 16-character password
6. Add to `.env` as `SYSTEM_PASSWORD`

---

### Slack Bot Setup

#### 1. Create Slack App

1. Go to [api.slack.com/apps](https://api.slack.com/apps)
2. Click "Create New App" → "From scratch"
3. Name it (e.g., "Savi Support Bot")
4. Choose workspace

#### 2. Configure Permissions

**OAuth & Permissions** → **Scopes**:
- `chat:write` - Send messages
- `channels:read` - List channels
- `channels:history` - Read messages
- `im:write` - Send DMs
- `users:read` - Read user info

#### 3. Install to Workspace

1. Click "Install to Workspace"
2. Authorize the app
3. Copy the "Bot User OAuth Token" (starts with `xoxb-`)
4. Add to `.env` as `SLACK_BOT_TOKEN`

#### 4. Enable Webhooks (Optional)

1. **Incoming Webhooks** → Toggle ON
2. Click "Add New Webhook to Workspace"
3. Select channel (e.g., #support-tickets)
4. Copy webhook URL
5. Add to Supabase teams table

---

## Troubleshooting

### Common Issues

#### 1. **Gemini API Errors**

**Error:** `GEMINI_API_KEY not found`
- **Solution:** Check `.env` file exists with valid API key
- Get key from: [makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey)

**Error:** `Rate limit exceeded`
- **Solution:** Wait 1 minute or upgrade to paid tier
- Free tier: 60 requests/min, 1500/day

---

#### 2. **Email Not Sending**

**Error:** `Authentication failed`
- **Solution:** Use App Password, not account password
- Enable "Less secure app access" (not recommended)

**Error:** `SMTP connection timeout`
- **Solution:** Check firewall allows port 587
- Try using port 465 with SSL

---

#### 3. **Slack Integration Issues**

**Error:** `not_authed` or `invalid_auth`
- **Solution:** Regenerate Bot Token
- Reinstall app to workspace

**Error:** `channel_not_found`
- **Solution:** Invite bot to channel: `/invite @SaviBot`
- Check channel name spelling

---

#### 4. **Voice Recognition Not Working**

**Error:** `SpeechRecognition not available`
- **Solution:** Install package: `pip install SpeechRecognition`
- Install PyAudio: `pip install pyaudio`

**macOS PyAudio error:**
```bash
brew install portaudio
pip install pyaudio
```

**Windows PyAudio error:**
```bash
pip install pipwin
pipwin install pyaudio
```

---

#### 5. **Supabase Connection Failed**

**Error:** `Connection refused`
- **Solution:** Check `SUPABASE_URL` format: `https://xxx.supabase.co`
- Verify API key is the "anon/public" key

**Error:** `Table doesn't exist`
- **Solution:** Run table creation SQL in Supabase SQL Editor
- Check table names match exactly (case-sensitive)

---

#### 6. **RAG System Errors**

**Error:** `SentenceTransformer model download failed`
- **Solution:** Ensure internet connection
- Manually download: 
  ```python
  from sentence_transformers import SentenceTransformer
  model = SentenceTransformer('all-MiniLM-L6-v2')
  ```

**Error:** `instructions.txt not found`
- **Solution:** Create file in project root
- Add sample instructions or copy from template

---

### Debug Mode

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

Or set in Streamlit:

```bash
streamlit run app32_slack_and_email_with_voice.py --logger.level=debug
```

---

### Performance Optimization

#### 1. **RAG System Caching**

```python
@st.cache_resource
def load_rag_model():
    return SentenceTransformer('all-MiniLM-L6-v2')
```

#### 2. **Database Connection Pooling**

Use Supabase's built-in connection pooling.

#### 3. **Reduce API Calls**

- Cache Gemini responses for similar queries
- Use RAG to reduce prompt size
- Batch database operations

---

## Conclusion

Savi is a comprehensive AI-powered support system that:
- ✅ Handles multi-channel communication (Email + Slack)
- ✅ Uses advanced AI (Gemini) with RAG enhancement
- ✅ Supports voice interactions
- ✅ Tracks issues end-to-end
- ✅ Routes intelligently to teams
- ✅ Scales with Supabase backend

**Key Strengths:**
1. **Intelligent routing** based on keywords and context
2. **Real-time monitoring** of team responses
3. **Voice accessibility** for hands-free operation
4. **Persistent storage** with Supabase
5. **Flexible platform** switching

**Future Enhancements:**
- Multi-language support
- Advanced analytics dashboard
- Sentiment analysis
- Automated follow-ups
- Integration with ticketing systems (Jira, Zendesk)

---

## Appendix

### File Structure

```
project/
├── app32_slack_and_email_with_voice.py  # Main application
├── voice_handler.py                      # Voice processing
├── ui_components.py                      # UI components
├── instructions.txt                      # AI instructions
├── styles.css                            # Custom CSS
├── .env                                  # Environment variables
├── requirements.txt                      # Dependencies
└── README.md                             # Documentation
```

### Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | ✅ | - | Google Gemini API key |
| `SYSTEM_PASSWORD` | ✅ | - | Gmail app password |
| `SLACK_BOT_TOKEN` | ⚪ | "" | Slack bot OAuth token |
| `SUPABASE_URL` | ⚪ | None | Supabase project URL |
| `SUPABASE_KEY` | ⚪ | None | Supabase anon key |

### Version History

- **v1.0** - Initial release (app26)
- **v2.0** - Added Slack integration (app27-app29)
- **v3.0** - Voice support (app30-app31)
- **v4.0** - RAG system + Supabase (app32) ← Current

---

**Documentation Generated:** March 2026  
**Maintained by:** Development Team  
**License:** Proprietary

For support or questions, contact: support@example.com
