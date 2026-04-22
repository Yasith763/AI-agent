import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time
import random
import google.generativeai as genai
from dotenv import load_dotenv
import os
import traceback
import re
from datetime import datetime, timedelta
import uuid
import imaplib
import email
import json
import threading
import tempfile

# ────────────────────────────────────────────────
# Voice Processing Imports
# ────────────────────────────────────────────────
try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False

# Try to import TTS engines
TTS_ENGINE = None
try:
    import pyttsx3
    TTS_ENGINE = "pyttsx3"
except ImportError:
    try:
        from gtts import gTTS
        TTS_ENGINE = "gtts"
    except ImportError:
        TTS_ENGINE = None

# ────────────────────────────────────────────────
# RAG System imports
# ────────────────────────────────────────────────
from sentence_transformers import SentenceTransformer
import numpy as np
from typing import List, Tuple

# ────────────────────────────────────────────────
# Slack Integration Imports
# ────────────────────────────────────────────────
import requests
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from slack_sdk.webhook import WebhookClient

# ────────────────────────────────────────────────
# Supabase imports
# ────────────────────────────────────────────────
try:
    from supabase import create_client, Client
    import hashlib
    SUPABASE_AVAILABLE = True
except ImportError:
    SUPABASE_AVAILABLE = False
    st.warning("Supabase not installed. Run: pip install supabase")

# ────────────────────────────────────────────────
# Load environment variables
# ────────────────────────────────────────────────
load_dotenv()

# Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    st.error("GEMINI_API_KEY not found in .env file!")
    st.stop()

# Email Configuration
SYSTEM_EMAIL = "prageethtestuser@gmail.com"  # savichatbot@gmail.com
SYSTEM_PASSWORD = os.getenv("SYSTEM_PASSWORD")

# Slack Configuration
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")

# Supabase credentials
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# Google Docs Configuration - SIMPLIFIED APPROACH
GOOGLE_DOCS_ID = "1FpJgTCfE2l6Rj2VcixmY_c8H_JY7wkzRwYhTOfm8vCk"
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")

# Configure Gemini
genai.configure(api_key=GEMINI_API_KEY)
MODEL = genai.GenerativeModel('gemini-2.5-flash')

# Google credentials (for backup sheets only)
SCOPE = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]

# ────────────────────────────────────────────────
# SIMPLIFIED Google Docs Service Class
# ────────────────────────────────────────────────
class GoogleDocsService:
    def __init__(self):
        self.doc_id = GOOGLE_DOCS_ID
        self.google_api_key = GOOGLE_API_KEY
        self.use_direct_api = bool(self.google_api_key)
        
        if not self.use_direct_api:
            st.sidebar.warning("⚠️ GOOGLE_API_KEY not found - using local instructions")
    
    def fetch_instructions_via_api(self):
        """Fetch instructions from Google Docs using Google Docs API."""
        try:
            import requests
            
            # Using Google Docs API
            url = f"https://www.googleapis.com/drive/v3/files/{self.doc_id}/export"
            
            params = {
                'mimeType': 'text/plain',
                'key': self.google_api_key
            }
            
            response = requests.get(url, params=params)
            
            if response.status_code == 200:
                content = response.text
                if content:
                    st.sidebar.success(f"✓ Loaded {len(content)} chars from Google Docs API")
                    return content
                else:
                    st.sidebar.warning("Google Docs content empty - using fallback")
                    return self.get_fallback_instructions()
            else:
                st.sidebar.error(f"Google Docs API error: {response.status_code}")
                return self.get_fallback_instructions()
                
        except Exception as e:
            st.sidebar.error(f"Google Docs API fetch failed: {str(e)}")
            return self.get_fallback_instructions()
    
    def fetch_instructions_from_file(self):
        """Fallback: Load instructions from a local text file."""
        try:
            # Try to load from a local file
            if os.path.exists("instructions.txt"):
                with open("instructions.txt", "r", encoding="utf-8") as f:
                    content = f.read()
                st.sidebar.info("ℹ️ Loaded instructions from local file")
                return content
            
            # If file doesn't exist, create it with default instructions
            default_instructions = self.get_fallback_instructions()
            with open("instructions.txt", "w", encoding="utf-8") as f:
                f.write(default_instructions)
            
            st.sidebar.info("ℹ️ Created instructions.txt with default instructions")
            return default_instructions
            
        except Exception as e:
            st.sidebar.error(f"File read error: {str(e)}")
            return self.get_fallback_instructions()
    
    def fetch_instructions(self):
        """Main method to fetch instructions with fallback."""
        if self.use_direct_api:
            return self.fetch_instructions_via_api()
        else:
            return self.fetch_instructions_from_file()
    
    def get_fallback_instructions(self):
        """Return comprehensive fallback instructions."""
        return """# 🤖 Savi AI Agent - Complete Instruction Set

## 🎯 CRITICAL WORKFLOW - FOLLOW EXACTLY

### STEP 1 - Initial Greeting (ONLY for first message):
- Say hello warmly: "Hello! 😊 I'm Savi, here to help. What's on your mind today?"
- DO NOT output JSON
- DO NOT ask for contact info
- DO NOT mention teams or routing

### STEP 2 - When User Describes a Problem:
1. FIRST output valid JSON on its own line
2. THEN write friendly message
3. Tell user which team was notified
4. Ask for appropriate contact info if needed

### STEP 3 - JSON Format:

**For EMAIL Platform:**
{"team_name": "EXACT_TEAM_NAME", "email": "team@example.com", "summary": "Brief summary"}

**For SLACK Platform:**
{"team_name": "EXACT_TEAM_NAME", "slack_channel": "#channel-name", "summary": "Brief summary"}

### STEP 4 - Strict Rules:
- NEVER output JSON in greeting
- ALWAYS use EXACT names from database
- NEVER ask for contact info in first message
- ALWAYS check for team responses after routing

### STEP 5 - Team Selection:
- Use keywords to find best match
- Never invent team names
- If no match: "General Support"

## 📧 EMAIL PLATFORM INSTRUCTIONS

After routing to team:
- "✅ I've forwarded this to the [Team Name] team (Issue: [ID]). They'll get back to you soon!"
- If no email: "📧 To keep you updated, could you please share your email address?"

Teams will respond via email. Check email replies for updates.

## 💬 SLACK PLATFORM INSTRUCTIONS

After routing to team:
- "✅ I've notified the [Team Name] team on Slack ([Channel]) - Issue: [ID]."
- "They'll reply in the thread, and you'll receive their response via direct message."
- If no Slack ID: "💬 Want real-time updates? Provide your Slack ID!"

## 🎭 EXAMPLE CONVERSATIONS

**Example 1 - Greeting:**
User: Hi
Agent: Hello! 😊 I'm Savi, here to help. What's on your mind today?

**Example 2 - Email Issue:**
User: Can't login to my account

{"team_name": "Technical Support", "email": "tech@company.com", "summary": "Login issues"}

I understand you're having login issues. Let me help! 😊

✅ I've forwarded this to Technical Support (Issue: I001). They'll investigate and get back to you!

📧 To keep you updated, could you please share your email address?

**Example 3 - Slack Issue:**
User: Dashboard shows wrong data

{"team_name": "Data Analytics", "slack_channel": "#data-team", "summary": "Dashboard data incorrect"}

I understand the dashboard data looks wrong. Let me get the right team! 😊

✅ I've notified Data Analytics on Slack (#data-team) - Issue: I002. They'll reply in the thread, and you'll receive their response via direct message.

💬 Want real-time updates? Provide your Slack ID!

## ⚠️ ERROR HANDLING

If errors occur:
- No team match → use "General Support"
- JSON fails → use first team from database
- Technical error → "Sorry, I'm having a hiccup 😅 Can you repeat that?"
"""
    
    def get_instructions_by_platform(self, platform='email'):
        """Get platform-specific instructions."""
        instructions = self.fetch_instructions()
        
        # Add platform-specific instructions
        if platform == 'email':
            email_specific = """

## 📧 EMAIL-SPECIFIC RULES

1. **Contact Info Collection:**
   - After first routing: Ask for email
   - Format: "📧 To keep you updated, could you please share your email address?"
   - Save email for all subsequent email issues

2. **Team Communication:**
   - Teams will reply to: savichatbot@gmail.com
   - System checks emails every 30 seconds
   - Forward team responses to user's email

3. **Email Format:**
   - Subject: "Update on your support request #[Session ID]"
   - Include: Issue ID, Team Name, Status, Team's Message

4. **Status Updates in Chat:**
   - When team responds: "📬 Team Update Received! Check your email for details."
   - Include status emoji: ✅ Solved, ⚠️ Not Solved, 🔄 Ongoing"""
            
            return instructions + email_specific
        
        else:  # slack
            slack_specific = """

## 💬 SLACK-SPECIFIC RULES

1. **Contact Info Collection:**
   - After first routing: Ask for Slack ID
   - Format: "💬 Want real-time updates? Provide your Slack ID!"
   - Accept: U1234567890 or @username

2. **Interactive Features:**
   - Buttons: ✅ Acknowledge, 📊 In Progress, ❌ Cannot Solve
   - Mention buttons in response
   - Teams can click buttons OR reply in thread

3. **Direct Messages:**
   - Send team responses via DM to user's Slack ID
   - Include: Status, Issue ID, Team Name, Full Response

4. **Status Updates in Chat:**
   - When team responds: "📬 Slack Update! Check your DMs for details."
   - Include which button was clicked if applicable"""
            
            return instructions + slack_specific
    
    def update_local_instructions(self, new_instructions):
        """Update the local instructions file."""
        try:
            with open("instructions.txt", "w", encoding="utf-8") as f:
                f.write(new_instructions)
            st.sidebar.success("✓ Local instructions updated!")
            return True
        except Exception as e:
            st.sidebar.error(f"Failed to update instructions: {str(e)}")
            return False
    
    def get_instruction_summary(self):
        """Get a summary of current instructions."""
        instructions = self.fetch_instructions()
        lines = instructions.split('\n')
        
        summary_lines = []
        section_count = 0
        
        for line in lines:
            line_stripped = line.strip()
            if line_stripped.startswith('# ') or line_stripped.startswith('## '):
                summary_lines.append(line_stripped)
                section_count += 1
                if section_count >= 10:  # Limit summary length
                    break
        
        return "\n".join(summary_lines[:10])

# Initialize Google Docs service
google_docs_service = GoogleDocsService()

# ────────────────────────────────────────────────
# Initialize Supabase Client
# ────────────────────────────────────────────────
supabase_client = None
if SUPABASE_AVAILABLE and SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
        st.sidebar.success("✓ Connected to Supabase")
    except Exception as e:
        st.sidebar.warning(f"Supabase connection failed: {str(e)}")
        supabase_client = None
else:
    st.sidebar.info("ℹ️ Supabase not configured. Using Google Sheets only.")

# ────────────────────────────────────────────────
# RAG System for Knowledge Base
# ────────────────────────────────────────────────
class RAGSystem:
    def __init__(self, google_docs_service):
        try:
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
            self.knowledge_base = []
            self.embeddings = []
            self.chunks = []
            self.google_docs_service = google_docs_service
        except Exception as e:
            st.sidebar.error(f"RAG initialization failed: {str(e)}")
            self.model = None
    
    def chunk_text(self, text: str, chunk_size: int = 300, overlap: int = 50) -> List[str]:
        """Split text into overlapping chunks."""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk = ' '.join(words[i:i + chunk_size])
            chunks.append(chunk)
            
        return chunks
    
    def build_knowledge_base(self, platform='email'):
        """Build knowledge base from instructions."""
        self.knowledge_base = []
        self.embeddings = []
        self.chunks = []
        
        # Get instructions from Google Docs service
        instruction_text = self.google_docs_service.get_instructions_by_platform(platform)
        
        if not self.model:
            st.sidebar.warning("RAG model not available - using basic chunking")
            self.chunks = self.chunk_text(instruction_text)
            self.knowledge_base = self.chunks
            return
        
        self.chunks = self.chunk_text(instruction_text)
        
        for chunk in self.chunks:
            try:
                embedding = self.model.encode(chunk)
                self.embeddings.append(embedding)
                self.knowledge_base.append(chunk)
            except Exception as e:
                st.sidebar.error(f"Error encoding chunk: {str(e)}")
                self.knowledge_base.append(chunk)
        
        st.sidebar.success(f"✓ RAG: Built knowledge base with {len(self.chunks)} chunks")
        
    def search_relevant_context(self, query: str, top_k: int = 3) -> List[str]:
        """Search for relevant context in knowledge base."""
        if not self.embeddings or not self.model:
            return self.knowledge_base[:top_k] if self.knowledge_base else []
        
        try:
            query_embedding = self.model.encode(query)
            
            similarities = []
            for emb in self.embeddings:
                similarity = np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb))
                similarities.append(similarity)
            
            indices = np.argsort(similarities)[-top_k:][::-1]
            relevant_chunks = [self.knowledge_base[idx] for idx in indices]
            
            return relevant_chunks
        except Exception as e:
            st.sidebar.error(f"RAG search error: {str(e)}")
            return self.knowledge_base[:top_k] if self.knowledge_base else []
    
    def refresh_knowledge_base(self, platform='email'):
        """Refresh knowledge base from Google Docs."""
        self.build_knowledge_base(platform)
        st.sidebar.success("✓ RAG knowledge base refreshed")

# ────────────────────────────────────────────────
# Supabase Database Service
# ────────────────────────────────────────────────
class SupabaseService:
    def __init__(self, client):
        self.client = client
        self.use_supabase = client is not None
    
    def ensure_session(self, session_id: str, platform: str = 'email', user_email: str = None, user_slack_id: str = None):
        """Ensure session exists in database before inserting related data"""
        if not self.use_supabase:
            return False
        
        try:
            # Check if session exists
            response = self.client.table('sessions') \
                .select('session_id') \
                .eq('session_id', session_id) \
                .limit(1) \
                .execute()
            
            if response.data:
                # Update last activity
                self.client.table('sessions') \
                    .update({
                        'last_activity': datetime.now().isoformat(),
                        'platform': platform,
                        'user_email': user_email,
                        'user_slack_id': user_slack_id
                    }) \
                    .eq('session_id', session_id) \
                    .execute()
                return True
            else:
                # Create new session
                self.client.table('sessions') \
                    .insert({
                        'session_id': session_id,
                        'platform': platform,
                        'user_email': user_email,
                        'user_slack_id': user_slack_id,
                        'status': 'ongoing',
                        'created_at': datetime.now().isoformat(),
                        'last_activity': datetime.now().isoformat()
                    }) \
                    .execute()
                return True
                
        except Exception as e:
            st.sidebar.error(f"Session ensure failed: {str(e)}")
            return False
    
    def get_teams_from_supabase(self, platform: str = 'both'):
        """Get teams from Supabase with platform filtering"""
        if not self.use_supabase:
            return []
        
        try:
            query = self.client.table('teams') \
                .select('*') \
                .eq('is_active', True)
            
            if platform != 'both':
                query = query.or_(f'platform.eq.{platform},platform.eq.both')
            
            response = query.execute()
            
            teams = []
            for team in response.data:
                teams.append({
                    'id': team['id'],
                    'team_name': team['team_name'],
                    'platform': team['platform'],
                    'email': team.get('email', ''),
                    'slack_channel': team.get('slack_channel', ''),
                    'webhook_url': team.get('webhook_url', ''),
                    'keywords': team.get('keywords', [])
                })
            
            return teams
                
        except Exception as e:
            st.sidebar.error(f"Failed to get teams from Supabase: {str(e)}")
            return []
    
    def save_user_info(self, email: str = None, slack_id: str = None):
        """Save user information to Supabase"""
        if not self.use_supabase or (not email and not slack_id):
            return None
        
        try:
            # Check if user already exists
            query = self.client.table('users').select('*')
            
            if email:
                query = query.eq('email', email)
            elif slack_id:
                query = query.eq('slack_id', slack_id)
            
            existing = query.execute()
            
            if existing.data:
                # User exists, update if needed
                user_id = existing.data[0]['id']
                update_data = {}
                
                if email and existing.data[0].get('email') != email:
                    update_data['email'] = email
                if slack_id and existing.data[0].get('slack_id') != slack_id:
                    update_data['slack_id'] = slack_id
                
                if update_data:
                    self.client.table('users').update(update_data).eq('id', user_id).execute()
                
                return user_id
            else:
                # User doesn't exist, create new
                user_data = {}
                if email:
                    user_data['email'] = email
                if slack_id:
                    user_data['slack_id'] = slack_id
                
                response = self.client.table('users').insert(user_data).execute()
                
                if response.data:
                    user_id = response.data[0]['id']
                    return user_id
                return None
            
        except Exception as e:
            st.sidebar.error(f"Failed to save user: {str(e)}")
            return None
    
    def save_chat_message(self, role: str, message: str, platform: str = 'email', 
                         team_name: str = None, routed_email: str = None, 
                         slack_channel: str = None, current_state: str = None):
        """Save chat message to Supabase"""
        if not self.use_supabase:
            return
        
        try:
            # Ensure session exists first
            self.ensure_session(
                st.session_state.session_id,
                platform,
                st.session_state.user_email,
                st.session_state.user_slack_id
            )
            
            # Get current issue ID
            issue_id = st.session_state.current_issue_id
            
            # Insert to Supabase
            data = {
                'session_id': st.session_state.session_id,
                'issue_id': issue_id,
                'role': role,
                'message': str(message)[:50000],
                'team_name': team_name,
                'routed_email': routed_email,
                'slack_channel': slack_channel,
                'current_state': current_state or st.session_state.current_state
            }
            
            self.client.table('chat_messages').insert(data).execute()
            
        except Exception as e:
            st.sidebar.error(f"Supabase chat save failed: {str(e)}")
    
    def create_issue(self, issue_id: str, description: str, team_id: str, 
                    platform: str = 'email', user_email: str = None, 
                    user_slack_id: str = None):
        """Create a new issue in Supabase"""
        if not self.use_supabase:
            return False
        
        try:
            # Ensure session exists first
            self.ensure_session(
                st.session_state.session_id,
                platform,
                user_email,
                user_slack_id
            )
            
            # Create issue
            data = {
                'issue_id': issue_id,
                'session_id': st.session_state.session_id,
                'team_id': team_id,
                'description': description[:200],
                'platform': platform,
                'user_email': user_email,
                'user_slack_id': user_slack_id,
                'status': 'ongoing'
            }
            
            self.client.table('issues').insert(data).execute()
            
            return True
            
        except Exception as e:
            st.sidebar.error(f"Supabase issue creation failed: {str(e)}")
            return False
    
    def update_issue_status(self, issue_id: str, status: str, message: str = "", platform: str = 'email'):
        """Update issue status in Supabase"""
        if not self.use_supabase:
            return False
        
        try:
            # Update issue
            self.client.table('issues') \
                .update({
                    'status': status,
                    'updated_at': datetime.now().isoformat()
                }) \
                .eq('issue_id', issue_id) \
                .execute()
            
            # Save team reply if message exists
            if message:
                self.client.table('team_replies').insert({
                    'issue_id': issue_id,
                    'platform': platform,
                    'team_message': message[:500],
                    'status': status
                }).execute()
            
            return True
            
        except Exception as e:
            st.sidebar.error(f"Supabase issue update failed: {str(e)}")
            return False
    
    def save_team_reply(self, issue_id: str, team_message: str, status: str, 
                       platform: str = 'email', email_id: str = None, 
                       slack_ts: str = None, full_text: str = None):
        """Save team reply to Supabase"""
        if not self.use_supabase:
            return False
        
        try:
            data = {
                'issue_id': issue_id,
                'platform': platform,
                'team_message': team_message[:1000],
                'status': status,
                'email_id': email_id,
                'slack_ts': slack_ts,
                'full_text': full_text[:500] if full_text else None
            }
            
            self.client.table('team_replies').insert(data).execute()
            
            # Update issue status
            self.update_issue_status(issue_id, status, team_message[:200], platform)
            
            return True
            
        except Exception as e:
            st.sidebar.error(f"Supabase team reply save failed: {str(e)}")
            return False
    
    def get_issue_status(self, issue_id: str):
        """Get issue status from Supabase"""
        if not self.use_supabase:
            return "ongoing", ""
        
        try:
            response = self.client.table('issues') \
                .select('status') \
                .eq('issue_id', issue_id) \
                .limit(1) \
                .execute()
            
            if response.data:
                return response.data[0]['status'], ""
            return "ongoing", ""
            
        except Exception as e:
            st.sidebar.error(f"Supabase status fetch failed: {str(e)}")
            return "ongoing", ""
    
    def get_active_issues_from_db(self, session_id: str = None, platform: str = None):
        """Get all active issues from Supabase"""
        if not self.use_supabase:
            return {}
        
        try:
            if not session_id:
                session_id = st.session_state.session_id
            
            query = self.client.table('issues') \
                .select('*, teams(*)') \
                .eq('session_id', session_id)
            
            if platform:
                query = query.eq('platform', platform)
            
            response = query.order('created_at', desc=True).execute()
            
            issues = {}
            for row in response.data:
                issue_id = row['issue_id']
                team_data = row.get('teams', {})
                
                issues[issue_id] = {
                    'id': issue_id,
                    'description': row['description'],
                    'team_name': team_data.get('team_name', ''),
                    'team_id': row['team_id'],
                    'platform': row['platform'],
                    'status': row['status'],
                    'created_at': row['created_at'],
                    'last_updated': row['updated_at'],
                    'user_email': row['user_email'],
                    'user_slack_id': row['user_slack_id'],
                    'emails_sent': row['emails_sent'] or 0,
                    'slack_messages_sent': row['slack_messages_sent'] or 0,
                    'email_subject': row['email_subject'],
                    'slack_message_ts': row['slack_message_ts'],
                    'slack_thread_ts': row['slack_thread_ts']
                }
            
            return issues
            
        except Exception as e:
            st.sidebar.error(f"Supabase issues fetch failed: {str(e)}")
            return {}
    
    def get_chat_history_from_db(self, session_id: str = None, limit: int = 50):
        """Get chat history from Supabase"""
        if not self.use_supabase:
            return []
        
        try:
            if not session_id:
                session_id = st.session_state.session_id
            
            response = self.client.table('chat_messages') \
                .select('*') \
                .eq('session_id', session_id) \
                .order('created_at', desc=True) \
                .limit(limit) \
                .execute()
            
            # Convert to chat history format
            chat_history = []
            for row in reversed(response.data):  # Reverse to get chronological order
                timestamp = row['created_at'][11:16] if row['created_at'] else "00:00"
                chat_history.append({
                    'role': row['role'],
                    'message': row['message'],
                    'timestamp': timestamp
                })
            
            return chat_history
            
        except Exception as e:
            st.sidebar.error(f"Supabase chat history fetch failed: {str(e)}")
            return []
    
    def get_analytics(self, platform: str = None):
        """Get analytics from Supabase"""
        if not self.use_supabase:
            return {}
        
        try:
            # Get today's date
            today = datetime.now().date().isoformat()
            
            # Build query for daily stats
            query = self.client.table('issues') \
                .select('platform, status, created_at, updated_at') \
                .gte('created_at', today) \
                .lte('created_at', today + 'T23:59:59.999999')
            
            if platform:
                query = query.eq('platform', platform)
            
            response = query.execute()
            
            if not response.data:
                return {
                    'total_issues': 0,
                    'solved_issues': 0,
                    'ongoing_issues': 0,
                    'avg_response_time': 0
                }
            
            total_issues = len(response.data)
            solved_issues = sum(1 for issue in response.data if issue['status'] == 'solved')
            ongoing_issues = sum(1 for issue in response.data if issue['status'] == 'ongoing')
            
            # Calculate average response time for solved issues
            response_times = []
            for issue in response.data:
                if issue['status'] == 'solved' and issue['updated_at']:
                    created = datetime.fromisoformat(issue['created_at'].replace('Z', '+00:00'))
                    updated = datetime.fromisoformat(issue['updated_at'].replace('Z', '+00:00'))
                    response_time = (updated - created).total_seconds()
                    response_times.append(response_time)
            
            avg_response_time = sum(response_times) / len(response_times) if response_times else 0
            
            return {
                'total_issues': total_issues,
                'solved_issues': solved_issues,
                'ongoing_issues': ongoing_issues,
                'avg_response_time': avg_response_time
            }
            
        except Exception as e:
            st.sidebar.error(f"Analytics fetch failed: {str(e)}")
            return {}
    
    def export_chat_history(self, session_id: str = None):
        """Export chat history as DataFrame"""
        if not self.use_supabase:
            return pd.DataFrame()
        
        try:
            if not session_id:
                session_id = st.session_state.session_id
            
            response = self.client.table('chat_messages') \
                .select('*') \
                .eq('session_id', session_id) \
                .order('created_at', asc=True) \
                .execute()
            
            # Convert to DataFrame
            df = pd.DataFrame(response.data)
            if not df.empty:
                df = df[['created_at', 'role', 'message', 'team_name', 'current_state']]
            
            return df
            
        except Exception as e:
            st.sidebar.error(f"Export failed: {str(e)}")
            return pd.DataFrame()
    
    def test_connection(self):
        """Test Supabase connection"""
        if not self.use_supabase:
            return False
        
        try:
            # Test by fetching a single team
            response = self.client.table('teams').select('count', count='exact').limit(1).execute()
            return True
        except Exception as e:
            st.sidebar.error(f"Supabase test failed: {str(e)}")
            return False
    
    def save_slack_interaction(self, issue_id: str, interaction_type: str, 
                              button_type: str = None, slack_user_id: str = None,
                              slack_message: str = None, slack_ts: str = None):
        """Save Slack interaction to Supabase"""
        if not self.use_supabase:
            return False
        
        try:
            data = {
                'issue_id': issue_id,
                'interaction_type': interaction_type,
                'button_type': button_type,
                'slack_user_id': slack_user_id,
                'slack_message': slack_message,
                'slack_ts': slack_ts
            }
            
            self.client.table('slack_interactions').insert(data).execute()
            return True
            
        except Exception as e:
            st.sidebar.error(f"Supabase Slack interaction save failed: {str(e)}")
            return False

# Initialize Supabase service
supabase_service = SupabaseService(supabase_client)

# ────────────────────────────────────────────────
# Email Manager Class
# ────────────────────────────────────────────────
class EmailManager:
    def __init__(self):
        self.system_email = SYSTEM_EMAIL
        self.system_password = SYSTEM_PASSWORD
    
    def send_email(self, to_email, subject, body):
        """Send email using SMTP."""
        if not self.system_password:
            st.error("SYSTEM_PASSWORD not configured for emails")
            return False
        
        msg = MIMEMultipart()
        msg['From'] = self.system_email
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        try:
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(self.system_email, self.system_password)
            server.sendmail(self.system_email, to_email, msg.as_string())
            server.quit()
            st.sidebar.success(f"✓ Email sent to {to_email}")
            return True
        except Exception as e:
            st.error(f"Email failed: {str(e)}")
            return False
    
    def check_email_replies(self, issue_id, team_email, lookback_days=7):
        """Check for email replies for a specific issue."""
        if not self.system_password:
            return []
        
        try:
            # Connect to Gmail
            mail = imaplib.IMAP4_SSL("imap.gmail.com")
            mail.login(self.system_email, self.system_password)
            mail.select("inbox")
            
            # Search for emails in last N days
            since_date = (datetime.now() - timedelta(days=lookback_days)).strftime("%d-%b-%Y")
            search_criteria = f'SINCE "{since_date}"'
            
            status, messages = mail.search(None, search_criteria)
            
            if status != 'OK' or not messages[0]:
                mail.logout()
                return []
            
            found_replies = []
            
            # Check emails
            for num in messages[0].split():
                _, msg_data = mail.fetch(num, "(RFC822)")
                email_body = msg_data[0][1]
                email_msg = email.message_from_bytes(email_body)
                
                # Get email content
                subject = str(email_msg.get('Subject', ''))
                from_email = str(email_msg.get('From', ''))
                body_text = ""
                
                if email_msg.is_multipart():
                    for part in email_msg.walk():
                        if part.get_content_type() == "text/plain":
                            try:
                                body_text = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                            except:
                                body_text = str(part.get_payload(decode=True))
                            break
                else:
                    try:
                        body_text = email_msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                    except:
                        body_text = str(email_msg.get_payload(decode=True))
                
                full_text = f"{subject} {body_text}"
                
                # Check if email is from the team handling this issue
                if team_email.lower() in from_email.lower():
                    # Check if email mentions this session or issue
                    if st.session_state.session_id in full_text or f"Issue {issue_id}" in full_text:
                        email_id = str(num)
                        team_message = body_text.strip()
                        
                        # Detect status from email content
                        new_status = self._detect_status_from_email(full_text)
                        
                        found_replies.append({
                            "issue_id": issue_id,
                            "team_email": team_email,
                            "team_message": team_message,
                            "status": new_status,
                            "email_id": email_id,
                            "full_text": full_text[:500]
                        })
            
            mail.logout()
            return found_replies
            
        except Exception as e:
            st.sidebar.error(f"IMAP error: {str(e)}")
            return []
    
    def _detect_status_from_email(self, text):
        """Detect status from email text."""
        text_lower = text.lower()
        
        if any(keyword in text_lower for keyword in ["solved", "resolved", "fixed", "completed", "done", "closed"]):
            return "solved"
        elif any(keyword in text_lower for keyword in ["not solved", "cannot fix", "unable", "failed", "cannot help", "wont fix"]):
            return "not_solved"
        elif any(keyword in text_lower for keyword in ["working on", "in progress", "investigating", "looking into", "will update"]):
            return "ongoing"
        else:
            return "ongoing"

# ────────────────────────────────────────────────
# Voice Handler Class
# ────────────────────────────────────────────────
class VoiceHandler:
    """Handle speech-to-text and text-to-speech functionality."""
    
    def __init__(self):
        self.recognizer = None
        self.mic_available = False
        self.tts_engine = None
        
        if SPEECH_RECOGNITION_AVAILABLE:
            try:
                self.recognizer = sr.Recognizer()
                # Test microphone availability
                try:
                    sr.Microphone.list_microphone_names()
                    self.mic_available = True
                except:
                    self.mic_available = False
                    st.warning("⚠️ No microphone detected. Voice input disabled.")
            except Exception as e:
                st.error(f"Speech recognition initialization error: {str(e)}")
        
        # Initialize TTS if available
        if TTS_ENGINE == "pyttsx3":
            try:
                self.tts_engine = pyttsx3.init()
                self.tts_engine.setProperty('rate', 150)
                self.tts_engine.setProperty('volume', 0.9)
            except:
                self.tts_engine = None
    
    def clean_text_for_display(self, text):
        """Clean text for display by removing corrupted emoji characters."""
        if not text:
            return ""
        
        import re
        # Remove corrupted emoji characters - these are typically non-ASCII characters
        # that appear when UTF-8 emojis are incorrectly decoded as Latin-1
        # Keep only ASCII printable characters and common punctuation/emojis that render correctly
        
        # First, remove specific corrupted patterns
        corrupted_patterns = [
            r'[ðŸ]+',  # Common corrupted emoji prefix
            r'[âœ]+',  # Corrupted checkmark patterns
            r'[˜""''‚„]+',  # Smart quotes and similar
            r'[†‡ˆ‰]+',  # Daggers and other symbols
            r'[…]+',  # Ellipsis corruption
            r'[ŠŒŽ]+',  # Corrupted capital letters
            r'[š›œžŸ]+',  # Corrupted lowercase letters
            r'[¡¢£¤¥¦§¨©ª«¬­®¯°±²³´µ¶·¸¹º»¼½¾¿]+',  # Latin-1 symbols
            r'[ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖ×ØÙÚÛÜÝÞß]+',  # Accented capitals
            r'[àáâãäåæçèéêëìíîïðñòóôõö÷øùúûüýþÿ]+',  # Accented lowercase
            r'[\x80-\x9f]+',  # Control characters range
            r'[€‚ƒ„…†‡ˆ‰Š‹ŒŽ''""•–—˜™š›œžŸ]+',  # Extended Latin corruption
        ]
        
        for pattern in corrupted_patterns:
            text = re.sub(pattern, '', text)

        # Remove markdown artifacts with duplicate phrases (e.g., "** They'll get back to you soon!")
        text = re.sub(r'\*+\s*They\'ll get back to you soon!', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\*+\s*They\'ll get back to you', '', text, flags=re.IGNORECASE)
        
        # Clean up multiple spaces
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # Remove duplicate consecutive sentences (e.g., "They'll get back to you soon! ** They'll get back to you soon!")
        # First, split by sentence endings
        sentences = re.split(r'([.!?]+\s*)', text)
        cleaned_sentences = []
        prev_sentence = None
        
        for i in range(0, len(sentences), 2):
            if i < len(sentences):
                sentence = sentences[i].strip()
                punctuation = sentences[i + 1] if i + 1 < len(sentences) else ''
                
                # Clean the sentence for comparison (remove markdown and special chars)
                sentence_clean = re.sub(r'\*+', '', sentence).strip()
                
                # Only add if it's not a duplicate of the previous sentence
                if sentence_clean and sentence_clean != prev_sentence:
                    cleaned_sentences.append(sentence + punctuation)
                    prev_sentence = sentence_clean
        
        text = ''.join(cleaned_sentences).strip()
        
        # Remove markdown formatting that might interfere with duplicate detection
        text_for_detection = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
        text_for_detection = re.sub(r'\*([^*]+)\*', r'\1', text_for_detection)
        
        # Find all issue IDs mentioned in the text
        issue_ids = re.findall(r'Issue: (I\d{3})', text_for_detection)
        
        if len(issue_ids) > 1:
            # Multiple issue IDs found - this is a duplicate issue
            # Keep only the LAST mention of any issue notification
            # Find the last issue ID
            last_issue_id = issue_ids[-1]
            
            # Split text by issue mentions and keep only content related to the last issue
            # Remove all issue notification sentences except the last one
            parts = re.split(r'(I\'ve (?:notified|forwarded).*?Issue: I\d{3}[^.]*\.)', text)
            
            # Find the last notification sentence
            last_notification = None
            for part in reversed(parts):
                if 'Issue:' in part and last_issue_id in part:
                    last_notification = part
                    break
            
            if last_notification:
                # Remove all notification sentences
                for part in parts:
                    if 'Issue:' in part and part != last_notification:
                        text = text.replace(part, '')
                
                # Clean up extra spaces
                text = re.sub(r'\s+', ' ', text).strip()
        
        # Format the message with proper line breaks and bold for better readability
        # Look for notification patterns and format them
        if "I've notified" in text or "I've forwarded" in text:
            # Split into sections for better formatting
            lines = []
            
            # Find ALL notification sentences (both complete and incomplete)
            # This includes patterns like:
            # - "✅ I've notified ... Issue: I003."
            # - "✅ **I've notified ... - **" (incomplete)
            # - "I've notified ... (#channel)"
            notification_patterns = [
                r"✅\s*\*{0,2}\s*I've (?:notified|forwarded).*?(?:Issue: I\d{3}[^.]*\.|[\-\*]{1,2}\s*(?:\n|$))",
                r"I've (?:notified|forwarded).*?Issue: I\d{3}[^.]*\."
            ]
            
            all_notifications = []
            for pattern in notification_patterns:
                matches = list(re.finditer(pattern, text, re.DOTALL | re.MULTILINE))
                all_notifications.extend(matches)
            
            if all_notifications:
                # Sort by position to get the last one
                all_notifications.sort(key=lambda m: m.start())
                last_notification = all_notifications[-1]
                
                # Use the last (most complete) notification
                notification = last_notification.group(0).strip()
                # Remove any existing markdown/bold
                notification = re.sub(r'\*\*([^*]+)\*\*', r'\1', notification)
                notification = re.sub(r'\*([^*]+)\*', r'\1', notification)
                # Remove trailing dashes or asterisks
                notification = re.sub(r'[\-\*]+\s*$', '', notification).strip()
                lines.append(f"<br><strong>{notification}</strong><br>")
                
                # Remove ALL notification occurrences from text
                for match in all_notifications:
                    text = text.replace(match.group(0), '', 1)
                text = text.strip()
            
            # Find ALL instances of the interactive buttons sentence and keep only one
            buttons_matches = list(re.finditer(r"(They'll respond using.*?Cannot Solve\.)", text))
            if buttons_matches:
                # Use the last match (usually the cleanest one)
                buttons_text = buttons_matches[-1].group(1)
                lines.append(f"<br>{buttons_text}<br>")
                # Remove ALL instances of this sentence
                for match in buttons_matches:
                    text = text.replace(match.group(1), '', 1)
                text = text.strip()
            
            # Find ALL instances of "Want real-time updates" sentence and keep only one
            updates_matches = list(re.finditer(r"(💬.*?responds!)", text))
            if not updates_matches:
                updates_matches = list(re.finditer(r"(📧.*?address\?)", text))
            if updates_matches:
                # Use the last match
                updates_text = updates_matches[-1].group(1)
                # Remove any markdown formatting
                updates_text = re.sub(r'\*([^*]+)\*', r'\1', updates_text)
                lines.append(f"<br>{updates_text}")
                # Remove ALL instances
                for match in updates_matches:
                    text = text.replace(match.group(1), '', 1)
                text = text.strip()
            
            # Add any remaining text at the beginning
            remaining = text.strip()
            if remaining:
                # Remove any leftover issue mentions that aren't part of the main notification
                remaining = re.sub(r'Issue: I\d{3}[^.]*\.?\s*', '', remaining)
                # Remove any stray emojis without context
                remaining = re.sub(r'^\s*[✅📊❌💬📧]+\s*\*\*?\s*', '', remaining)
                remaining = remaining.strip()
                if remaining:
                    lines.insert(0, remaining)
            
            # Join and clean up
            if lines:
                result = "".join(lines)
                # Clean up multiple line breaks
                result = re.sub(r'<br>(\s*<br>)+', '<br><br>', result)
                return result.strip()
        
        return text
    
    def clean_text_for_speech(self, text):
        """Clean text for natural-sounding speech output."""
        import re
        
        if not text:
            return ""
        
        # First, remove HTML tags (like <br>, <strong>)
        text = re.sub(r'<[^>]+>', '', text)
        
        # Remove issue notification sentences (both complete and incomplete)
        text = re.sub(r'✅\s*\*{0,2}\s*I\'ve (?:notified|forwarded).*?(?:Issue: I\d{3}[^.]*\.|[\-\*]{1,2}\s*(?:\n|$))', '', text, flags=re.DOTALL | re.MULTILINE)
        text = re.sub(r'I\'ve (?:notified|forwarded).*?Issue: I\d{3}[^.]*\.', '', text)
        text = re.sub(r'I\'ve (?:notified|forwarded).*?(?:team|support).*?(?:Slack|email).*?[\-\.]', '', text, flags=re.IGNORECASE)
        
        # Remove interactive buttons sentences
        text = re.sub(r'They\'ll respond using interactive buttons:.*?(?:Cannot Solve|solve)\.', '', text, flags=re.IGNORECASE)
        text = re.sub(r'They\'ll respond.*?(?:buttons|button).*?\.', '', text, flags=re.IGNORECASE)
        
        # Remove "Want real-time updates" sentences
        text = re.sub(r'💬\s*Want real-time updates\?.*?(?:responds!|responds\.)', '', text, flags=re.IGNORECASE)
        text = re.sub(r'📧\s*To keep you updated.*?(?:address\?|email\.)', '', text, flags=re.IGNORECASE)
        text = re.sub(r'Want real-time updates\?.*?(?:responds!|responds\.)', '', text, flags=re.IGNORECASE)
        text = re.sub(r'Provide your (?:Slack ID|email).*?(?:responds!|updated!|team responds!)', '', text, flags=re.IGNORECASE)
        
        # Remove ALL standalone asterisks and markdown symbols
        text = re.sub(r'\*+', '', text)
        text = re.sub(r'_+', '', text)
        text = re.sub(r'`+', '', text)
        
        # Remove emojis and special unicode characters
        emoji_pattern = re.compile("["
            u"\U0001F600-\U0001F64F"  # emoticons
            u"\U0001F300-\U0001F5FF"  # symbols & pictographs
            u"\U0001F680-\U0001F6FF"  # transport & map symbols
            u"\U0001F1E0-\U0001F1FF"  # flags (iOS)
            u"\U00002702-\U000027B0"
            u"\U000024C2-\U0001F251"
            u"\U0001F900-\U0001F9FF"  # Supplemental Symbols and Pictographs
            u"\U0001FA70-\U0001FAFF"  # Symbols and Pictographs Extended-A
            "]+", flags=re.UNICODE)
        text = emoji_pattern.sub('', text)
        
        # Remove corrupted emoji characters (like ðŸš€, âœ…, etc.)
        # Match common corrupted UTF-8 sequences that appear when emojis are misencoded
        text = re.sub(r'[ðŸâœ\x80-\xff]+', '', text)
        
        # Remove common visual symbols that shouldn't be spoken
        text = re.sub(r'[✅❌📊💬📧🔄⚠️📋🚨]+', '', text)
        
        # Remove content in parentheses (like "(Issue: I001)", "(#tech-support)")
        text = re.sub(r'\([^)]*\)', '', text)
        
        # Remove hashtags and channel references
        text = re.sub(r'#[\w-]+', '', text)
        text = re.sub(r'@[\w-]+', '', text)
        
        # Remove URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # Replace common abbreviations with full words for better pronunciation
        replacements = {
            'e.g.': 'for example',
            'i.e.': 'that is',
            'etc.': 'et cetera',
            'vs.': 'versus',
            'U.S.': 'United States',
            'ID': 'I D',
        }
        for abbr, full in replacements.items():
            text = text.replace(abbr, full)
        
        # Clean up multiple spaces and newlines
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # Remove leading/trailing punctuation clusters
        text = re.sub(r'^[^\w\s]+|[^\w\s]+$', '', text)
        
        return text
    
    def listen(self, timeout=30, phrase_time_limit=20):
        """Listen for speech and convert to text."""
        if not self.recognizer or not self.mic_available:
            st.warning("🎤 Microphone not available")
            return None
        
        try:
            with sr.Microphone() as source:
                st.info("🎤 Listening... Speak now!")
                
                # Adjust for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                # Increase pause threshold to allow longer pauses (default is 0.8)
                self.recognizer.pause_threshold = 1.5
                
                # Listen for audio
                audio = self.recognizer.listen(
                    source, 
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )
                
                st.success("🎤 Processing speech...")
                
                # Convert speech to text using Google Speech Recognition
                text = self.recognizer.recognize_google(audio)
                
                return text.strip()
                
        except sr.WaitTimeoutError:
            st.info("⏱️ No speech detected (timeout)")
            return None
        except sr.UnknownValueError:
            st.warning("❌ Could not understand audio. Please try again.")
            return None
        except sr.RequestError as e:
            st.error(f"❌ Speech recognition service error: {str(e)}")
            return None
        except Exception as e:
            st.error(f"❌ Listening error: {str(e)}")
            return None
    
    def speak(self, text):
        """Convert text to speech (optional feature)."""
        if not text:
            return None
        
        try:
            # Clean text for natural speech (remove emojis, special chars, etc.)
            clean_text = self.clean_text_for_speech(text)
            
            if not clean_text:
                return None
            
            if TTS_ENGINE == "pyttsx3" and self.tts_engine:
                # Use pyttsx3 for offline TTS
                self.tts_engine.say(clean_text)
                self.tts_engine.runAndWait()
                return True
            elif TTS_ENGINE == "gtts":
                # Use Google TTS (requires internet) - return file path for st.audio()
                from gtts import gTTS
                import tempfile
                
                tts = gTTS(text=clean_text, lang='en', slow=False)
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                tts.save(temp_file.name)
                return temp_file.name  # Return file path for playback
            else:
                return None
        except Exception as e:
            st.warning(f"⚠️ Text-to-speech failed: {str(e)}")
            return None
    
    def transcribe_audio_file(self, audio_file):
        """Transcribe an uploaded audio file to text."""
        if not self.recognizer:
            st.error("Speech recognition not available")
            return None
        
        try:
            # Save uploaded file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
                tmp_file.write(audio_file.read())
                tmp_path = tmp_file.name
            
            # Transcribe
            with sr.AudioFile(tmp_path) as source:
                audio = self.recognizer.record(source)
                text = self.recognizer.recognize_google(audio)
            
            # Clean up
            import os
            os.unlink(tmp_path)
            
            return text.strip()
            
        except Exception as e:
            st.error(f"Audio file transcription error: {str(e)}")
            return None

# ────────────────────────────────────────────────
# Slack Manager Class
# ────────────────────────────────────────────────
class SlackManager:
    def __init__(self, supabase_service):
        self.supabase_service = supabase_service
        if SLACK_BOT_TOKEN:
            try:
                self.client = WebClient(token=SLACK_BOT_TOKEN)
                self.client.auth_test()
                st.sidebar.success("✅ Slack bot token loaded for interactive buttons")
            except Exception as e:
                st.sidebar.warning(f"⚠️ Slack bot token invalid: {str(e)}")
                self.client = None
        else:
            self.client = None
            st.sidebar.info("ℹ️ SLACK_BOT_TOKEN not set - using webhook-only mode")
    
    def send_to_slack(self, team_config, message, issue_id=None, session_id=None):
        """Send message to Slack using webhook or SDK with interactive buttons."""
        webhook_url = team_config.get('webhook_url', '')
        
        # If we have bot token, use Slack SDK for interactive messages
        if self.client and team_config.get('slack_channel'):
            try:
                channel = team_config['slack_channel']
                if not channel.startswith('#'):
                    channel = '#' + channel
                
                # Create blocks with interactive buttons
                blocks = self._create_interactive_blocks(issue_id, session_id, message)
                
                response = self.client.chat_postMessage(
                    channel=channel,
                    text=f"🚨 New Support Request: Issue {issue_id}",
                    blocks=blocks
                )
                
                if response.get('ok'):
                    # Store message timestamp for updates
                    message_ts = response['ts']
                    
                    # Save to Supabase if issue exists
                    if issue_id and issue_id in st.session_state.active_issues:
                        # Update issue in Supabase
                        self.supabase_service.client.table('issues') \
                            .update({
                                'slack_message_ts': message_ts,
                                'slack_thread_ts': message_ts,
                                'slack_messages_sent': st.session_state.active_issues[issue_id].get('slack_messages_sent', 0) + 1
                            }) \
                            .eq('issue_id', issue_id) \
                            .execute()
                        
                        # Update local state
                        st.session_state.active_issues[issue_id]['slack_message_ts'] = message_ts
                        st.session_state.active_issues[issue_id]['slack_thread_ts'] = message_ts
                        st.session_state.active_issues[issue_id]['slack_messages_sent'] += 1
                    
                    st.sidebar.success(f"✓ Sent to Slack: {team_config['team_name']} with interactive buttons")
                    return True
                else:
                    st.error(f"Slack API error: {response.get('error', 'Unknown error')}")
                    return False
                    
            except SlackApiError as e:
                st.error(f"Slack API error: {str(e)}")
                # Fall back to webhook if available
                if webhook_url:
                    st.info("Falling back to webhook method...")
                    return self._send_webhook(webhook_url, message, team_config['team_name'])
                return False
            except Exception as e:
                st.error(f"Error sending to Slack: {str(e)}")
                return False
        
        # Fallback to webhook without interactive buttons
        if not webhook_url:
            st.warning(f"⚠️ No webhook URL configured for {team_config['team_name']}")
            st.sidebar.info(f"📤 [DEMO] Sent to {team_config['team_name']} ({team_config['slack_channel']}) - Issue: {issue_id}")
            return True
        
        # Use webhook with formatted message
        formatted_message = self._format_message(message, issue_id, session_id)
        return self._send_webhook(webhook_url, formatted_message, team_config['team_name'])
    
    def check_for_replies(self, issue_id):
        """Check for new replies via Slack thread - team members should reply in thread."""
        if not self.client or issue_id not in st.session_state.active_issues:
            return []
        
        issue = st.session_state.active_issues[issue_id]
        user_slack_id = issue.get('user_slack_id')
        
        # Must have user's Slack ID to send them updates
        if not user_slack_id:
            st.sidebar.warning(f"⚠️ Issue {issue_id}: No user Slack ID - cannot check replies")
            return []
        
        # Check if we have the thread timestamp
        if 'slack_thread_ts' not in issue:
            st.sidebar.warning(f"⚠️ Issue {issue_id}: No Slack thread found")
            return []
        
        try:
            # Get the team's Slack channel from the issue
            team_name = issue.get('team_name')
            if not team_name:
                return []
            
            # Find team config using the existing function
            team_config = None
            teams = self.supabase_service.get_teams_from_supabase('slack')
            
            for team in teams:
                if team['team_name'].lower() == team_name.lower() and team.get('slack_channel'):
                    team_config = team
                    break
            
            if not team_config:
                st.sidebar.warning(f"⚠️ Team '{team_name}' Slack channel not configured")
                return []
            
            channel_name = team_config['slack_channel'].strip()  # Remove whitespace
            # Remove # if present for channel name lookup
            if channel_name.startswith('#'):
                channel_name = channel_name[1:].strip()  # Strip again after removing #
            
            # Resolve channel name to channel ID
            try:
                # Get list of channels and find the matching one
                channels_response = self.client.conversations_list(
                    types="public_channel,private_channel"
                )
                
                channel_id = None
                for channel in channels_response.get('channels', []):
                    if channel['name'].lower() == channel_name.lower():
                        channel_id = channel['id']
                        break
                
                if not channel_id:
                    st.sidebar.error(f"❌ Channel '{channel_name}' not found. Make sure bot is invited to the channel.")
                    return []
                    
            except SlackApiError as e:
                st.sidebar.error(f"❌ Error finding channel: {e.response.get('error', 'Unknown error')}")
                return []
            
            # Get replies in the thread using channel ID
            st.sidebar.info(f"🔍 Checking thread: channel={channel_name}, ts={issue['slack_thread_ts']}")
            
            response = self.client.conversations_replies(
                channel=channel_id,
                ts=issue['slack_thread_ts']
            )
            
            if response.get('ok') and 'messages' in response:
                messages = response['messages']
                new_replies = []
                
                st.sidebar.info(f"📊 Found {len(messages)} total messages in thread (including original)")
                
                # Get the user who created the issue (to skip their messages)
                issue_creator_slack_id = issue.get('user_slack_id')
                
                # Skip the first message (original post)
                for msg in messages[1:]:
                    # Check if this is a new reply (not already recorded)
                    msg_ts = msg.get('ts')
                    msg_text = msg.get('text', '')
                    msg_user = msg.get('user', '')
                    
                    st.sidebar.info(f"🔍 Checking message: user={msg_user}, text='{msg_text[:50]}...'")
                    
                    # Skip if from bot or empty
                    if not msg_text:
                        st.sidebar.warning(f"⏭️ Skipped: Empty message")
                        continue
                    
                    if msg_user == 'USLACKBOT':
                        st.sidebar.warning(f"⏭️ Skipped: USLACKBOT message")
                        continue
                    
                    if 'bot' in msg_user.lower():
                        st.sidebar.warning(f"⏭️ Skipped: Bot user ({msg_user})")
                        continue
                    
                    # Skip if message is from the user who created the issue
                    if issue_creator_slack_id and msg_user == issue_creator_slack_id:
                        st.sidebar.warning(f"⏭️ Skipped: Message from issue creator (not team reply)")
                        continue
                    
                    # Check if already recorded in Supabase
                    if self.supabase_service and self.supabase_service.use_supabase:
                        reply_check = self.supabase_service.client.table('team_replies') \
                            .select('id') \
                            .eq('issue_id', issue_id) \
                            .eq('slack_ts', msg_ts) \
                            .limit(1) \
                            .execute()
                        
                        if reply_check.data:  # Already recorded
                            st.sidebar.warning(f"⏭️ Skipped: Already in database")
                            continue
                    
                    # Detect status from message
                    status = self._detect_status_from_reply(msg_text)
                    
                    st.sidebar.success(f"✅ New reply found! Status: {status}")
                    
                    new_reply = {
                        "timestamp": datetime.fromtimestamp(float(msg_ts)).isoformat(),
                        "slack_ts": msg_ts,
                        "message": msg_text,
                        "user": msg_user,
                        "status": status
                    }
                    new_replies.append(new_reply)
                
                if new_replies:
                    st.sidebar.success(f"✅ Found {len(new_replies)} new reply/replies")
                else:
                    st.sidebar.info("ℹ️ No new replies (all filtered or already processed)")
                
                return new_replies
            
        except SlackApiError as e:
            error_msg = e.response.get('error', 'Unknown error')
            
            if error_msg == 'channel_not_found':
                st.sidebar.error(f"❌ Channel not found. Verify bot has access to the channel.")
            elif error_msg == 'thread_not_found':
                st.sidebar.warning(f"⚠️ Thread not found (may have been deleted)")
            elif error_msg == 'not_in_channel':
                st.sidebar.error(f"❌ Bot not in channel. Invite the bot to the channel first.")
            elif error_msg == 'missing_scope':
                st.sidebar.error(f"❌ Missing permission. Required scopes: channels:history, groups:history")
            else:
                st.sidebar.error(f"❌ Slack API error: {error_msg}")
                
        except Exception as e:
            st.sidebar.error(f"❌ Error checking replies: {str(e)}")
        
        return []
    
    def _detect_status_from_reply(self, message_text):
        """Detect status from team's reply message."""
        text_lower = message_text.lower()
        
        if any(word in text_lower for word in ['solved', 'resolved', 'fixed', 'completed', 'done']):
            return "solved"
        elif any(word in text_lower for word in ['cannot', 'unable', 'failed', 'not solved', "can't", 'wontfix']):
            return "not_solved"
        elif any(word in text_lower for word in ['working on', 'in progress', 'looking into', 'investigating']):
            return "ongoing"
        elif any(word in text_lower for word in ['acknowledge', 'received', 'noted']):
            return "acknowledged"
        else:
            return "ongoing"
    
    def get_team_member_name(self, user_id):
        """Get team member's real name from Slack user ID."""
        if not self.client:
            return f"Team Member ({user_id[:8]})"
        
        try:
            response = self.client.users_info(user=user_id)
            if response.get('ok'):
                user = response['user']
                return user.get('real_name', user.get('name', f"Team Member"))
        except:
            pass
        
        return f"Team Member"
    
    def _create_interactive_blocks(self, issue_id, session_id, message):
        """Create Slack blocks with instructions for thread replies."""
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🚨 New Support Request: Issue {issue_id}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Issue ID:*\n`{issue_id}`"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Session ID:*\n`{session_id}`"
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
                    "text": f"*Issue Description:*\n{message[:500]}"
                }
            },
            {
                "type": "divider"
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "📝 *How to respond:*\n• Click *Reply in thread* below\n• Type your response:\n  ▸ \"Acknowledged\" - to confirm receipt\n  ▸ \"Working on it\" - when you start\n  ▸ \"Fixed\" or \"Solved\" - when resolved\n  ▸ \"Cannot solve\" - if unable to help\n\n✅ The user will automatically receive your reply via DM!"
                }
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"🔔 Reply in thread to notify the user automatically"
                    }
                ]
            }
        ]
        
        return blocks
    
    def _format_message(self, message, issue_id=None, session_id=None):
        """Format message with proper Slack formatting."""
        formatted = ""
        
        if issue_id:
            formatted += f"*🆔 Issue:* `{issue_id}`\n"
        if session_id:
            formatted += f"*🎫 Session:* `{session_id}`\n"
        
        formatted += f"\n{message}"
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        formatted += f"\n\n_Reported: {timestamp}_"
        
        return formatted
    
    def _send_webhook(self, webhook_url, message, team_name=""):
        """Send message using Slack webhook."""
        try:
            webhook = WebhookClient(webhook_url)
            
            # Build blocks for rich formatting
            blocks = [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": message
                    }
                }
            ]
            
            # Send the message
            response = webhook.send(
                text="New support request",
                blocks=blocks
            )
            
            if response.status_code == 200:
                st.sidebar.success(f"✓ Sent to Slack: {team_name}")
                return True
            else:
                st.error(f"Slack webhook error: {response.body}")
                return False
                
        except Exception as e:
            st.error(f"Webhook error: {str(e)}")
            return False
    
    def send_direct_message(self, user_slack_id, message):
        """Send direct message to a user via bot token."""
        if not self.client:
            st.sidebar.error("❌ Slack client not initialized (no SLACK_BOT_TOKEN)")
            return False
            
        if not user_slack_id:
            st.sidebar.error("❌ No user Slack ID provided")
            return False
        
        # Validate Slack ID format (should start with U)
        if not user_slack_id.startswith('U'):
            st.sidebar.error(f"❌ Invalid Slack ID format: {user_slack_id} (should start with 'U')")
            st.sidebar.info("💡 Example valid Slack ID: U0ADCS72E82")
            return False
        
        try:
            st.sidebar.info(f"📤 Sending DM to Slack user {user_slack_id}...")
            
            # Open a conversation with the user
            conversation = self.client.conversations_open(users=[user_slack_id])
            
            if not conversation.get('ok'):
                st.sidebar.error(f"❌ Failed to open DM: {conversation.get('error', 'Unknown')}")
                return False
            
            channel_id = conversation['channel']['id']
            st.sidebar.success(f"✓ DM channel opened: {channel_id}")
            
            # Send the message
            response = self.client.chat_postMessage(
                channel=channel_id,
                text=message,
                username="Savi Support Bot",
                icon_emoji=":robot_face:"
            )
            
            if response.get('ok'):
                st.sidebar.success(f"✅ Message sent to {user_slack_id}")
                return True
            else:
                st.sidebar.error(f"❌ Message failed: {response.get('error', 'Unknown')}")
                return False
            
        except SlackApiError as e:
            error_msg = str(e.response.get('error', 'Unknown error'))
            st.sidebar.error(f"❌ Slack API error: {error_msg}")
            
            # Provide specific help for common errors
            if 'user_not_found' in error_msg:
                st.sidebar.warning("💡 User not found. Make sure the Slack ID is correct.")
                st.sidebar.code(f"Current ID: {user_slack_id}")
            elif 'not_authed' in error_msg or 'invalid_auth' in error_msg:
                st.sidebar.warning("💡 Bot token invalid or missing. Check SLACK_BOT_TOKEN in .env")
            elif 'missing_scope' in error_msg:
                st.sidebar.warning("💡 Bot missing scopes. Required: chat:write, im:write, users:read")
                st.sidebar.info("Add scopes at: https://api.slack.com/apps → Your App → OAuth & Permissions")
            elif 'account_inactive' in error_msg:
                st.sidebar.warning("💡 User account is inactive or deactivated")
            
            return False
            
        except Exception as e:
            st.sidebar.error(f"❌ Unexpected error: {str(e)}")
            return False

# Initialize managers
email_manager = EmailManager()
slack_manager = SlackManager(supabase_service)
voice_handler = VoiceHandler() if SPEECH_RECOGNITION_AVAILABLE else None

# ────────────────────────────────────────────────
# Helper Functions
# ────────────────────────────────────────────────
def is_problem_description(text):
    """Check if user input actually describes a problem vs simple greeting."""
    text_lower = text.lower().strip()
    
    simple_phrases = [
        'hi', 'hello', 'hey', 'good morning', 'good afternoon',
        'good evening', 'how are you', "what's up", 'sup',
        'thanks', 'thank you', 'ok', 'okay', 'yes', 'no',
        'cool', 'great', 'awesome', 'nice', 'good', 'fine',
        'alright', 'hi there', 'hello there'
    ]
    
    problem_keywords = [
        'problem', 'issue', 'error', 'bug', 'not working',
        'broken', 'help with', 'need help', 'support',
        'trouble', 'difficulty', 'can\'t', 'cannot',
        'won\'t', 'doesn\'t work', 'failed', 'crash',
        'question about', 'how do i', 'how to',
        'complaint', 'concern', 'ticket', 'request',
        'assistance', 'help me', 'having trouble',
        'facing issue', 'not able to', 'unable to',
        'something wrong', 'something is wrong'
    ]
    
    if text_lower in simple_phrases:
        return False
    
    # Check for problem keywords first (before length check)
    for keyword in problem_keywords:
        if keyword in text_lower:
            return True
    
    # If no problem keywords and message is too short, likely not a problem
    if len(text_lower.split()) <= 2:
        return False
    
    question_words = ['how', 'what', 'why', 'when', 'where', 'who', 'can', 'could', 'would', 'should']
    if any(text_lower.startswith(q) for q in question_words) and '?' in text_lower:
        return True
    
    return len(text_lower.split()) > 3

def find_team_by_keywords(user_message, platform='both'):
    """Find the most relevant team based on keywords in user message."""
    user_lower = user_message.lower()
    teams = supabase_service.get_teams_from_supabase(platform)
    
    best_match = None
    best_score = 0
    
    for team in teams:
        score = 0
        keywords = team.get('keywords', [])
        
        # Check each keyword
        for keyword in keywords:
            if keyword and keyword.lower() in user_lower:
                score += 1
        
        # Check team name in message
        team_name_lower = team['team_name'].lower()
        if team_name_lower in user_lower:
            score += 2
        
        # Check slack channel in message (if slack platform)
        if platform in ['slack', 'both'] and team.get('slack_channel'):
            channel_lower = team['slack_channel'].lower().replace('#', '')
            if channel_lower in user_lower:
                score += 1
        
        # Update best match if this team has higher score
        if score > best_score:
            best_score = score
            best_match = team
    
    return best_match, best_score

def find_matching_team(team_name_input="", slack_channel_input="", email_input="", user_message="", platform='both'):
    """Enhanced team finding using multiple strategies."""
    teams = supabase_service.get_teams_from_supabase(platform)
    
    if not teams:
        # Default fallback teams
        if platform == 'email':
            return {"team_name": "General Support", "email": "support@example.com", "platform": "email"}
        else:
            return {"team_name": "General Support", "slack_channel": "#general-support", "platform": "slack"}
    
    # Strategy 1: Exact match by team name or channel/email
    for team in teams:
        if team_name_input and team['team_name'].lower() == team_name_input.lower():
            return team
        
        if slack_channel_input and team.get('slack_channel', '').lower() == slack_channel_input.lower():
            return team
        
        if email_input and team.get('email', '').lower() == email_input.lower():
            return team
    
    # Strategy 2: Keyword matching from user message
    if user_message:
        best_match, score = find_team_by_keywords(user_message, platform)
        if best_match and score > 0:
            return best_match
    
    # Strategy 3: Partial name match
    if team_name_input:
        for team in teams:
            team_name_lower = team['team_name'].lower()
            if (team_name_input.lower() in team_name_lower or 
                team_name_lower in team_name_input.lower()):
                return team
    
    # Strategy 4: Return first team as fallback
    return teams[0]

# ────────────────────────────────────────────────
# AI Response Functions (Google Docs Integrated)
# ────────────────────────────────────────────────
def get_gemini_response(user_message=None, is_start=False, history="", is_greeting=False):
    """Get response from Gemini using instructions from Google Docs."""
    
    # Get instructions from Google Docs for current platform
    instructions = google_docs_service.get_instructions_by_platform(st.session_state.current_platform)
    
    # Get relevant RAG context if available
    rag_context = ""
    if not is_start and st.session_state.rag_initialized:
        if is_greeting:
            rag_context = ""
        else:
            relevant_chunks = st.session_state.rag_system.search_relevant_context(user_message)
            if relevant_chunks:
                rag_context = "\n\nRELEVANT INSTRUCTIONS:\n" + "\n".join([f"📌 {chunk}" for chunk in relevant_chunks[:2]])
    
    # Build the system prompt
    session_info = f"""
CURRENT SESSION INFO:
- Platform: {st.session_state.current_platform}
- Session ID: {st.session_state.session_id}
- Status: {st.session_state.current_state}
- User Email: {st.session_state.user_email or 'Not provided yet'}
- User Slack ID: {st.session_state.user_slack_id or 'Not provided yet'}
- Active Issues: {len(st.session_state.active_issues)}
"""
    
    # Get teams for current platform
    teams = supabase_service.get_teams_from_supabase(st.session_state.current_platform)
    teams_formatted = ""
    if teams:
        for team in teams:
            if st.session_state.current_platform == 'email':
                teams_formatted += f"• **{team['team_name']}** (Email: {team.get('email', 'Not configured')})"
            else:
                teams_formatted += f"• **{team['team_name']}** (Slack: {team.get('slack_channel', 'Not configured')})"
            
            if team.get('keywords'):
                teams_formatted += f" | Keywords: {', '.join(team['keywords'][:3])}"
            teams_formatted += "\n"
    else:
        teams_formatted = "No teams configured for this platform yet."
    
    if is_start:
        # First message - minimal instructions
        prompt = f"""User just started the chat. Follow the greeting instructions exactly.

Respond with ONLY a warm greeting. DO NOT output JSON. DO NOT route to any team. DO NOT ask for contact info.

Current platform: {st.session_state.current_platform}"""
    elif is_greeting:
        # Simple greeting
        prompt = f"""User: {user_message}

This appears to be a simple greeting. Respond as per the greeting instructions.

DO NOT output JSON. DO NOT route to any team. DO NOT ask for contact info.

Current platform: {st.session_state.current_platform}"""
    else:
        # Regular conversation
        prompt = f"""User: {user_message}

{session_info}

AVAILABLE TEAMS FOR {st.session_state.current_platform.upper()}:
{teams_formatted}

Chat History (last 3 messages):
{history[-500:]}

{rag_context}

Current platform: {st.session_state.current_platform}

Respond according to the instructions. If this is a new problem, output JSON first then message."""
    
    try:
        response = MODEL.generate_content([instructions + "\n\n" + prompt])
        return response.text.strip()
    except Exception as e:
        st.error(f"Gemini error: {str(e)}")
        return get_fallback_response(user_message, is_start)

def get_fallback_response(user_message, is_start=False):
    """Get fallback response when AI misbehaves."""
    
    if is_start:
        return "Hello! 😊 I'm Savi, here to help. What's on your mind today?"
    
    # Find appropriate team based on keywords
    teams = supabase_service.get_teams_from_supabase(st.session_state.current_platform)
    
    if not teams:
        # Default fallback
        if st.session_state.current_platform == 'email':
            team_name = "General Support"
            team_email = "support@example.com"
            json_part = f'{{"team_name": "{team_name}", "email": "{team_email}", "summary": "Customer issue: {user_message[:100]}..."}}'
            message = f"I understand. I'll help you with that! 😊\n\n✅ **I've forwarded this to the {team_name} team.** They'll get back to you soon!"
            
            if not st.session_state.user_email:
                message += "\n\n📧 To keep you updated, could you please share your email address?"
        else:
            team_name = "General Support"
            slack_channel = "#general-support"
            json_part = f'{{"team_name": "{team_name}", "slack_channel": "{slack_channel}", "summary": "Customer issue: {user_message[:100]}..."}}'
            message = f"I understand. I'll help you with that! 😊\n\n✅ **I've notified the {team_name} team on Slack ({slack_channel}) with interactive buttons.** They'll get back to you soon!"
            
            if not st.session_state.user_slack_id:
                message += "\n\n💬 *Want real-time updates?* Provide your Slack ID to get direct messages from the team!"
    else:
        # Use first team from database
        team = teams[0]
        if st.session_state.current_platform == 'email':
            json_part = f'{{"team_name": "{team["team_name"]}", "email": "{team.get("email", "support@example.com")}", "summary": "Customer issue: {user_message[:100]}..."}}'
            message = f"I understand. I'll help you with that! 😊\n\n✅ **I've forwarded this to the {team['team_name']} team.** They'll get back to you soon!"
            
            if not st.session_state.user_email:
                message += "\n\n📧 To keep you updated, could you please share your email address?"
        else:
            json_part = f'{{"team_name": "{team["team_name"]}", "slack_channel": "{team.get("slack_channel", "#general-support")}", "summary": "Customer issue: {user_message[:100]}..."}}'
            message = f"I understand. I'll help you with that! 😊\n\n✅ **I've notified the {team['team_name']} team on Slack ({team.get('slack_channel', '#general-support')}) with interactive buttons.** They'll get back to you soon!"
            
            if not st.session_state.user_slack_id:
                message += "\n\n💬 *Want real-time updates?* Provide your Slack ID to get direct messages from the team!"
    
    return json_part + "\n" + message

def validate_ai_response(response_text, is_start=False, is_greeting=False, user_message=""):
    """Validate AI response follows rules."""
    
    # Remove JSON from response text (it should not be shown to user)
    if '{' in response_text and '}' in response_text:
        # For greetings, remove JSON completely
        if is_start or is_greeting:
            st.sidebar.warning("⚠️ AI violated: JSON in greeting response")
            lines = response_text.split('\n')
            clean_lines = []
            for line in lines:
                if '{' in line and '}' in line:
                    continue
                clean_lines.append(line)
            
            if clean_lines:
                clean_response = '\n'.join(clean_lines).strip()
                if not any(greeting in clean_response.lower() for greeting in ['hello', 'hi', 'hey', 'greeting', 'how can i help']):
                    clean_response = "Hello! 😊 I'm Savi, here to help. What's on your mind today?"
                return clean_response
            else:
                return "Hello! 😊 I'm Savi, here to help. What's on your mind today?"
        
        # For problem descriptions, keep JSON for parsing but don't show raw response
        # The parse_gemini_output function will extract and separate them
    
    return response_text

def parse_gemini_output(text, platform='email'):
    """Parse Gemini JSON output with validation."""
    try:
        text = text.strip()
        start_idx = text.find('{')
        end_idx = text.rfind('}') + 1
        
        if start_idx == -1 or end_idx == 0:
            return None, None, text
        
        json_str = text[start_idx:end_idx]
        
        # Get message part AFTER JSON (this is what should be shown to user)
        message_after = text[end_idx:].strip()
        
        # Get message part BEFORE JSON (if any)
        message_before = text[:start_idx].strip()
        
        # Combine messages, prioritizing the one after JSON
        if message_after:
            message = message_after
        elif message_before:
            message = message_before
        else:
            message = "I'll help you with that! 😊"
        
        data = json.loads(json_str)
        
        if platform == 'email':
            team_name_input = data.get("team_name", "").strip()
            email_input = data.get("email", "").strip()
            summary = data.get("summary", "").strip()
            
            # Find matching team
            team_config = find_matching_team(
                team_name_input=team_name_input,
                email_input=email_input,
                platform='email'
            )
            
            return team_config, summary, message
            
        else:  # slack
            team_name_input = data.get("team_name", "").strip()
            slack_channel_input = data.get("slack_channel", "").strip()
            summary = data.get("summary", "").strip()
            
            # Find matching team
            team_config = find_matching_team(
                team_name_input=team_name_input,
                slack_channel_input=slack_channel_input,
                platform='slack'
            )
            
            return team_config, summary, message
        
    except json.JSONDecodeError:
        st.sidebar.warning("⚠️ JSON parsing failed in AI response")
        return None, None, text
    except Exception:
        return None, None, text

def process_agent_response(agent_output: str, user_message: str, is_greeting: bool):
    """Process agent response for current platform."""
    
    validated_response = validate_ai_response(
        agent_output, 
        is_start=False, 
        is_greeting=is_greeting,
        user_message=user_message
    )
    
    team_config, summary, a_msg = parse_gemini_output(
        validated_response, 
        st.session_state.current_platform
    )
    
    if team_config and not is_greeting and is_problem_description(user_message):
        # Create a new issue
        issue_id = create_new_issue(
            description=user_message[:200],
            team_config=team_config,
            platform=st.session_state.current_platform
        )
        
        # Send to team
        if send_issue_to_team(issue_id, user_message):
            if st.session_state.current_platform == 'email':
                a_msg += f"\n\n✅ **I've forwarded this to the {team_config['team_name']} team (Issue: {issue_id}).** They'll get back to you soon!"
                
                if not st.session_state.user_email:
                    a_msg += "\n\n📧 To keep you updated, could you please share your email address?"
            else:
                a_msg += f"\n\n✅ **I've notified the {team_config['team_name']} team on Slack ({team_config.get('slack_channel', '#general-support')}) - Issue: {issue_id}.**\n\nThey'll reply in the thread, and you'll receive their response via direct message."
                
                if not st.session_state.user_slack_id:
                    a_msg += "\n\n💬 *Want real-time updates?* Provide your Slack ID to get direct messages when the team responds!"
            
            # Update issue status
            update_issue_status(issue_id, "ongoing", "Issue sent to team")
        else:
            a_msg += "\n\n⚠️ Sorry, there was an issue contacting the team. Please try again in a moment."
    
    elif is_greeting:
        if "team" in a_msg.lower() and ("forward" in a_msg.lower() or "notify" in a_msg.lower()):
            a_msg = "Hello! 😊 I'm Savi, here to help. What's on your mind today?"
    
    return a_msg, team_config

# ────────────────────────────────────────────────
# Issue Management Functions
# ────────────────────────────────────────────────
def create_new_issue(description: str, team_config: dict, platform: str = 'email'):
    """Create a new issue and return its ID."""
    issue_id = f"I{st.session_state.issue_counter:03d}"
    
    # Create in Supabase
    if supabase_service.use_supabase:
        supabase_service.create_issue(
            issue_id=issue_id,
            description=description,
            team_id=team_config['id'],
            platform=platform,
            user_email=st.session_state.user_email if platform == 'email' else None,
            user_slack_id=st.session_state.user_slack_id if platform == 'slack' else None
        )
    
    # Store in session state
    st.session_state.active_issues[issue_id] = {
        "id": issue_id,
        "description": description[:200],
        "team_name": team_config['team_name'],
        "team_id": team_config['id'],
        "platform": platform,
        "status": "ongoing",
        "created_at": datetime.now().isoformat(),
        "last_updated": datetime.now().isoformat(),
        "user_email": st.session_state.user_email if platform == 'email' else None,
        "user_slack_id": st.session_state.user_slack_id if platform == 'slack' else None,
        "emails_sent": 0,
        "slack_messages_sent": 0,
        "email_subject": f"Issue #{issue_id} - {description[:50]}...",
        "slack_message_ts": None,
        "slack_thread_ts": None,
        "team_replies": [],
        "email_checked_ids": [],
        "slack_replies_checked": []
    }
    
    st.session_state.issue_counter += 1
    st.session_state.current_issue_id = issue_id
    
    return issue_id

def send_issue_to_team(issue_id: str, user_message: str):
    """Send issue to appropriate team based on platform."""
    if issue_id not in st.session_state.active_issues:
        return False
    
    issue = st.session_state.active_issues[issue_id]
    
    if issue['platform'] == 'email':
        # Email platform
        team_config = find_matching_team(
            team_name_input=issue['team_name'],
            platform='email'
        )
        
        if not team_config or not team_config.get('email'):
            st.error(f"No email configured for team {issue['team_name']}")
            return False
        
        subject = f"Customer Support Request - Session {st.session_state.session_id} - Issue {issue_id}"
        chat_summary = f"User reported: {user_message[:200]}..."
        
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
                    Please address this issue and reply to {SYSTEM_EMAIL} with:
                    - Status update (solved/not_solved/ongoing)
                    - Any resolution details
                    - Reference: Issue {issue_id} | Session {st.session_state.session_id}
                    """
        
        success = email_manager.send_email(team_config['email'], subject, email_body)
        
        if success:
            st.session_state.active_issues[issue_id]["emails_sent"] += 1
            st.session_state.active_issues[issue_id]["email_subject"] = subject
            
            # Update Supabase
            if supabase_service.use_supabase:
                supabase_service.client.table('issues') \
                    .update({'emails_sent': issue['emails_sent'] + 1}) \
                    .eq('issue_id', issue_id) \
                    .execute()
            
            return True
        
    else:
        # Slack platform
        team_config = find_matching_team(
            team_name_input=issue['team_name'],
            platform='slack'
        )
        
        if not team_config:
            st.error(f"No Slack configuration for team {issue['team_name']}")
            return False
        
        success = slack_manager.send_to_slack(
            team_config,
            issue['description'],
            issue_id,
            st.session_state.session_id
        )
        
        if success:
            return True
    
    return False

def update_issue_status(issue_id: str, status: str, message: str = ""):
    """Update status of a specific issue."""
    if issue_id in st.session_state.active_issues:
        issue = st.session_state.active_issues[issue_id]
        
        issue["status"] = status
        issue["last_updated"] = datetime.now().isoformat()
        
        if message:
            issue["team_replies"].append({
                "timestamp": datetime.now().isoformat(),
                "message": message[:500],
                "status": status
            })
        
        # Update current state based on latest issue
        if issue_id == st.session_state.current_issue_id:
            st.session_state.current_state = status
        
        # Update Supabase
        if supabase_service.use_supabase:
            supabase_service.update_issue_status(
                issue_id, 
                status, 
                message,
                issue['platform']
            )
        
        return True
    
    return False

# ────────────────────────────────────────────────
# Check for Team Replies
# ────────────────────────────────────────────────
def check_team_replies_all_issues():
    """Check for team replies for ALL active issues."""
    found_replies = []
    
    for issue_id, issue in st.session_state.active_issues.items():
        if issue['platform'] == 'email' and issue.get('team_name'):
            # Check email replies
            team_config = find_matching_team(
                team_name_input=issue['team_name'],
                platform='email'
            )
            
            if team_config and team_config.get('email'):
                email_replies = email_manager.check_email_replies(
                    issue_id, 
                    team_config['email']
                )
                
                for reply in email_replies:
                    # Check if already processed (both locally and globally)
                    reply_id = f"email_{reply['email_id']}"
                    
                    # Double-check: local issue tracking AND global session tracking
                    if (reply_id not in issue.get('email_checked_ids', []) and 
                        reply_id not in st.session_state.processed_reply_ids):
                        
                        found_replies.append({
                            "issue_id": issue_id,
                            "platform": "email",
                            "team_name": issue['team_name'],
                            "team_message": reply["team_message"],
                            "status": reply["status"],
                            "reply_id": reply_id
                        })
                        
                        # Save to Supabase
                        if supabase_service.use_supabase:
                            supabase_service.save_team_reply(
                                issue_id=issue_id,
                                team_message=reply["team_message"],
                                status=reply["status"],
                                platform="email",
                                email_id=reply["email_id"],
                                full_text=reply["full_text"]
                            )
                        
                        # Mark as checked in issue
                        if 'email_checked_ids' not in issue:
                            issue['email_checked_ids'] = []
                        issue['email_checked_ids'].append(reply_id)
                        
                        # Mark as checked globally (prevents duplicate processing during reruns)
                        st.session_state.processed_reply_ids.add(reply_id)
        
        elif issue['platform'] == 'slack':
            # Check Slack replies
            slack_replies = slack_manager.check_for_replies(issue_id)
            
            for reply in slack_replies:
                reply_id = f"slack_{reply['slack_ts']}"
                
                # Double-check: local issue tracking AND global session tracking
                if (reply_id not in issue.get('slack_replies_checked', []) and
                    reply_id not in st.session_state.processed_reply_ids):
                    
                    found_replies.append({
                        "issue_id": issue_id,
                        "platform": "slack",
                        "team_name": issue['team_name'],
                        "team_message": reply["message"],
                        "status": reply["status"],
                        "reply_id": reply_id,
                        "slack_user": reply.get('user')
                    })
                    
                    # Save to Supabase
                    if supabase_service.use_supabase:
                        supabase_service.save_team_reply(
                            issue_id=issue_id,
                            team_message=reply["message"],
                            status=reply["status"],
                            platform="slack",
                            slack_ts=reply["slack_ts"]
                        )
                    
                    # Mark as checked in issue
                    if 'slack_replies_checked' not in issue:
                        issue['slack_replies_checked'] = []
                    issue['slack_replies_checked'].append(reply_id)
                    
                    # Mark as checked globally
                    st.session_state.processed_reply_ids.add(reply_id)
    
    return found_replies

def send_team_reply_to_user(reply_info):
    """Forward team's reply to the user with proper formatting."""
    issue_id = reply_info["issue_id"]
    issue = st.session_state.active_issues.get(issue_id)
    
    if not issue:
        return False
    
    platform = reply_info["platform"]
    team_message = reply_info["team_message"]
    status = reply_info["status"]
    
    # Status emojis
    status_emoji = {
        "solved": "✅",
        "not_solved": "⚠️",
        "ongoing": "🔄",
        "acknowledged": "📋"
    }.get(status, "📋")
    
    if platform == 'email':
        # Send email to user
        if not st.session_state.user_email:
            st.sidebar.warning("Cannot send email update: User email not provided")
            return False
        
        subject = f"Update on your support request #{st.session_state.session_id}"
        body = f"""
                Dear User,

                {status_emoji} **Status Update: {status.upper()}**

                The {issue['team_name']} team has responded to your request:

                ──────────────────────────────
                {team_message[:1000]}
                ──────────────────────────────

                **Session ID:** {st.session_state.session_id}
                **Issue ID:** {issue_id}
                **Team Contacted:** {issue['team_name']}
                **Status:** {status}

                You can continue chatting with Savi for further assistance or reply to this email.

                Best regards,  
                Savi - Your Customer Service Assistant
                """
        
        success = email_manager.send_email(st.session_state.user_email, subject, body)
        
        if success:
            # Create notification message
            notification_messages = {
                "solved": f"🎉 **Great News!** The {issue['team_name']} team has solved Issue {issue_id}! I've sent their response to your email.",
                "not_solved": f"⚠️ **Update:** The {issue['team_name']} team was unable to solve Issue {issue_id} yet. I've sent their response to your email.",
                "ongoing": f"🔄 **Update:** The {issue['team_name']} team is still working on Issue {issue_id}. I've sent their latest update to your email.",
                "acknowledged": f"📋 **Update Received:** The {issue['team_name']} team has acknowledged Issue {issue_id}. I've sent their response to your email."
            }
            
            notification = notification_messages.get(status, 
                f"📬 **Team Update Received!** The {issue['team_name']} team has responded to Issue {issue_id}. Check your email for details.")
            
            # Add to chat history
            now_str = datetime.now().strftime("%I:%M %p")
            st.session_state.chat_history.append({
                "role": "system",
                "message": notification,
                "timestamp": now_str
            })
            
            # Save to Supabase
            if supabase_service.use_supabase:
                supabase_service.save_chat_message(
                    role="system",
                    message=notification,
                    platform="email"
                )
            
            return True
    
    else:  # slack
        # Send Slack DM to user
        if not st.session_state.user_slack_id:
            st.sidebar.warning("Cannot send Slack DM: User Slack ID not provided")
            return False
        
        user_message = f"""
                        {status_emoji} *Update on Your Support Request*

                        *Status:* {status.upper()}
                        *Issue ID:* {issue_id}
                        *Team:* {issue['team_name']}

                        *Team's Response:*
                        ──────────────────────────────
                        {team_message[:1000]}
                        ──────────────────────────────

                        Reply here if you have questions, or continue chatting in the web portal.
                        """
        
        success = slack_manager.send_direct_message(
            st.session_state.user_slack_id,
            user_message
        )
        
        if success:
            # Create notification message
            notification = f"📬 **Slack Update!** The {issue['team_name']} team responded to Issue {issue_id}. Check your Slack DMs for details."
            
            # Add to chat history
            now_str = datetime.now().strftime("%I:%M %p")
            st.session_state.chat_history.append({
                "role": "system",
                "message": notification,
                "timestamp": now_str
            })
            
            # Save to Supabase
            if supabase_service.use_supabase:
                supabase_service.save_chat_message(
                    role="system",
                    message=notification,
                    platform="slack"
                )
            
            return True
    
    return False

# ────────────────────────────────────────────────
# Session Management
# ────────────────────────────────────────────────
def reset_session():
    """Reset the session while keeping the main session ID."""
    st.session_state.chat_history = []
    st.session_state.active_issues = {}
    st.session_state.issue_counter = 0
    st.session_state.current_issue_id = None
    st.session_state.current_state = "ongoing"
    st.session_state.last_status = "ongoing"
    st.session_state.last_check_time = 0
    st.session_state.main_session_refreshed = True
    
    # Keep user info if already provided
    user_email = st.session_state.get('user_email', None)
    user_slack_id = st.session_state.get('user_slack_id', None)
    
    st.session_state.user_email = user_email
    st.session_state.user_slack_id = user_slack_id
    
    st.success("✅ New session started! Previous issues cleared.")

def switch_platform(platform):
    """Switch between email and slack platforms."""
    st.session_state.current_platform = platform
    st.session_state.chat_history = []
    st.session_state.active_issues = {}
    st.session_state.issue_counter = 0
    st.session_state.current_issue_id = None
    st.session_state.current_state = "ongoing"
    
    # Reset RAG for new platform instructions
    st.session_state.rag_initialized = False
    
    st.rerun()

# ────────────────────────────────────────────────
# Initialize RAG System (Google Docs)
# ────────────────────────────────────────────────
def initialize_rag_system():
    """Initialize RAG system with instructions from Google Docs."""
    if not st.session_state.rag_initialized:
        try:
            st.session_state.rag_system.build_knowledge_base(st.session_state.current_platform)
            st.session_state.rag_initialized = True
            st.sidebar.success(f"✓ RAG system initialized for {st.session_state.current_platform}")
        except Exception as e:
            st.sidebar.error(f"RAG initialization failed: {str(e)}")
            st.session_state.rag_initialized = False

# ────────────────────────────────────────────────
# Custom CSS
# ────────────────────────────────────────────────
def load_custom_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* Reset and layout */
    html, body, [data-testid="stAppViewContainer"],
    .stApp, .main, .block-container {
        margin: 0 !important;
        padding: 0 !important;
        height: 100% !important;
        font-family: 'Inter', sans-serif !important;
    }

    .stApp {
        background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%) !important;
    }

    /* Agent status text */
    .agent-info h3 {
        color: #000000 !important;
    }

    .agent-status {
        color: #1e293b !important;
    }

    /* Sidebar platform tabs */
    .sidebar-tabs {
        display: flex;
        background: white;
        border-radius: 10px;
        padding: 4px;
        margin: 0 0 1rem 0;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
    }

    .sidebar-tab {
        flex: 1;
        text-align: center;
        padding: 0.8rem;
        cursor: pointer;
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.3s ease;
        color: #64748b;
        border: none;
        background: transparent;
    }

    .sidebar-tab.active {
        background: linear-gradient(135deg, #4a154b 0%, #611f69 100%);
        color: white;
        box-shadow: 0 2px 6px rgba(74, 21, 75, 0.3);
    }

    .sidebar-tab:hover:not(.active) {
        background: #f1f5f9;
    }

    .email-sidebar-tab.active {
        background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%) !important;
    }

    /* Header */
    .header-container {
        background: linear-gradient(135deg, #4a154b 0%, #611f69 100%);
        padding: 1.2rem 1.5rem;
        color: white;
        box-shadow: 0 4px 20px rgba(74, 21, 75, 0.3);
        margin: 0 !important;
        border-bottom: 3px solid rgba(255, 255, 255, 0.1);
    }

    .email-header {
        background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%) !important;
        box-shadow: 0 4px 20px rgba(30, 58, 138, 0.3) !important;
    }

    .header-title { 
        margin: 0; 
        font-size: 1.8rem; 
        font-weight: 700; 
        letter-spacing: -0.5px;
    }
    
    .header-subtitle { 
        margin: 0.35rem 0 0; 
        font-size: 0.85rem; 
        opacity: 0.95; 
        font-weight: 400;
    }

    .status-badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-left: 0.8rem;
        background: rgba(255, 255, 255, 0.2);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.3);
    }

    /* Agent status */
    .agent-status-container {
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(12px);
        margin: 0 1.2rem 0.4rem 1.2rem !important;
        padding: 0.9rem 1.2rem;
        display: flex;
        align-items: center;
        gap: 0.9rem;
        border-radius: 16px;
        box-shadow: 0 8px 32px rgba(74, 21, 75, 0.12),
                    0 2px 4px rgba(0, 0, 0, 0.08);
        border: 1px solid rgba(226, 232, 240, 0.8);
        transition: all 0.3s ease;
    }

    .email-agent-status {
        box-shadow: 0 8px 32px rgba(30, 58, 138, 0.12),
                    0 2px 4px rgba(0, 0, 0, 0.08) !important;
    }

    .agent-avatar {
        width: 42px;
        height: 42px;
        border-radius: 50%;
        background: linear-gradient(135deg, #4a154b 0%, #611f69 100%);
        font-size: 1.2rem;
        font-weight: 700;
        color: white;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 4px 12px rgba(74, 21, 75, 0.4);
    }

    .email-avatar {
        background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%) !important;
        box-shadow: 0 4px 12px rgba(30, 58, 138, 0.4) !important;
    }

    /* Chat area */
    .chat-container {
        flex: 1;
        overflow-y: auto;
        padding: 0.8rem 1.2rem 6rem 1.2rem;
        background: transparent;
        scroll-behavior: smooth;
    }

    /* Message bubbles */
    .message-bubble {
        margin: 0.9rem 0;
        display: flex;
        flex-direction: column;
        animation: fadeIn 0.3s ease-out;
    }

    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .message-content {
        padding: 1rem 1.3rem;
        border-radius: 20px;
        font-size: 0.95rem;
        line-height: 1.5;
        max-width: 75%;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        word-wrap: break-word;
    }

    .agent-bubble {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        color: #334155;
        border-bottom-left-radius: 6px;
        align-self: flex-start;
        border: 1px solid #e2e8f0;
    }

    .user-bubble {
        background: linear-gradient(135deg, #4a154b 0%, #611f69 100%);
        color: white;
        border-bottom-right-radius: 6px;
        align-self: flex-end;
        box-shadow: 0 4px 15px rgba(74, 21, 75, 0.3);
    }

    .email-user-bubble {
        background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%) !important;
        box-shadow: 0 4px 15px rgba(30, 58, 138, 0.3) !important;
    }

    /* Platform badges */
    .platform-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 500;
        margin-left: 0.5rem;
    }

    .slack-badge {
        background: rgba(74, 21, 75, 0.1);
        color: #4a154b;
        border: 1px solid rgba(74, 21, 75, 0.2);
    }

    .email-badge {
        background: rgba(30, 58, 138, 0.1);
        color: #1e3a8a;
        border: 1px solid rgba(30, 58, 138, 0.2);
    }

    /* Sidebar content spacing */
    .sidebar-content {
        margin-top: 1rem;
    }

    /* Hide unwanted elements */
    footer, #MainMenu, .stDeployButton, 
    .reportview-container .main footer, 
    [data-testid="stToolbar"], [data-testid="stDecoration"] {
        display: none !important;
    }
    </style>
    """, unsafe_allow_html=True)

def render_header():
    platform = st.session_state.current_platform
    platform_name = "Slack" if platform == "slack" else "Email"
    platform_badge = "slack-badge" if platform == "slack" else "email-badge"
    header_class = "header-container" if platform == "slack" else "header-container email-header"
    
    st.markdown(f"""
    <div class="{header_class}">
        <h1 class="header-title">🤖 Savi - {platform_name} Support Portal</h1>
        <p class="header-subtitle">
            Platform: <span class="platform-badge {platform_badge}">{platform_name}</span> | 
            Session: {st.session_state.session_id} | 
            Active Issues: {len(st.session_state.active_issues)} | 
            Status: <span class="status-badge">{st.session_state.current_state.title()}</span>
        </p>
    </div>
    """, unsafe_allow_html=True)

def render_agent_status():
    platform = st.session_state.current_platform
    agent_class = "agent-status-container" if platform == "slack" else "agent-status-container email-agent-status"
    avatar_class = "agent-avatar" if platform == "slack" else "agent-avatar email-avatar"
    
    if platform == 'email':
        contact_status = "✅ Email provided" if st.session_state.user_email else "📧 Email needed"
    else:
        contact_status = "✅ Slack ID provided" if st.session_state.user_slack_id else "💬 Slack ID needed"
    
    # Google Docs status
    docs_status = "✅ Local" if os.path.exists("instructions.txt") else "📄 Default"
    
    st.markdown(f"""
    <div class="{agent_class}">
        <div class="{avatar_class}">S</div>
        <div class="agent-info">
            <h3>Savi - {platform.title()} Support Agent</h3>
            <p class="agent-status">🟢 Live Support | {contact_status} | Instructions: {docs_status} | Active Issues: {len(st.session_state.active_issues)}</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_message(role, message, timestamp):
    if role == "system":
        st.markdown(f"""
        <div class="message-bubble system-message">
            <div class="message-content system-bubble">
                📢 {message}
            </div>
            <div class="message-time">{timestamp}</div>
        </div>
        """, unsafe_allow_html=True)
    elif role == "agent":
        st.markdown(f"""
        <div class="message-bubble agent-message">
            <div class="message-content agent-bubble">
                {message}
            </div>
            <div class="message-time">{timestamp}</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        bubble_class = "user-bubble" if st.session_state.current_platform == "slack" else "user-bubble email-user-bubble"
        st.markdown(f"""
        <div class="message-bubble user-message">
            <div class="message-content {bubble_class}">
                {message}
            </div>
            <div class="message-time">{timestamp}</div>
        </div>
        """, unsafe_allow_html=True)

# ────────────────────────────────────────────────
# Session State Initialization
# ────────────────────────────────────────────────
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]
if "current_platform" not in st.session_state:
    st.session_state.current_platform = "email"  # Default to email
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "user_email" not in st.session_state:
    st.session_state.user_email = None
if "user_slack_id" not in st.session_state:
    st.session_state.user_slack_id = None
if "current_state" not in st.session_state:
    st.session_state.current_state = "ongoing"
if "last_status" not in st.session_state:
    st.session_state.last_status = "ongoing"
if "last_check_time" not in st.session_state:
    st.session_state.last_check_time = 0

# Multi-issue support
if "active_issues" not in st.session_state:
    st.session_state.active_issues = {}
if "issue_counter" not in st.session_state:
    st.session_state.issue_counter = 0
if "current_issue_id" not in st.session_state:
    st.session_state.current_issue_id = None

# RAG System
if "rag_system" not in st.session_state:
    st.session_state.rag_system = RAGSystem(google_docs_service)
if "rag_initialized" not in st.session_state:
    st.session_state.rag_initialized = False

# Voice Input
if "voice_input_active" not in st.session_state:
    st.session_state.voice_input_active = False
if "last_voice_text" not in st.session_state:
    st.session_state.last_voice_text = None
if "voice_responses_enabled" not in st.session_state:
    st.session_state.voice_responses_enabled = False
if "last_audio_file" not in st.session_state:
    st.session_state.last_audio_file = None
if "processed_reply_ids" not in st.session_state:
    st.session_state.processed_reply_ids = set()  # Global set to track all processed replies

# ────────────────────────────────────────────────
# MAIN APPLICATION
# ────────────────────────────────────────────────
def main():
    st.set_page_config(
        page_title="Savi - Unified Support Portal",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    load_custom_css()
    
    # Platform selection tabs in sidebar
    with st.sidebar:
        # Show voice recognition status warning if not available
        if not SPEECH_RECOGNITION_AVAILABLE:
            st.warning("⚠️ Voice input unavailable. Install: pip install SpeechRecognition")
        
        st.markdown("## 🎯 Platform Selection")
        st.markdown('<div class="sidebar-tabs">', unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📧 Email Support", 
                        key="email_tab",
                        width='stretch',
                        type="primary" if st.session_state.current_platform == "email" else "secondary"):
                switch_platform('email')
                st.rerun()
        
        with col2:
            if st.button("💬 Slack Support", 
                        key="slack_tab",
                        width='stretch',
                        type="primary" if st.session_state.current_platform == "slack" else "secondary"):
                switch_platform('slack')
                st.rerun()
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Instructions Management Section
        st.divider()
        st.subheader("📖 Instructions Management")
        
        # Show current instructions source
        if google_docs_service.use_direct_api:
            source_info = "🌐 Google Docs API"
        elif os.path.exists("instructions.txt"):
            source_info = "💾 Local File (instructions.txt)"
        else:
            source_info = "📄 Built-in Default"
        
        st.markdown(f"""
        <div style="background: #f8f9fa; padding: 0.8rem; border-radius: 10px; border-left: 4px solid #4285f4; margin: 0.5rem 0;">
            <strong>Current Source:</strong> {source_info}<br>
            <small>Platform: <strong>{st.session_state.current_platform.title()}</strong></small>
        </div>
        """, unsafe_allow_html=True)
        
        # Instruction controls
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Refresh", width='stretch', 
                        help="Reload instructions from current source"):
                with st.spinner("Refreshing instructions..."):
                    # Refresh RAG knowledge base
                    st.session_state.rag_initialized = False
                    initialize_rag_system()
                    st.success("✓ Instructions refreshed!")
                    st.rerun()
        
        with col2:
            if st.button("👁️ Preview", width='stretch', 
                        help="View current instructions"):
                with st.spinner("Loading instructions..."):
                    instructions = google_docs_service.get_instructions_by_platform(st.session_state.current_platform)
                    with st.expander(f"📄 Current Instructions", expanded=True):
                        # Show first 1500 chars for preview
                        preview = instructions[:1500] + "..." if len(instructions) > 1500 else instructions
                        st.text_area("", preview, height=300, disabled=True, key="instructions_preview")
        
        # Edit Instructions Section
        st.divider()
        st.subheader("✏️ Edit Instructions")
        
        # Load current instructions for editing
        current_instructions = google_docs_service.fetch_instructions()
        
        with st.expander("Edit Instructions (click to expand)"):
            edited_instructions = st.text_area(
                "Modify instructions:",
                value=current_instructions,
                height=400,
                key="instruction_editor"
            )
            
            if st.button("💾 Save to Local File", width='stretch'):
                if google_docs_service.update_local_instructions(edited_instructions):
                    # Refresh RAG
                    st.session_state.rag_initialized = False
                    st.success("✓ Instructions saved and reloaded!")
                    st.rerun()
        
        # Google Docs API Setup (Optional)
        st.divider()
        st.subheader("🌐 Google Docs API (Optional)")
        
        st.info("""
        **For Google Docs integration:**
        1. Get Google API Key from [Google Cloud Console](https://console.cloud.google.com)
        2. Add to .env file: `GOOGLE_API_KEY=your_api_key_here`
        3. Restart the app
        """)
        
        if GOOGLE_API_KEY:
            st.success("✅ Google API Key found!")
            if st.button("Test Google Docs Connection", width='stretch'):
                with st.spinner("Testing connection..."):
                    test_result = google_docs_service.fetch_instructions_via_api()
                    if test_result and len(test_result) > 100:
                        st.success(f"✓ Connected! Loaded {len(test_result)} characters")
                    else:
                        st.error("❌ Connection failed")
        else:
            st.warning("⚠️ GOOGLE_API_KEY not found in .env")
    
    # Initialize RAG system for current platform
    initialize_rag_system()
    
    # Initialize session in Supabase
    if supabase_service.use_supabase:
        supabase_service.ensure_session(
            st.session_state.session_id,
            st.session_state.current_platform,
            st.session_state.user_email,
            st.session_state.user_slack_id
        )
    
    # Check for team replies automatically
    current_time = time.time()
    if st.session_state.active_issues and (current_time - st.session_state.last_check_time > 30):
        with st.spinner(f"Checking for {st.session_state.current_platform} team updates..."):
            found_replies = check_team_replies_all_issues()
            st.session_state.last_check_time = current_time
            
            for reply in found_replies:
                # Only process replies for current platform
                if reply["platform"] == st.session_state.current_platform:
                    send_team_reply_to_user(reply)
    
    render_header()
    render_agent_status()
    
    st.markdown('<div class="chat-container">', unsafe_allow_html=True)
    
    # Initial greeting
    if not st.session_state.chat_history:
        now_str = datetime.now().strftime("%I:%M %p")
        greeting = get_gemini_response(is_start=True)
        validated_greeting = validate_ai_response(greeting, is_start=True)
        
        # Clean the greeting for display (remove corrupted emojis)
        if voice_handler:
            validated_greeting = voice_handler.clean_text_for_display(validated_greeting)
        
        st.session_state.chat_history.append({
            "role": "agent",
            "message": validated_greeting,
            "timestamp": now_str
        })
        
        # Save to Supabase
        if supabase_service.use_supabase:
            supabase_service.save_chat_message(
                role="agent",
                message=validated_greeting,
                platform=st.session_state.current_platform
            )
    
    # Display chat history
    for msg in st.session_state.chat_history:
        render_message(msg["role"], msg["message"], msg["timestamp"])
    
    # Auto-play last audio response if available (gtts only)
    if st.session_state.last_audio_file and st.session_state.voice_responses_enabled:
        import os
        if os.path.exists(st.session_state.last_audio_file):
            with open(st.session_state.last_audio_file, "rb") as audio_file:
                audio_bytes = audio_file.read()
                st.audio(audio_bytes, format="audio/mp3", autoplay=True)
            # Clear the audio file reference after playing
            st.session_state.last_audio_file = None
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Input form
    st.markdown('<div class="input-container">', unsafe_allow_html=True)
    
    # Voice input button (outside form) - Auto-submit to chat
    if SPEECH_RECOGNITION_AVAILABLE and voice_handler and voice_handler.mic_available:
        # Voice response toggle
        col_toggle, col_spacer = st.columns([3, 1])
        with col_toggle:
            voice_enabled = st.checkbox(
                "🔊 Enable Voice Responses (Read replies aloud)",
                value=st.session_state.voice_responses_enabled,
                key="voice_response_toggle"
            )
            st.session_state.voice_responses_enabled = voice_enabled
            
            if voice_enabled and not TTS_ENGINE:
                st.warning("⚠️ TTS not available. Install: `pip3 install pyttsx3` or `pip3 install gtts`")
        
        col_voice, col_upload = st.columns([1, 1])
        with col_voice:
            if st.button("🎤 Voice Input", width='stretch', type="secondary"):
                with st.spinner("🎤 Listening..."):
                    transcribed_text = voice_handler.listen(timeout=30, phrase_time_limit=20)
                    if transcribed_text:
                        # Add user message to chat
                        timestamp = datetime.now().strftime("%I:%M %p")
                        st.session_state.chat_history.append({
                            "role": "user",
                            "message": transcribed_text,
                            "timestamp": timestamp
                        })
                        
                        # Process with AI
                        is_greeting = not is_problem_description(transcribed_text)
                        history_context = "\n".join([f"{m['role']}: {m['message']}" for m in st.session_state.chat_history[-3:]])
                        
                        with st.spinner("🤖 Processing your message..."):
                            agent_output = get_gemini_response(
                                user_message=transcribed_text,
                                is_start=False,
                                history=history_context,
                                is_greeting=is_greeting
                            )
                            
                            agent_message, team_config = process_agent_response(agent_output, transcribed_text, is_greeting)
                            
                        # Clean the agent message for display
                        if voice_handler:
                            agent_message = voice_handler.clean_text_for_display(agent_message)
                        
                        st.session_state.chat_history.append({
                            "role": "agent",
                            "message": agent_message,
                            "timestamp": datetime.now().strftime("%I:%M %p")
                        })
                        
                        # Read response aloud if voice responses enabled
                        if st.session_state.voice_responses_enabled and voice_handler:
                            audio_result = voice_handler.speak(agent_message)
                            if audio_result and isinstance(audio_result, str):
                                st.session_state.last_audio_file = audio_result
                        
                        st.success(f"✅ Voice message sent!")
                        st.rerun()
        
        with col_upload:
            audio_file = st.file_uploader(
                "📁 Upload Audio", 
                type=['wav', 'mp3', 'ogg', 'm4a'],
                label_visibility="collapsed",
                key="audio_upload"
            )
            if audio_file:
                with st.spinner("🎧 Transcribing audio file..."):
                    transcribed = voice_handler.transcribe_audio_file(audio_file)
                    if transcribed:
                        # Add user message to chat
                        timestamp = datetime.now().strftime("%I:%M %p")
                        st.session_state.chat_history.append({
                            "role": "user",
                            "message": transcribed,
                            "timestamp": timestamp
                        })
                        
                        # Process with AI
                        is_greeting = not is_problem_description(transcribed)
                        history_context = "\n".join([f"{m['role']}: {m['message']}" for m in st.session_state.chat_history[-3:]])
                        
                        with st.spinner("🤖 Processing your message..."):
                            agent_output = get_gemini_response(
                                user_message=transcribed,
                                is_start=False,
                                history=history_context,
                                is_greeting=is_greeting
                            )
                            
                            agent_message, team_config = process_agent_response(agent_output, transcribed, is_greeting)
                            
                            # Clean the agent message for display
                            if voice_handler:
                                agent_message = voice_handler.clean_text_for_display(agent_message)
                            
                            st.session_state.chat_history.append({
                                "role": "agent",
                                "message": agent_message,
                                "timestamp": datetime.now().strftime("%I:%M %p")
                            })
                        
                        # Read response aloud if voice responses enabled
                        if st.session_state.voice_responses_enabled and voice_handler:
                            audio_result = voice_handler.speak(agent_message)
                            if audio_result and isinstance(audio_result, str):
                                st.session_state.last_audio_file = audio_result
                        
                        st.success(f"✅ Audio transcribed and sent!")
                        st.rerun()
    
    # Text input form
    with st.form(key="chat_form", clear_on_submit=True):
        col1, col2 = st.columns([8, 1])
        with col1:
            placeholder = "Type your message or use voice input..." + (
                " (will email relevant team)" if st.session_state.current_platform == "email" 
                else " (will notify Slack channel)"
            )
            
            user_input = st.text_input(
                "",
                placeholder=placeholder,
                key="input",
                label_visibility="collapsed"
            )
        with col2:
            submitted = st.form_submit_button("➤", width='stretch', type="primary")
    
    if submitted and user_input.strip():
        now_str = datetime.now().strftime("%I:%M %p")
        
        is_greeting = not is_problem_description(user_input)
        
        # Add user message
        st.session_state.chat_history.append({
            "role": "user",
            "message": user_input,
            "timestamp": now_str
        })
        
        # Save to Supabase
        if supabase_service.use_supabase:
            supabase_service.save_chat_message(
                role="user",
                message=user_input,
                platform=st.session_state.current_platform
            )
        
        # Get agent response (using instructions from Google Docs or local file)
        history_str = "\n".join([f"{m['role']}: {m['message']}" for m in st.session_state.chat_history[-5:]])
        agent_output = get_gemini_response(
            user_input, 
            history=history_str, 
            is_greeting=is_greeting
        )
        
        # Process the response
        a_msg, team_config = process_agent_response(
            agent_output, 
            user_input, 
            is_greeting
        )
        
        # Clean the agent message for display (remove corrupted emojis)
        if voice_handler:
            a_msg = voice_handler.clean_text_for_display(a_msg)
        
        # Add agent response to chat
        agent_now = datetime.now().strftime("%I:%M %p")
        st.session_state.chat_history.append({
            "role": "agent",
            "message": a_msg,
            "timestamp": agent_now
        })
        
        # Save to Supabase
        if supabase_service.use_supabase:
            supabase_service.save_chat_message(
                role="agent",
                message=a_msg,
                platform=st.session_state.current_platform,
                team_name=team_config['team_name'] if team_config else None,
                routed_email=team_config.get('email') if team_config and st.session_state.current_platform == 'email' else None,
                slack_channel=team_config.get('slack_channel') if team_config and st.session_state.current_platform == 'slack' else None,
                current_state=st.session_state.current_state
            )
        
        # Read response aloud if voice responses enabled
        if st.session_state.voice_responses_enabled and voice_handler:
            audio_result = voice_handler.speak(a_msg)
            if audio_result and isinstance(audio_result, str):
                st.session_state.last_audio_file = audio_result
        
        st.rerun()
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Sidebar Content (after tabs)
    with st.sidebar:
        st.markdown('<div class="sidebar-content">', unsafe_allow_html=True)
        
        # Session Info
        st.divider()
        st.subheader("📋 Session Info")
        st.info(f"**Platform:** {st.session_state.current_platform.title()}")
        st.info(f"**Session ID:** `{st.session_state.session_id}`")
        
        # Database status
        if supabase_service.use_supabase:
            st.success("✅ **Supabase**: Connected & Active")
        else:
            st.warning("⚠️ **Database**: Offline Mode")
        
        # Database Connection Test
        if supabase_service.use_supabase:
            if st.button("🔧 Test Database", width='stretch', type="secondary"):
                if supabase_service.test_connection():
                    st.success("✓ Supabase connection test passed!")
                else:
                    st.error("✗ Supabase connection test failed!")
        
        # Session Management
        st.divider()
        st.subheader("🔄 Session Management")
        
        if st.button("🔄 Start New Session", width='stretch', type="secondary"):
            reset_session()
            st.rerun()
        
        # User Info Section
        st.divider()
        st.subheader("👤 Your Contact Info")
        
        if st.session_state.current_platform == 'email':
            email_input = st.text_input(
                "Your Email Address",
                value=st.session_state.user_email or "",
                placeholder="yourname@example.com",
                key="sidebar_email_input"
            )
            
            if email_input and email_input != st.session_state.user_email:
                if re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email_input):
                    st.session_state.user_email = email_input
                    
                    # Update Supabase
                    if supabase_service.use_supabase:
                        supabase_service.save_user_info(email=email_input)
                        # Update session
                        supabase_service.ensure_session(
                            st.session_state.session_id,
                            st.session_state.current_platform,
                            email_input,
                            st.session_state.user_slack_id
                        )
                    
                    # Update active issues
                    for issue_id in st.session_state.active_issues:
                        if st.session_state.active_issues[issue_id]['platform'] == 'email':
                            st.session_state.active_issues[issue_id]['user_email'] = email_input
                    
                    st.success(f"✓ Email saved for all email issues")
                    st.rerun()
                else:
                    st.error("Please enter a valid email address")
        else:
            slack_input = st.text_input(
                "Your Slack Member ID",
                value=st.session_state.user_slack_id or "",
                placeholder="U1234567890 or @username",
                help="Find your Slack ID: Click your profile → Copy member ID"
            )
            
            if slack_input and slack_input != st.session_state.user_slack_id:
                if slack_input.startswith("U") and len(slack_input) == 11 or slack_input.startswith("@"):
                    st.session_state.user_slack_id = slack_input
                    
                    # Update Supabase
                    if supabase_service.use_supabase:
                        supabase_service.save_user_info(slack_id=slack_input)
                        # Update session
                        supabase_service.ensure_session(
                            st.session_state.session_id,
                            st.session_state.current_platform,
                            st.session_state.user_email,
                            slack_input
                        )
                    
                    # Update active issues
                    for issue_id in st.session_state.active_issues:
                        if st.session_state.active_issues[issue_id]['platform'] == 'slack':
                            st.session_state.active_issues[issue_id]['user_slack_id'] = slack_input
                    
                    st.success(f"✓ Slack ID saved for all Slack issues")
                    st.rerun()
                else:
                    st.warning("Enter valid Slack Member ID (starts with U) or @username")
        
        # Active Issues Section
        platform_issues = {
            issue_id: issue for issue_id, issue in st.session_state.active_issues.items()
            if issue['platform'] == st.session_state.current_platform
        }
        
        if platform_issues:
            st.divider()
            st.subheader("🎯 Active Issues")
            
            for issue_id, issue in platform_issues.items():
                status_emoji = {
                    "ongoing": "🟡",
                    "solved": "🟢",
                    "not_solved": "🔴",
                    "acknowledged": "🔵"
                }.get(issue['status'], "⚪")
                
                with st.expander(f"{status_emoji} Issue {issue_id}"):
                    st.write(f"**Team:** {issue['team_name']}")
                    st.write(f"**Status:** {issue['status'].title()}")
                    st.write(f"**Created:** {issue['created_at'][:19]}")
                    
                    if st.session_state.current_platform == 'email':
                        st.write(f"**Emails Sent:** {issue['emails_sent']}")
                    else:
                        st.write(f"**Slack Messages:** {issue['slack_messages_sent']}")
                        if issue.get('slack_channel'):
                            st.write(f"**Channel:** `{issue['slack_channel']}`")
                    
                    if issue['team_replies']:
                        st.write("**Latest Team Reply:**")
                        latest_reply = issue['team_replies'][-1]
                        reply_time = datetime.fromisoformat(latest_reply['timestamp']).strftime("%H:%M")
                        st.caption(f"{reply_time}: {latest_reply['message'][:80]}...")
                    
                    # Quick action buttons
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button(f"Check Reply", key=f"check_{issue_id}", width='stretch'):
                            with st.spinner(f"Checking Issue {issue_id}..."):
                                found_replies = check_team_replies_all_issues()
                                reply_found = False
                                for reply in found_replies:
                                    if reply["issue_id"] == issue_id and reply["platform"] == st.session_state.current_platform:
                                        send_team_reply_to_user(reply)
                                        reply_found = True
                                        break
                                
                                if reply_found:
                                    st.success(f"✓ Reply found for {issue_id}")
                                else:
                                    st.info(f"No new replies for {issue_id}")
                                st.rerun()
                    
                    with col2:
                        if st.button(f"Refresh", key=f"refresh_{issue_id}", width='stretch'):
                            st.rerun()
        
        # Teams Configuration
        st.divider()
        st.subheader("👥 Teams Configuration")
        
        teams = supabase_service.get_teams_from_supabase(st.session_state.current_platform)
        
        if teams:
            # Create DataFrame for display
            display_data = []
            for team in teams:
                if st.session_state.current_platform == 'email':
                    display_data.append({
                        "Team": team['team_name'],
                        "Email": team.get('email', ''),
                        "Keywords": ", ".join(team.get('keywords', [])[:3])
                    })
                else:
                    display_data.append({
                        "Team": team['team_name'],
                        "Channel": team.get('slack_channel', ''),
                        "Webhook": "✅" if team.get('webhook_url') else "❌",
                        "Keywords": ", ".join(team.get('keywords', [])[:3])
                    })
            
            df = pd.DataFrame(display_data)
            st.dataframe(
                df,
                width='stretch',
                hide_index=True
            )
            
            st.caption(f"Total: {len(teams)} teams configured for {st.session_state.current_platform}")
        else:
            st.info(f"No teams configured for {st.session_state.current_platform} yet")
        
        # Testing Section
        st.divider()
        st.subheader("🧪 Testing Tools")
        
        # Test email sending
        if st.session_state.current_platform == 'email':
            if st.button("📧 Test Email System", width='stretch', type="secondary"):
                test_email = st.session_state.user_email or "test@example.com"
                if email_manager.send_email(test_email, "Test Email", "This is a test email from the support system."):
                    st.success("✓ Test email sent successfully!")
                else:
                    st.error("✗ Failed to send test email")
        
        # Test Slack connection
        if st.session_state.current_platform == 'slack':
            if st.button("💬 Test Slack Connection", width='stretch', type="secondary"):
                if slack_manager.client:
                    try:
                        slack_manager.client.auth_test()
                        st.success("✓ Slack connection successful!")
                    except Exception as e:
                        st.error(f"✗ Slack connection failed: {str(e)}")
                else:
                    st.error("✗ Slack not configured")
            
            # Test DM sending
            st.divider()
            
            # List workspace users
            if st.button("👥 List Workspace Users", width='stretch', type="secondary"):
                if slack_manager.client:
                    try:
                        response = slack_manager.client.users_list()
                        if response['ok']:
                            st.write("**Users in workspace:**")
                            for user in response['members']:
                                if not user.get('is_bot') and not user.get('deleted'):
                                    st.write(f"- {user.get('real_name', 'Unknown')} - ID: `{user['id']}`")
                        else:
                            st.error(f"Error: {response.get('error', 'Unknown')}")
                    except Exception as e:
                        st.error(f"Error listing users: {str(e)}")
                else:
                    st.error("Slack not configured")
            
            test_user_id = st.text_input("🧪 Test DM - Enter Slack User ID:", placeholder="U0ADW0R8KM5")
            test_message = st.text_area("Message:", value="🔔 Test notification: Your issue has been resolved!", height=100)
            
            if st.button("📤 Send Test DM", width='stretch', type="primary"):
                if test_user_id and test_message:
                    result = slack_manager.send_direct_message(test_user_id, test_message)
                    if result:
                        st.success(f"✅ DM sent to {test_user_id}!")
                    else:
                        st.error(f"❌ Failed to send DM to {test_user_id}")
                else:
                    st.warning("Please enter both User ID and message")
                    st.warning("⚠️ Slack bot token not configured")
        
        # Force reply check
        if st.button("🔄 Force Reply Check", width='stretch', type="secondary"):
            with st.spinner("Checking for replies..."):
                found_replies = check_team_replies_all_issues()
                if found_replies:
                    st.success(f"✓ Found {len(found_replies)} new replies")
                    for reply in found_replies[:3]:  # Show first 3
                        st.info(f"Issue {reply['issue_id']}: {reply['team_message'][:50]}...")
                else:
                    st.info("No new replies found")
        
        # Analytics
        st.divider()
        st.subheader("📊 Platform Analytics")
        
        if st.button("Show Analytics", width='stretch'):
            with st.spinner("Fetching analytics..."):
                analytics = supabase_service.get_analytics(st.session_state.current_platform)
                
                if analytics:
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("Total Issues", analytics.get('total_issues', 0))
                        st.metric("Solved", analytics.get('solved_issues', 0))
                    with col2:
                        st.metric("Ongoing", analytics.get('ongoing_issues', 0))
                        response_time = analytics.get('avg_response_time', 0)
                        if response_time > 0:
                            st.metric("Avg Response", f"{response_time/60:.1f} min")
                        else:
                            st.metric("Avg Response", "0 min")
                else:
                    st.info("No analytics data available yet")
        
        # Export Data
        st.divider()
        st.subheader("📥 Export Data")
        
        if st.button("Export Chat History", width='stretch'):
            with st.spinner("Exporting chat history..."):
                df = supabase_service.export_chat_history()
                if not df.empty:
                    csv = df.to_csv(index=False)
                    st.download_button(
                        label="Download CSV",
                        data=csv,
                        file_name=f"chat_history_{st.session_state.session_id}_{st.session_state.current_platform}.csv",
                        mime="text/csv",
                        width='stretch'
                    )
                else:
                    st.warning("No chat history to export")
        
        # Voice Features
        st.divider()
        st.subheader("🎤 Voice Features")
        
        if SPEECH_RECOGNITION_AVAILABLE:
            if voice_handler and voice_handler.mic_available:
                st.success("✅ Microphone available")
                st.info("""
                **How to use:**
                1. Click '🎤 Voice Input' button
                2. Speak your message
                3. Text will appear in input box
                4. Click 'Send' to submit
                
                **Or upload an audio file** for transcription.
                """)
            else:
                st.warning("⚠️ Microphone not detected")
        else:
            st.error("❌ Speech recognition not installed")
            st.code("pip install SpeechRecognition")
        
        # RAG System Debug
        st.divider()
        st.subheader("🔍 RAG System Debug")
        
        if st.button("🔄 Refresh Knowledge Base", width='stretch'):
            with st.spinner("Refreshing RAG knowledge base..."):
                st.session_state.rag_initialized = False
                initialize_rag_system()
                st.success("Knowledge base refreshed!")
                st.rerun()
        
        # Debug query box
        debug_query = st.text_input("Test RAG query:", placeholder="Enter a query to test RAG...", key="rag_debug")
        if debug_query:
            with st.spinner("Searching knowledge base..."):
                relevant_chunks = st.session_state.rag_system.search_relevant_context(debug_query)
                if relevant_chunks:
                    st.info(f"Found {len(relevant_chunks)} relevant chunks:")
                    for i, chunk in enumerate(relevant_chunks, 1):
                        with st.expander(f"Chunk {i} (click to expand)"):
                            st.write(chunk[:500] + "..." if len(chunk) > 500 else chunk)
                else:
                    st.warning("No relevant chunks found.")
        
        st.markdown('</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()