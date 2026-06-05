# .gitattributes

```
# Auto detect text files and perform LF normalization
* text=auto

```

# .gitignore

```
# ── Secrets ────────────────────────────────────────────────
.env
credentials.json

# ── Python ─────────────────────────────────────────────────
__pycache__/
*.py[cod]
*.pyo
*.pyd
.Python

# ── Virtual environments ────────────────────────────────────
.venv/
venv/
env/

# ── Streamlit cache ────────────────────────────────────────
.streamlit/

# ── OS files ───────────────────────────────────────────────
.DS_Store
Thumbs.db

# ── IDE ────────────────────────────────────────────────────
.vscode/
.idea/
*.sublime-project
*.sublime-workspace

```

# .streamlit\config.toml

```toml
[client]
showErrorDetails = false
toolbarMode = "minimal"

[server]
headless = true
port = 8501
maxMessageSize = 200
enableXsrfProtection = false
enableCORS = false
runOnSave = false

[browser]
gatherUsageStats = false
serverAddress = "localhost"

[logger]
level = "error"

[theme]
primaryColor = "#0084ff"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
font = "sans serif"





```

# main\.streamlit\config.toml

```toml
[client]
showErrorDetails = false
toolbarMode = "minimal"

[server]
headless = true
port = 8051
maxMessageSize = 200
enableXsrfProtection = false
enableCORS = false
runOnSave = false

[browser]
gatherUsageStats = false
serverAddress = "localhost"

[logger]
level = "error"

[theme]
primaryColor = "#0084ff"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
font = "sans serif"


```

# main\app34_slack_and_email_with_voice.py

```py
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
import logging
import warnings

# ────────────────────────────────────────────────
# Suppress Warnings and Debug Logs
# ────────────────────────────────────────────────
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", message=".*MaxListenersExceededWarning.*")
warnings.filterwarnings("ignore", message=".*torchvision.*")
warnings.filterwarnings("ignore", message=".*torch.*")
warnings.filterwarnings("ignore", message=".*Accessing `__path__`.*")

logging.getLogger("asyncio").setLevel(logging.ERROR)
logging.getLogger("urllib3").setLevel(logging.ERROR)
logging.getLogger("transformers").setLevel(logging.ERROR)
logging.getLogger("streamlit.watcher").setLevel(logging.CRITICAL)
logging.getLogger("streamlit.config").setLevel(logging.ERROR)

# Suppress EventEmitter and WebSocket warnings in transformers
import sys
if 'transformers' in sys.modules:
    logging.getLogger("transformers.image_processing").setLevel(logging.CRITICAL)

# ────────────────────────────────────────────────
# Voice Handler Import
# ────────────────────────────────────────────────
from voice_handler import VoiceHandler, SPEECH_RECOGNITION_AVAILABLE, TTS_ENGINE

# ────────────────────────────────────────────────
# Janashakthi Feature Imports
# ────────────────────────────────────────────────
try:
    from policy_lookup import extract_policy_id, check_policy_status, format_policy_card
    POLICY_LOOKUP_AVAILABLE = True
except ImportError:
    POLICY_LOOKUP_AVAILABLE = False

try:
    from claim_flows import detect_claim_intent, get_claim_flow
    CLAIM_FLOWS_AVAILABLE = True
except ImportError:
    CLAIM_FLOWS_AVAILABLE = False

try:
    from calculator import render_calculator_sidebar
    CALCULATOR_AVAILABLE = True
except ImportError:
    CALCULATOR_AVAILABLE = False

try:
    from chat_extractor import extract_calculator_values
    EXTRACTOR_AVAILABLE = True
except ImportError:
    EXTRACTOR_AVAILABLE = False
    def extract_calculator_values(text): return {}


# ────────────────────────────────────────────────
# UI Components Import
# ────────────────────────────────────────────────
from ui_components import (
    load_custom_css,
    render_header,
    render_agent_status,
    render_message,
    render_platform_selector,
    render_instructions_management,
    render_session_info,
    render_session_management,
    render_user_info,
    render_active_issues,
    render_teams_configuration,
    render_testing_tools,
    render_voice_features,
    render_faq_panel,
    render_calculator_widget,
    render_rag_debug,
    detect_calculator_intent,
)

# ────────────────────────────────────────────────
# RAG System imports
# ────────────────────────────────────────────────
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    st.warning("sentence-transformers not installed. RAG features will be limited.")
    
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

# Configure Gemini
genai.configure(api_key=GEMINI_API_KEY)
MODEL = genai.GenerativeModel('gemini-2.5-flash')

# ────────────────────────────────────────────────
# Local Instructions Service Class
# ────────────────────────────────────────────────
class LocalInstructionsService:
    # Resolve instructions.txt relative to this script's own directory,
    # with a fallback to the project root (one level up). This makes the
    # path correct regardless of the CWD when Streamlit is launched.
    _SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    _INSTRUCTIONS_PATH = os.path.join(_SCRIPT_DIR, "instructions.txt")
    _FALLBACK_PATH = os.path.join(os.path.dirname(_SCRIPT_DIR), "instructions.txt")

    @classmethod
    def _resolve_path(cls):
        """Return the first instructions.txt path that exists."""
        if os.path.exists(cls._INSTRUCTIONS_PATH):
            return cls._INSTRUCTIONS_PATH
        if os.path.exists(cls._FALLBACK_PATH):
            return cls._FALLBACK_PATH
        return cls._INSTRUCTIONS_PATH  # preferred location for writes

    def __init__(self):
        path = self._resolve_path()
        if os.path.exists(path):
            st.sidebar.success("✓ Using local instructions.txt")
        else:
            st.sidebar.info("ℹ️ Creating instructions.txt with default instructions")
            self._create_default_file()

    def _create_default_file(self):
        """Show error when instructions.txt doesn't exist."""
        st.sidebar.error("❌ instructions.txt file not found!")
        st.sidebar.info(f"ℹ️ Please ensure instructions.txt exists in: {self._SCRIPT_DIR}")
        st.error("Critical: instructions.txt file is missing. Please add it to continue.")
        st.stop()

    def fetch_instructions(self):
        """Load instructions from local instructions.txt file."""
        try:
            path = self._resolve_path()
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                if not content.strip():
                    st.sidebar.error("❌ instructions.txt is empty!")
                    st.error("Critical: instructions.txt file is empty. Please add instructions.")
                    st.stop()
                return content
            else:
                st.sidebar.error("❌ instructions.txt file not found!")
                st.error("Critical: instructions.txt file is missing. Please add it to continue.")
                st.stop()
        except Exception as e:
            st.sidebar.error(f"❌ Error reading instructions.txt: {str(e)}")
            st.error(f"Critical: Cannot read instructions.txt - {str(e)}")
            st.stop()

    def update_local_instructions(self, new_instructions):
        """Update the local instructions file."""
        try:
            path = self._resolve_path()
            with open(path, "w", encoding="utf-8") as f:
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
                if section_count >= 10:
                    break

        return "\n".join(summary_lines[:10])

# Initialize instructions service
instructions_service = LocalInstructionsService()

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
    def __init__(self, instructions_service):
        try:
            if SENTENCE_TRANSFORMERS_AVAILABLE:
                self.model = SentenceTransformer('all-MiniLM-L6-v2')
            else:
                self.model = None
            self.knowledge_base = []
            self.embeddings = []
            self.chunks = []
            self.instructions_service = instructions_service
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
    
    def _collect_knowledge_texts(self) -> List[tuple]:
        """
        Collect (source_label, text) pairs from:
          1. main/knowledge_base/*.txt  — rich product knowledge files
          2. instructions.txt           — fallback / routing instructions (product section only)
        Returns a list of (label, text) tuples.
        """
        import os
        sources = []

        # ── 1. knowledge_base/ folder (primary source) ──
        _dir = os.path.dirname(os.path.abspath(__file__))
        kb_dir = os.path.join(_dir, "knowledge_base")

        if os.path.isdir(kb_dir):
            txt_files = sorted([f for f in os.listdir(kb_dir) if f.endswith(".txt")])
            for fname in txt_files:
                fpath = os.path.join(kb_dir, fname)
                try:
                    with open(fpath, "r", encoding="utf-8") as fh:
                        content = fh.read().strip()
                    if content:
                        sources.append((fname, content))
                except Exception as e:
                    st.sidebar.warning(f"⚠️ Could not read {fname}: {e}")
        else:
            st.sidebar.info("ℹ️ knowledge_base/ folder not found — using instructions.txt only")

        # ── 2. instructions.txt as supplementary source ──
        try:
            instr_text = self.instructions_service.fetch_instructions()
            if instr_text:
                sources.append(("instructions.txt", instr_text))
        except Exception:
            pass

        return sources

    def build_knowledge_base(self, platform='email'):
        """Build knowledge base from all files in knowledge_base/ folder + instructions.txt."""
        self.knowledge_base = []
        self.embeddings = []
        self.chunks = []
        self.source_labels = []  # Track which file each chunk came from

        sources = self._collect_knowledge_texts()

        if not sources:
            st.sidebar.error("❌ RAG: No knowledge sources found!")
            return

        all_chunks = []
        all_labels = []

        for label, text in sources:
            file_chunks = self.chunk_text(text, chunk_size=300, overlap=50)
            all_chunks.extend(file_chunks)
            all_labels.extend([label] * len(file_chunks))

        total_files = len(sources)
        total_chunks = len(all_chunks)

        if not self.model:
            # Fallback: no embeddings, just store raw chunks
            st.sidebar.warning("⚠️ RAG: No embedding model — using basic chunking")
            self.chunks = all_chunks
            self.knowledge_base = all_chunks
            self.source_labels = all_labels
            st.sidebar.success(f"✓ RAG: {total_files} files | {total_chunks} chunks (no embeddings)")
            return

        # Build embeddings for each chunk
        for chunk, label in zip(all_chunks, all_labels):
            try:
                embedding = self.model.encode(chunk)
                self.embeddings.append(embedding)
                self.knowledge_base.append(chunk)
                self.source_labels.append(label)
                self.chunks.append(chunk)
            except Exception as e:
                st.sidebar.warning(f"⚠️ Embedding error in {label}: {e}")
                self.knowledge_base.append(chunk)
                self.source_labels.append(label)
                self.chunks.append(chunk)

        file_names = ", ".join(sorted(set(all_labels)))
        st.sidebar.success(
            f"✓ RAG: {total_files} files | {len(self.knowledge_base)} chunks"
        )

    def search_relevant_context(self, query: str, top_k: int = 3) -> List[str]:
        """Search for relevant context across all knowledge base files."""
        results = self.search_with_debug(query, top_k=top_k)
        return [r["chunk"] for r in results]

    def search_with_debug(self, query: str, top_k: int = 3) -> List[dict]:
        """
        Search knowledge base and return rich debug info.
        Each result dict has: chunk, source, score
        """
        if not self.knowledge_base:
            return []

        # No embedding model — return first chunks with score=None
        if not self.embeddings or not self.model:
            labels = getattr(self, "source_labels", ["unknown"] * len(self.knowledge_base))
            return [
                {"chunk": self.knowledge_base[i], "source": labels[i], "score": None}
                for i in range(min(top_k, len(self.knowledge_base)))
            ]

        try:
            query_embedding = self.model.encode(query)
            labels = getattr(self, "source_labels", ["unknown"] * len(self.embeddings))

            similarities = []
            for emb in self.embeddings:
                score = float(
                    np.dot(query_embedding, emb) / (
                        np.linalg.norm(query_embedding) * np.linalg.norm(emb)
                    )
                )
                similarities.append(score)

            indices = np.argsort(similarities)[-top_k:][::-1]
            results = [
                {
                    "chunk": self.knowledge_base[idx],
                    "source": labels[idx] if idx < len(labels) else "unknown",
                    "score": round(similarities[idx], 4),
                }
                for idx in indices
            ]
            return results

        except Exception as e:
            st.sidebar.error(f"RAG search error: {str(e)}")
            labels = getattr(self, "source_labels", ["unknown"] * len(self.knowledge_base))
            return [
                {"chunk": self.knowledge_base[i], "source": labels[i], "score": None}
                for i in range(min(top_k, len(self.knowledge_base)))
            ]


    def refresh_knowledge_base(self, platform='email'):
        """Refresh knowledge base from knowledge_base/ folder + instructions.txt."""
        self.build_knowledge_base(platform)
        st.sidebar.success("✓ RAG knowledge base refreshed from all sources")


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
    
    def send_to_slack(self, team_config, message, issue_id=None, session_id=None, priority=None):
        """Send message to Slack using webhook or SDK with interactive buttons and priority."""
        webhook_url = team_config.get('webhook_url', '')
        
        # If we have bot token, use Slack SDK for interactive messages
        if self.client and team_config.get('slack_channel'):
            try:
                channel = team_config['slack_channel']
                if not channel.startswith('#'):
                    channel = '#' + channel
                
                # Create blocks with interactive buttons and priority
                blocks = self._create_interactive_blocks(issue_id, session_id, message, priority)
                
                # Get priority emoji for header
                priority_header = self._get_priority_header(priority)
                
                # Get priority emoji for header
                priority_header = self._get_priority_header(priority)
                
                response = self.client.chat_postMessage(
                    channel=channel,
                    text=f"{priority_header} New Support Request: Issue {issue_id}",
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
    
    def _get_priority_header(self, priority):
        """Get priority header with emoji and urgency indicator."""
        priority_map = {
            1: "🔴 CRITICAL",
            2: "🟡 HIGH",
            3: "🟢 NORMAL"
        }
        return priority_map.get(priority, "🚨")
    
    def _get_priority_info(self, priority):
        """Get priority information including response time expectation."""
        priority_info = {
            1: {"level": "🔴 Priority 1 - CRITICAL", "time": "1 hour", "emoji": "🔴"},
            2: {"level": "🟡 Priority 2 - HIGH", "time": "24 hours", "emoji": "🟡"},
            3: {"level": "🟢 Priority 3 - NORMAL", "time": "2 days", "emoji": "🟢"}
        }
        return priority_info.get(priority, {"level": "⚪ Unknown Priority", "time": "TBD", "emoji": "⚪"})
    
    def _create_interactive_blocks(self, issue_id, session_id, message, priority=None):
        """Create Slack blocks with instructions for thread replies and priority info."""
        
        # Get priority information
        priority_info = self._get_priority_info(priority) if priority else None
        priority_header = self._get_priority_header(priority) if priority else "🚨"
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{priority_header} New Support Request: Issue {issue_id}"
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
            }
        ]
        
        # Add priority information if available
        if priority_info:
            blocks.append({
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Priority:*\n{priority_info['level']}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Expected Response:*\n⏰ Within {priority_info['time']}"
                    }
                ]
            })
        
        blocks.extend([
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
                        "text": "🔔 Reply in thread to notify the user automatically"
                    }
                ]
            }
        ])
        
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

# ────────────────────────────────────────────────
# Caching for Expensive Resources
# ────────────────────────────────────────────────
@st.cache_resource
def initialize_voice_handler():
    """Initialize VoiceHandler with caching to prevent recreation on reruns."""
    try:
        if SPEECH_RECOGNITION_AVAILABLE:
            return VoiceHandler()
        return None
    except Exception as e:
        return None

@st.cache_resource
def initialize_email_manager():
    """Initialize EmailManager with caching."""
    return EmailManager()

@st.cache_resource
def initialize_slack_manager():
    """Initialize SlackManager with caching."""
    return SlackManager(supabase_service)

# Do NOT initialize managers at module level - will be done in main()
email_manager = None
slack_manager = None
voice_handler = None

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
        'something wrong', 'something is wrong',
        # ── Janashakthi Insurance Keywords ──
        'claim', 'policy', 'premium', 'maturity', 'coverage', 'benefit',
        'surrender', 'loan against', 'nominee', 'death benefit', 'lapsed',
        'renewal', 'receipt', 'certificate', 'document', 'hospital',
        'hospitalized', 'accident', 'critical illness', 'policy number',
        'how much', 'insurance', 'insured', 'endowment', 'term plan',
        'rider', 'sum assured', 'reinstate', 'reinstatement', 'grace period',
        'bonus', 'maturity value', 'surrender value', 'paid up', 'lapse',
        'death claim', 'medical claim', 'passed away', 'died', 'disability'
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
# AI Response Functions
# ────────────────────────────────────────────────
def get_gemini_response(user_message=None, is_start=False, history="", is_greeting=False):
    """Get response from Gemini using instructions from local file."""
    
    # ═══════════════════════════════════════════════════════════════════
    # SECTION 1: Get RAG Context
    # ═══════════════════════════════════════════════════════════════════
    rag_context = ""
    if not is_start and st.session_state.rag_initialized:
        if is_greeting:
            rag_context = ""
        else:
            relevant_chunks = st.session_state.rag_system.search_relevant_context(user_message)
            if relevant_chunks:
                rag_context = "\n\nRELEVANT INSTRUCTIONS:\n" + "\n".join([f"📌 {chunk}" for chunk in relevant_chunks[:2]])
    
    # ═══════════════════════════════════════════════════════════════════
    # SECTION 2: Determine Contact Info Requirements
    # ═══════════════════════════════════════════════════════════════════
    has_contact_info = False
    if st.session_state.current_platform == 'email':
        has_contact_info = bool(st.session_state.user_email)
    else:  # slack
        has_contact_info = bool(st.session_state.user_slack_id)
    
    # Platform-specific contact request message
    if st.session_state.current_platform == 'email':
        contact_request = "Ask for their EMAIL ADDRESS"
    else:  # slack
        contact_request = "Ask for their SLACK ID (e.g., @username or U01234567)"
    
    # ═══════════════════════════════════════════════════════════════════
    # SECTION 3: Build Session Info
    # ═══════════════════════════════════════════════════════════════════
    session_info = f"""
        CURRENT SESSION INFO:
        - Platform: {st.session_state.current_platform}
        - Session ID: {st.session_state.session_id}
        - Status: {st.session_state.current_state}
        - User Email: {st.session_state.user_email or 'Not provided yet'}
        - User Slack ID: {st.session_state.user_slack_id or 'Not provided yet'}
        - Active Issues: {len(st.session_state.active_issues)}
        - Contact Info Provided: {'YES - Do NOT ask for contact info' if has_contact_info else 'NO - ' + contact_request}
        """

    # ─── Inject last-shown policy context so follow-up questions are answered correctly ───
    last_policy = st.session_state.get('last_policy_shown')
    policy_context_str = ""
    if last_policy:
        pi = last_policy['policy_info']
        policy_context_str = (
            f"\n        - Last Policy Shown: {last_policy['policy_id']} | "
            f"Plan: {pi.get('plan_name', 'N/A')} | "
            f"Holder: {pi.get('holder_name', 'N/A')} | "
            f"Status: {pi.get('status', 'N/A')} | "
            f"Premium: {pi.get('premium_amount', 'N/A')} | "
            f"Sum Assured: {pi.get('sum_assured', 'N/A')}"
            f"\n        NOTE: The customer may be asking follow-up questions about this policy. "
            f"Answer using the above details. Do NOT output JSON for follow-up questions."
        )
        session_info += policy_context_str
    
    # ═══════════════════════════════════════════════════════════════════
    # SECTION 4: Get Available Teams
    # ═══════════════════════════════════════════════════════════════════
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
    
    # ═══════════════════════════════════════════════════════════════════
    # SECTION 5: Build Prompt with RAG Context (Always Optimized)
    # ═══════════════════════════════════════════════════════════════════
    st.sidebar.success("🎯 Using RAG-optimized approach")
    
    # Minimal system instructions (core rules only)
    minimal_instructions = """
        You are Shakthi, an AI assistant for Janashakthi Life Insurance PLC.
        You help customers with life insurance policy questions, claim guidance, and support.
        Always respond in a warm, professional, and empathetic tone.

        1. GREETINGS: For simple greetings (hi/hello/thanks), respond warmly. NO JSON output.

        2. POLICY FAQ: When a user asks a general insurance question (what is endowment,
           how does a claim work, surrender value, reinstatement, premium, etc.):
           - Answer directly and helpfully using the RAG context provided.
           - Do NOT output JSON for pure FAQ questions.
           - If the question is about THEIR specific policy (a follow-up after a policy card
             was shown), use the 'Last Policy Shown' context in the session info.

        3. PROBLEMS / ROUTING: When user describes a specific problem needing team help:
        - Output valid JSON with team routing info FIRST
        - Include "priority" field (1=Critical/1hr, 2=High/24hr, 3=Normal/2days)
        - Then write friendly acknowledgment message
        - Then team notification with [ID] placeholder
        - Ask for contact info if not provided

        4. JSON FORMAT:
        Email: {"team_name": "X", "email": "X", "summary": "X", "priority": 1-3}
        Slack: {"team_name": "X", "slack_channel": "#X", "summary": "X", "level": 1-3, "priority": 1-3}

        5. RESPONSE STRUCTURE (for routing only):
        Line 1: Friendly intro acknowledging the problem
        Line 2: Team notification with Issue: [ID]
        Line 3: Contact info request (if needed)

        6. Use RAG context below to determine correct team and provide accurate answers.
        """
    
    # ───────────────────────────────────────────────────────────────
    # Build Prompt Based on Message Type
    # ───────────────────────────────────────────────────────────────
    if is_start:
        # Scenario 1: Initial greeting
        prompt = f"""{minimal_instructions}

            User just started the chat. Respond with ONLY a warm greeting.

            DO NOT output JSON. DO NOT route to any team. DO NOT ask for contact info.

            Current platform: {st.session_state.current_platform}"""
    
    elif is_greeting:
        # Scenario 2: Simple greeting during conversation
        prompt = f"""{minimal_instructions}

            User: {user_message}

            This appears to be a simple greeting. Respond warmly.

            DO NOT output JSON. DO NOT route to any team. DO NOT ask for contact info.

            Current platform: {st.session_state.current_platform}"""
    
    else:
        # Scenario 3: Regular conversation with RAG context
        prompt = f"""{minimal_instructions}

            User: {user_message}

            {session_info}

            AVAILABLE TEAMS FOR {st.session_state.current_platform.upper()}:
            {teams_formatted}

            Chat History (last 3 messages):
            {history[-500:]}

            {rag_context}

            Current platform: {st.session_state.current_platform}

            Respond according to the rules above. If this is a new problem, output JSON first then message."""
    
    # ───────────────────────────────────────────────────────────────
    # Send to Gemini
    # ───────────────────────────────────────────────────────────────
    try:
        response = MODEL.generate_content([prompt])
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
                    clean_response = "Hello! 😊 I'm Shakthi from Janashakthi Life Insurance. How can I help you today?"
                return clean_response
            else:
                return "Hello! 😊 I'm Shakthi from Janashakthi Life Insurance. How can I help you today?"
        
        # For problem descriptions, keep JSON for parsing but don't show raw response
        # The parse_gemini_output function will extract and separate them
    
    return response_text

def parse_gemini_output(text, platform='email'):
    """Parse Gemini JSON output with validation and extract priority."""
    try:
        text = text.strip()
        start_idx = text.find('{')
        end_idx = text.rfind('}') + 1
        
        if start_idx == -1 or end_idx == 0:
            return None, None, text, None
        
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
        
        # Extract priority (default to 2 if not provided)
        priority = data.get("priority", 2)
        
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
            
            return team_config, summary, message, priority
            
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
            
            return team_config, summary, message, priority
        
    except json.JSONDecodeError:
        st.sidebar.warning("⚠️ JSON parsing failed in AI response")
        return None, None, text, None
    except Exception:
        return None, None, text, None

def process_agent_response(agent_output: str, user_message: str, is_greeting: bool):
    """Process agent response for current platform."""
    
    validated_response = validate_ai_response(
        agent_output, 
        is_start=False, 
        is_greeting=is_greeting,
        user_message=user_message
    )
    
    team_config, summary, a_msg, priority = parse_gemini_output(
        validated_response, 
        st.session_state.current_platform
    )
    
    if team_config and not is_greeting and is_problem_description(user_message):
        # Create a new issue with priority
        issue_id = create_new_issue(
            description=user_message[:200],
            team_config=team_config,
            platform=st.session_state.current_platform,
            priority=priority
        )
        
        # Send to team with priority
        if send_issue_to_team(issue_id, user_message):
            # Check if AI already included notification in response
            if "Issue:" not in a_msg and issue_id not in a_msg:
                # AI didn't include notification, add it
                if st.session_state.current_platform == 'email':
                    a_msg += f"\n\n✅ **I've forwarded this to the {team_config['team_name']} team (Issue: {issue_id}).** They'll get back to you soon!"
                    
                    if not st.session_state.user_email:
                        a_msg += "\n\n📧 To keep you updated, could you please share your email address?"
                else:
                    a_msg += f"\n\n✅ **I've notified the {team_config['team_name']} team on Slack ({team_config.get('slack_channel', '#general-support')}) - Issue: {issue_id}.**\n\nThey'll reply in the thread, and you'll receive their response via direct message."
                    
                    if not st.session_state.user_slack_id:
                        a_msg += "\n\n💬 *Want real-time updates?* Provide your Slack ID to get direct messages when the team responds!"
            else:
                # AI included notification template, replace [ID] placeholder with actual issue ID
                a_msg = a_msg.replace("[ID]", issue_id)
                
                # Also replace session_id if AI accidentally used it instead of [ID]
                if st.session_state.session_id in a_msg:
                    a_msg = a_msg.replace(st.session_state.session_id, issue_id)
                
                # Clean up any extra newlines
                a_msg = a_msg.replace("\n\n\n", "\n\n").strip()
            
            # Update issue status
            update_issue_status(issue_id, "ongoing", "Issue sent to team")
        else:
            a_msg += "\n\n⚠️ Sorry, there was an issue contacting the team. Please try again in a moment."
    
    elif is_greeting:
        if "team" in a_msg.lower() and ("forward" in a_msg.lower() or "notify" in a_msg.lower()):
            a_msg = "Hello! 😊 I'm Shakthi from Janashakthi Life Insurance. How can I help you today?"
    
    return a_msg, team_config

# ────────────────────────────────────────────────
# Issue Management Functions
# ────────────────────────────────────────────────
def create_new_issue(description: str, team_config: dict, platform: str = 'email', priority: int = 2):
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
        "priority": priority,  # Store priority (1, 2, or 3)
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
        
        # Get priority from issue
        priority = issue.get('priority', 2)  # Default to priority 2 if not set
        
        success = slack_manager.send_to_slack(
            team_config,
            issue['description'],
            issue_id,
            st.session_state.session_id,
            priority=priority  # Pass priority to Slack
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
# MAIN APPLICATION
# ────────────────────────────────────────────────
def main():
    st.set_page_config(
        page_title="Shakthi - Janashakthi Insurance Assistant",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Initialize managers with caching (must be after set_page_config)
    global email_manager, slack_manager, voice_handler
    email_manager = initialize_email_manager()
    slack_manager = initialize_slack_manager()
    voice_handler = initialize_voice_handler()
    
    # ────────────────────────────────────────────────
    # Initialize App Session (prevent redundant initialization)
    # ────────────────────────────────────────────────
    if "_app_initialized" not in st.session_state:
        st.session_state._app_initialized = True
        # App initialization logic happens automatically via session state checks below
    
    # Suppress browser console warnings
    st.markdown("""
    <script>
        // Aggressive suppression of browser extension and Streamlit internal warnings
        const originalWarn = console.warn;
        const originalError = console.error;
        const originalLog = console.log;
        
        const warningsToSuppress = [
            'MaxListenersExceededWarning',
            'EventEmitter memory leak',
            'orphaned data',
            'malformed chunk',
            'WebSocket is closed',
            'WebSocket connection',
            'ObjectMultiplex',
            'close listeners',
            'end listeners',
            'app-init-liveness',
            'background-liveness',
            '_stcore/stream'
        ];
        
        // Block specific warning patterns
        const blockPatterns = [
            /MaxListenersExceededWarning/i,
            /EventEmitter/i,
            /WebSocket/i,
            /ObjectMultiplex/i,
            /orphaned data/i,
            /malformed chunk/i,
            /listeners added/i,
            /memory leak/i,
            /_stcore/i
        ];
        
        console.warn = function(...args) {
            const message = args.join(' ');
            if (blockPatterns.some(pattern => pattern.test(message))) {
                return; // Silently suppress
            }
            originalWarn.apply(console, args);
        };
        
        console.error = function(...args) {
            const message = args.join(' ');
            if (blockPatterns.some(pattern => pattern.test(message))) {
                return; // Silently suppress
            }
            originalError.apply(console, args);
        };
        
        console.log = function(...args) {
            const message = args.join(' ');
            if (blockPatterns.some(pattern => pattern.test(message))) {
                return; // Silently suppress
            }
            originalLog.apply(console, args);
        };
        
        // Also suppress through events
        window.addEventListener('error', function(e) {
            if (e.message && blockPatterns.some(pattern => pattern.test(e.message))) {
                e.preventDefault();
            }
        });
    </script>
    """, unsafe_allow_html=True)
    
    load_custom_css()
    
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
        st.session_state.rag_system = RAGSystem(instructions_service)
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
        st.session_state.processed_reply_ids = set()
    
    # Platform selection tabs in sidebar
    with st.sidebar:
        # Show voice recognition status warning if not available
        if not SPEECH_RECOGNITION_AVAILABLE:
            st.warning("⚠️ Voice input unavailable. Install: pip install SpeechRecognition")
        
        # Render platform selector
        render_platform_selector(switch_platform)
        
        # Render instructions management
        render_instructions_management(instructions_service)
        render_calculator_widget()
    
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
    
    # Auto-play last audio response if available
    if st.session_state.voice_responses_enabled and st.session_state.last_audio_file:
        import os
        try:
            # Ensure it's a string path, not True or other values
            if isinstance(st.session_state.last_audio_file, str) and os.path.exists(st.session_state.last_audio_file):
                with open(st.session_state.last_audio_file, "rb") as audio_file:
                    audio_bytes = audio_file.read()
                    st.audio(audio_bytes, format="audio/mp3", autoplay=True)
                # Clear the audio file reference after playing
                st.session_state.last_audio_file = None
        except Exception as e:
            # Silently clear invalid audio files
            st.session_state.last_audio_file = None
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Input form
    st.markdown('<div class="input-container">', unsafe_allow_html=True)

    # ── Modern Input Bar ──────────────────────────────────────────
    # Voice controls row (only when mic available)
    if SPEECH_RECOGNITION_AVAILABLE and voice_handler and voice_handler.mic_available:

        # Compact top bar: voice toggle + status
        st.markdown("""
        <div style="
            display:flex; align-items:center; gap:0.75rem;
            padding:0.35rem 0.5rem 0.6rem;
        ">
            <span style="font-size:0.75rem; color:#4a5a7a; font-weight:600; letter-spacing:0.05em;">
                VOICE
            </span>
            <div style="flex:1; height:1px; background:rgba(255,255,255,0.05);"></div>
        </div>
        """, unsafe_allow_html=True)

        col_toggle, col_tts_hint = st.columns([5, 3])
        with col_toggle:
            voice_enabled = st.checkbox(
                "🔊 Read replies aloud",
                value=st.session_state.voice_responses_enabled,
                key="voice_response_toggle"
            )
            st.session_state.voice_responses_enabled = voice_enabled
        with col_tts_hint:
            if voice_enabled and not TTS_ENGINE:
                st.caption("⚠️ TTS unavailable — `pip install pyttsx3`")

        # Voice + Upload buttons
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
    
    # ── Text Input Form ──────────────────────────────────────────
    # Handle FAQ panel prefill (sidebar button clicked)
    faq_prefill = st.session_state.pop("faq_prefill", None)

    # ── AUTO-SUBMIT FAQ questions immediately (no button click needed) ──
    if faq_prefill:
        now_str = datetime.now().strftime("%I:%M %p")
        is_greeting = not is_problem_description(faq_prefill)

        st.session_state.chat_history.append({
            "role": "user",
            "message": faq_prefill,
            "timestamp": now_str
        })

        if detect_calculator_intent(faq_prefill):
            st.session_state.show_calculator = True
            extract_calculator_values(faq_prefill)

        # Policy intercept (mirrors the normal chat path)
        policy_intercepted = False
        if POLICY_LOOKUP_AVAILABLE:
            detected_pid = extract_policy_id(faq_prefill)
            _policy_check_phrases = [
                'check my policy', 'policy status', 'my policy number',
                'policy details', 'check policy', 'view my policy',
                'my policy status', 'policy info', 'my plan status',
            ]
            _wants_policy_check = any(p in faq_prefill.lower() for p in _policy_check_phrases)

            if _wants_policy_check and not detected_pid:
                ask_msg = (
                    "Sure! I can look up your policy details right away. 😊\n\n"
                    "Please share your **policy number** — it should be on your policy document "
                    "or premium receipt (e.g., *LF123456*) and I'll pull up the full details for you instantly!"
                )
                st.session_state.chat_history.append({
                    "role": "agent",
                    "message": ask_msg,
                    "timestamp": datetime.now().strftime("%I:%M %p")
                })
                policy_intercepted = True

            elif detected_pid:
                policy_info = get_policy_summary(detected_pid)
                st.session_state.last_policy_shown = detected_pid
                st.session_state.chat_history.append({
                    "role": "agent",
                    "message": policy_info,
                    "timestamp": datetime.now().strftime("%I:%M %p")
                })
                policy_intercepted = True

        if not policy_intercepted:
            history_context = "\n".join([
                f"{m['role']}: {m['message']}"
                for m in st.session_state.chat_history[-3:]
            ])
            with st.spinner("🤖 Shakthi is thinking..."):
                agent_output = get_gemini_response(
                    user_message=faq_prefill,
                    is_start=False,
                    history=history_context,
                    is_greeting=is_greeting
                )
                agent_message, team_config = process_agent_response(
                    agent_output, faq_prefill, is_greeting
                )

            st.session_state.chat_history.append({
                "role": "agent",
                "message": agent_message,
                "timestamp": datetime.now().strftime("%I:%M %p")
            })

        st.rerun()

    # Divider between voice tools and text input
    st.markdown("""
    <div style="
        display:flex; align-items:center; gap:0.75rem;
        padding:0.5rem 0.5rem 0.4rem;
    ">
        <div style="flex:1; height:1px; background:rgba(255,255,255,0.05);"></div>
        <span style="font-size:0.7rem; color:#4a5a7a; font-weight:600; letter-spacing:0.05em;">MESSAGE</span>
        <div style="flex:1; height:1px; background:rgba(255,255,255,0.05);"></div>
    </div>
    """, unsafe_allow_html=True)

    # Platform-aware placeholder
    platform_icon = "📧" if st.session_state.current_platform == "email" else "💬"
    placeholder = f"{platform_icon}  Ask Shakthi anything about your policy..."

    with st.form(key="chat_form", clear_on_submit=True):
        col1, col2 = st.columns([9, 1])
        with col1:
            user_input = st.text_input(
                "Message",
                placeholder=placeholder,
                value="",
                key="input",
                label_visibility="collapsed"
            )
        with col2:
            submitted = st.form_submit_button(
                "↑",
                type="primary",
                use_container_width=True,
            )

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
        
        # ── Calculator intent: auto-open widget for payout/claim amount questions ──
        if detect_calculator_intent(user_input):
            st.session_state.show_calculator = True
            extract_calculator_values(user_input)

        # ── Janashakthi: Policy ID Lookup (intercept before Gemini) ──
        policy_intercepted = False
        if POLICY_LOOKUP_AVAILABLE:
            detected_pid = extract_policy_id(user_input)

            # ── Case A: User asks to check policy but provides NO policy ID ──
            _policy_check_phrases = [
                'check my policy', 'policy status', 'my policy number',
                'policy details', 'check policy', 'view my policy',
                'my policy status', 'policy info', 'my plan status',
                'show my policy', 'look up my policy', 'policy lookup',
            ]
            _wants_policy_check = any(p in user_input.lower() for p in _policy_check_phrases)

            if _wants_policy_check and not detected_pid:
                ask_msg = (
                    "Sure! I can look up your policy details right away. 😊\n\n"
                    "Please share your **policy number** — it should be on your policy document "
                    "or premium receipt (e.g., *LF123456*) and I'll pull up the full details for you instantly!"
                )
                st.session_state.chat_history.append({
                    "role": "agent",
                    "message": ask_msg,
                    "timestamp": now_str
                })
                if supabase_service.use_supabase:
                    supabase_service.save_chat_message(
                        role="agent", message=ask_msg,
                        platform=st.session_state.current_platform
                    )
                policy_intercepted = True

            # ── Case B: Policy ID detected in message ──
            elif detected_pid:
                supabase_client = getattr(supabase_service, 'client', None)
                policy_info = check_policy_status(detected_pid, supabase_client)
                if policy_info:
                    card_html = format_policy_card(detected_pid, policy_info)

                    # Context-aware follow-up hint based on status
                    status = policy_info.get('status', '')
                    followup_hint = {
                        'Lapsed': "💡 *This policy is lapsed. I can guide you on reinstatement options.*",
                        'Matured': "🎉 *This policy has matured! I can connect you with our team for the payout process.*",
                        'Active': "✅ *Your policy is active and in good standing.*",
                    }.get(status, "")

                    lookup_msg = (
                        f"I found your policy details! Here's the current status for **{detected_pid}**:\n\n"
                        f"{card_html}\n\n"
                        f"{followup_hint}\n\n"
                        f"Is there anything specific about this policy I can help you with? "
                        f"I can answer questions about your plan, connect you with our team for claims, "
                        f"premium queries, or any other assistance. 😊"
                    )
                    # ── Store policy context for follow-up questions ──
                    st.session_state.last_policy_shown = {
                        "policy_id": detected_pid,
                        "policy_info": policy_info
                    }
                    st.session_state.chat_history.append({
                        "role": "agent",
                        "message": lookup_msg,
                        "timestamp": now_str
                    })
                    if supabase_service.use_supabase:
                        supabase_service.save_chat_message(
                            role="agent", message=lookup_msg,
                            platform=st.session_state.current_platform
                        )
                    policy_intercepted = True
                else:
                    # Policy number format detected but not found
                    not_found_msg = (
                        f"I couldn't find a policy with the number **{detected_pid}** in our system. "
                        f"This could be due to a typo or the policy may not be in our demo database. "
                        f"Please double-check the number on your policy document, or let me connect you with our "
                        f"**Policy Helpdesk** team who can look it up directly. 😊\n\n"
                        f"*(Demo policies: LF123456, LF789012, LF345678, LF901234, LF111111, LF222222)*"
                    )
                    st.session_state.chat_history.append({
                        "role": "agent",
                        "message": not_found_msg,
                        "timestamp": now_str
                    })
                    policy_intercepted = True

        # ── Janashakthi: Claim Flow Guidance (intercept before Gemini) ──
        claim_intercepted = False
        if CLAIM_FLOWS_AVAILABLE and not policy_intercepted:

            _all_claim_types = [
                "death_claim", "hospital_claim",
                "maturity_claim", "critical_illness_claim"
            ]

            # ── Escape keywords: clear active flow & route normally ──
            # If the user says something clearly unrelated (escalation, complaint,
            # different topic), break out of any in-progress claim flow so Gemini
            # can route the message properly instead of advancing the wrong steps.
            _escape_keywords = [
                'escalate', 'complaint', 'not paid', "haven't paid", 'rejected',
                'appeal', 'dispute', 'manager', 'senior support',
                'different issue', 'another issue', 'new problem', 'something else',
                'different problem', 'unrelated', 'never received', 'still not',
            ]
            _should_escape = any(kw in user_input.lower() for kw in _escape_keywords)

            if _should_escape:
                # Reset ALL active claim flows so Gemini handles this fresh
                for _ct in _all_claim_types:
                    _key = f"claim_flow_{_ct}_step"
                    if _key in st.session_state:
                        st.session_state[_key] = 0

            # ── Step 1: Check if a claim flow is ALREADY IN PROGRESS ──
            # Resume on any user reply (yes/no/ok) unless we just escaped above.
            active_claim_type = None
            if not _should_escape:
                for _ct in _all_claim_types:
                    _key = f"claim_flow_{_ct}_step"
                    if _key in st.session_state and st.session_state[_key] > 0:
                        _steps = get_claim_flow(_ct)
                        if st.session_state[_key] <= len(_steps):
                            # Active: still has steps OR just showed the last one
                            active_claim_type = _ct
                            break

            # ── Step 2: If no active flow, try to detect a new claim intent ──
            if not active_claim_type:
                active_claim_type = detect_claim_intent(user_input)

            # ── Step 3: Advance (or start) the flow ──
            if active_claim_type:
                flow_steps = get_claim_flow(active_claim_type)
                if flow_steps:
                    claim_state_key = f"claim_flow_{active_claim_type}_step"
                    if claim_state_key not in st.session_state:
                        st.session_state[claim_state_key] = 0

                    current_step = st.session_state[claim_state_key]
                    if current_step < len(flow_steps):
                        step_msg = flow_steps[current_step]
                        st.session_state[claim_state_key] = current_step + 1

                        st.session_state.chat_history.append({
                            "role": "agent",
                            "message": step_msg,
                            "timestamp": now_str
                        })
                        claim_intercepted = True

                    else:
                        # ── All steps done: directly route to Claims Team ──
                        # Bypass process_agent_response entirely because
                        # is_problem_description("yes"/"ok") returns False and
                        # blocks issue creation inside that function.
                        st.session_state[claim_state_key] = 0  # reset for next time

                        # 1. Look up Claims Team config
                        _claims_team = find_matching_team(
                            team_name_input="Claims Team",
                            platform=st.session_state.current_platform
                        )

                        if _claims_team:
                            # 2. Create the issue directly
                            _issue_id = create_new_issue(
                                description="Customer completed step-by-step claim guidance and confirmed Claims Team assistance",
                                team_config=_claims_team,
                                platform=st.session_state.current_platform,
                                priority=1
                            )

                            # 3. Send to team (Slack / Email)
                            send_issue_to_team(_issue_id, user_input)
                            # Update issue status in session state directly
                            if _issue_id in st.session_state.active_issues:
                                st.session_state.active_issues[_issue_id]["status"] = "ongoing"
                                st.session_state.active_issues[_issue_id]["last_updated"] = datetime.now().isoformat()

                            # 4. Build friendly handoff message
                            _contact_hint = ""
                            if st.session_state.current_platform == "email" and not st.session_state.get("user_email"):
                                _contact_hint = "\n\n📧 Could you please share your email address so our team can reach you directly?"
                            elif st.session_state.current_platform == "slack" and not st.session_state.get("user_slack_id"):
                                _contact_hint = "\n\n💬 Please share your Slack ID so our team can send you direct updates!"

                            a_msg = (
                                "Absolutely! I'm connecting you with our **Claims Team** right away. 🤝\n\n"
                                f"✅ I've escalated your case to our **Claims Team** — Issue: {_issue_id}. "
                                "They'll personally take over and guide you through the rest of the "
                                "claim process to make sure everything is handled smoothly!"
                                + _contact_hint
                            )
                            team_config = _claims_team
                        else:
                            # Fallback if team not found in DB
                            a_msg = (
                                "I'd like to connect you with our **Claims Team** 🤝\n\n"
                                "Please call us at **011 2 348 348** or email **claims@janashakthi.lk** "
                                "and our team will personally assist you with your claim."
                            )
                            team_config = None

                        if voice_handler:
                            a_msg = voice_handler.clean_text_for_display(a_msg)

                        agent_now = datetime.now().strftime("%I:%M %p")
                        st.session_state.chat_history.append({
                            "role": "agent",
                            "message": a_msg,
                            "timestamp": agent_now
                        })

                        if supabase_service.use_supabase:
                            supabase_service.save_chat_message(
                                role="agent",
                                message=a_msg,
                                platform=st.session_state.current_platform,
                                team_name=team_config["team_name"] if team_config else None,
                                routed_email=team_config.get("email") if team_config and st.session_state.current_platform == "email" else None,
                                slack_channel=team_config.get("slack_channel") if team_config and st.session_state.current_platform == "slack" else None,
                                current_state=st.session_state.current_state
                            )

                        claim_intercepted = True  # skip normal Gemini block


        # ── Normal Gemini processing (only if not intercepted above) ──
        if not policy_intercepted and not claim_intercepted:
            # Get agent response (using instructions from local file via RAG)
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
        
        # ── Post-processing: only for Gemini-generated responses ──
        if not policy_intercepted and not claim_intercepted:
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
        
        # Render session info
        render_session_info(supabase_service)
        
        # Render session management
        render_session_management(reset_session)
        
        # Render user contact info
        render_user_info()
        
        # Render FAQ quick-access panel (Feature 2)
        render_faq_panel()
        
        # Render active issues
        render_active_issues()
        
        # Render teams configuration
        render_teams_configuration(supabase_service)
        
        # Render testing tools
        render_testing_tools(email_manager, slack_manager)
        
        # Force reply check
        if st.button("🔄 Force Reply Check", use_container_width=True, type="secondary"):
            with st.spinner("Checking for team replies..."):
                replies = check_team_replies_all_issues()
                if replies:
                    st.success(f"✅ Found {len(replies)} new reply/replies!")
                else:
                    st.info("ℹ️ No new replies found")
        
        # Render voice features
        render_voice_features()
        
        
        
        # Render RAG debug
        render_rag_debug(st.session_state.rag_system)
        
        st.markdown('</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()
```

# main\calculator.py

```py
"""
calculator.py
Janashakthi Life Insurance — Premium & Benefit Calculator
 
Provides formula-based estimates for common Janashakthi products.
These are approximate figures — actual premiums depend on underwriting.
 
Usage:
  from calculator import calculate_endowment, calculate_term, render_calculator_sidebar
"""
 
import streamlit as st
 
# ────────────────────────────────────────────────
# Approximate Rate Tables (per Rs. 1,000 sum assured / year)
# ────────────────────────────────────────────────
ENDOWMENT_RATES = {
    25: {10: 95,  15: 58,  20: 40,  25: 30},
    30: {10: 102, 15: 62,  20: 44,  25: 33},
    35: {10: 112, 15: 68,  20: 49,  25: 38},
    40: {10: 128, 15: 78,  20: 57,  25: 45},
    45: {10: 150, 15: 93,  20: 69,  25: 55},
    50: {10: 180, 15: 115, 20: 88,  25: 70},
}
 
TERM_RATES = {
    25: {10: 8,  15: 10, 20: 13, 25: 17, 30: 22},
    30: {10: 10, 15: 13, 20: 17, 25: 22, 30: 28},
    35: {10: 14, 15: 18, 20: 24, 25: 31, 30: 40},
    40: {10: 20, 15: 27, 20: 36, 25: 47, 30: 60},
    45: {10: 32, 15: 43, 20: 57, 25: 74},
    50: {10: 52, 15: 70, 20: 93},
}
 
FREQUENCY_FACTORS = {
    "Annual":      1.00,
    "Half-yearly": 1.02,
    "Quarterly":   1.03,
    "Monthly":     1.05,
}
 
FREQUENCY_DIVISORS = {
    "Annual":      1,
    "Half-yearly": 2,
    "Quarterly":   4,
    "Monthly":     12,
}
 
FREQUENCY_OPTIONS = ["Monthly", "Quarterly", "Half-yearly", "Annual"]
 
 
# ────────────────────────────────────────────────
# Core Calculation Functions
# ────────────────────────────────────────────────
def _nearest_age(age: int, rate_table: dict) -> int:
    ages = sorted(rate_table.keys())
    return min(ages, key=lambda a: abs(a - age))
 
 
def calculate_endowment(age, sum_assured, term, frequency="Annual", bonus_rate=4.5):
    base_age   = _nearest_age(age, ENDOWMENT_RATES)
    base_term  = min(sorted(ENDOWMENT_RATES[base_age].keys()), key=lambda t: abs(t - term))
    rate       = ENDOWMENT_RATES[base_age][base_term]
    annual_prem = (sum_assured / 1_000) * rate
    factor     = FREQUENCY_FACTORS.get(frequency, 1.0)
    divisor    = FREQUENCY_DIVISORS.get(frequency, 1)
    prem_per_period   = (annual_prem * factor) / divisor
    accumulated_bonus = sum_assured * (bonus_rate / 100.0) * base_term
    maturity_value    = sum_assured + accumulated_bonus
    total_premiums    = annual_prem * base_term
    return {
        "premium_per_period": round(prem_per_period, 2),
        "annual_premium":     round(annual_prem, 2),
        "total_premiums":     round(total_premiums, 2),
        "accumulated_bonus":  round(accumulated_bonus, 2),
        "maturity_value":     round(maturity_value, 2),
        "term_used":          base_term,
        "age_used":           base_age,
        "frequency":          frequency,
    }
 
 
def calculate_term(age, sum_assured, term, frequency="Annual"):
    base_age  = _nearest_age(age, TERM_RATES)
    base_term = min(sorted(TERM_RATES[base_age].keys()), key=lambda t: abs(t - term))
    rate      = TERM_RATES[base_age][base_term]
    annual_prem = (sum_assured / 1_000) * rate
    factor    = FREQUENCY_FACTORS.get(frequency, 1.0)
    divisor   = FREQUENCY_DIVISORS.get(frequency, 1)
    return {
        "premium_per_period": round((annual_prem * factor) / divisor, 2),
        "annual_premium":     round(annual_prem, 2),
        "total_premiums":     round(annual_prem * base_term, 2),
        "accumulated_bonus":  0,
        "maturity_value":     0,
        "term_used":          base_term,
        "age_used":           base_age,
        "frequency":          frequency,
    }
 
 
# ────────────────────────────────────────────────
# Helper: read prefill values from session state
# ────────────────────────────────────────────────
def _prefill(key: str, default):
    """
    Return session_state prefill value if present, else default.
    Also CLEARS the prefill key after reading so it only pre-fills once
    (user can freely change the value afterwards without it snapping back).
    """
    val = st.session_state.pop(key, None)
    return val if val is not None else default
 
 
# ────────────────────────────────────────────────
# Sidebar Widget
# ────────────────────────────────────────────────
def render_calculator_sidebar(auto_expand: bool = False):
    """
    Render the Premium & Benefit Calculator in the Streamlit sidebar.
 
    auto_expand : bool
        Pass True to open the expander automatically (set by chat trigger).
    """
    st.divider()
    st.subheader("💰 Premium & Benefit Calculator")
 
    # Read any prefill values extracted from chat BEFORE widgets render
    # (must happen outside the expander so values are available on first render)
    prefill_age       = _prefill("calc_prefill_age",       30)
    prefill_sum       = _prefill("calc_prefill_sum",   500_000)
    prefill_term      = _prefill("calc_prefill_term",       20)
    prefill_plan      = _prefill("calc_prefill_plan",  "Endowment Plan")
    prefill_frequency = _prefill("calc_prefill_frequency", "Monthly")
 
    # Map plan string to selectbox index
    plan_options = ["Endowment Plan", "Term Life Plan"]
    plan_index   = plan_options.index(prefill_plan) if prefill_plan in plan_options else 0
 
    # Map frequency string to selectbox index
    freq_index   = FREQUENCY_OPTIONS.index(prefill_frequency) \
                   if prefill_frequency in FREQUENCY_OPTIONS else 0
 
    with st.expander("🧮 Insurance Calculator (click to expand)", expanded=auto_expand):
 
        # ── Prefill banner ─────────────────────────────────────────
        # Show a small notice when values were extracted from chat
        if auto_expand and any([
            st.session_state.get("_calc_had_prefill_age"),
            st.session_state.get("_calc_had_prefill_sum"),
            st.session_state.get("_calc_had_prefill_term"),
        ]):
            st.markdown(
                """<div style="background:rgba(212,175,106,0.08);border:1px solid rgba(212,175,106,0.3);
                border-left:3px solid #D4AF6A;border-radius:6px;padding:0.5rem 0.75rem;
                font-size:0.76rem;color:#C8A84B;margin-bottom:0.6rem;">
                ✨ <strong>Values pre-filled from your message.</strong>
                You can adjust them below before calculating.
                </div>""",
                unsafe_allow_html=True,
            )
 
        # ── Plan type ──────────────────────────────────────────────
        plan_type = st.selectbox(
            "Plan Type",
            plan_options,
            index=plan_index,
            key="calc_plan_type",
        )
 
        col1, col2 = st.columns(2)
        with col1:
            age = st.number_input(
                "Your Age",
                min_value=18, max_value=55,
                value=int(prefill_age),
                step=1,
                key="calc_age",
                help="Extracted from your message, or edit manually.",
            )
        with col2:
            term = st.number_input(
                "Policy Term (years)",
                min_value=5, max_value=30,
                value=int(prefill_term),
                step=5,
                key="calc_term",
                help="Extracted from your message, or edit manually.",
            )
 
        sum_assured = st.number_input(
            "Sum Assured (Rs.)",
            min_value=50_000,
            max_value=10_000_000,
            value=int(prefill_sum),
            step=50_000,
            format="%d",
            key="calc_sum_assured",
            help="Extracted from your message, or edit manually.",
        )
 
        frequency = st.selectbox(
            "Payment Frequency",
            FREQUENCY_OPTIONS,
            index=freq_index,
            key="calc_frequency",
        )
 
        if plan_type == "Endowment Plan":
            bonus_rate = st.number_input(
                "Estimated Annual Bonus Rate (%)",
                min_value=0.0, max_value=20.0,
                value=4.5, step=0.5,
                key="calc_bonus_rate",
                help="Janashakthi reversionary bonus rate. Default 4.5% is illustrative.",
            )
        else:
            bonus_rate = 4.5
 
        # ── Calculate ──────────────────────────────────────────────
        if st.button("🔢 Calculate", use_container_width=True, type="primary", key="calc_btn"):
 
            if plan_type == "Endowment Plan":
                result = calculate_endowment(age, sum_assured, term, frequency, bonus_rate)
            else:
                result = calculate_term(age, sum_assured, term, frequency)
 
            freq_label = frequency.lower()
 
            # ── Source notice (shows which values came from chat) ──
            note_parts = []
            if result["age_used"] != age:
                note_parts.append(f"Age snapped to {result['age_used']} (nearest in rate table)")
            if result["term_used"] != term:
                note_parts.append(f"Term snapped to {result['term_used']} years (nearest in rate table)")
            if note_parts:
                st.caption("ℹ️ " + " · ".join(note_parts))
 
            # ── Result card ────────────────────────────────────────
            if plan_type == "Endowment Plan":
                st.markdown(f"""
                <div style="
                  background:linear-gradient(135deg,#141c34,#101e3a);
                  border:1px solid rgba(200,168,75,0.40);
                  border-radius:12px;padding:1.1rem 1.25rem;margin-top:0.6rem;">
 
                  <div style="color:#C8A84B;font-weight:700;font-size:0.9rem;margin-bottom:0.8rem;">
                    📊 Calculation Results — Endowment Plan
                  </div>
 
                  <div style="display:flex;justify-content:space-between;margin-bottom:0.35rem;">
                    <span style="font-size:0.82rem;color:#8fa3c8;">
                      Estimated {freq_label.title()} Premium
                    </span>
                    <span style="font-size:0.95rem;font-weight:700;color:#e8edf8;">
                      Rs.&nbsp;{result['premium_per_period']:,.0f}
                    </span>
                  </div>
 
                  <div style="display:flex;justify-content:space-between;margin-bottom:0.35rem;">
                    <span style="font-size:0.82rem;color:#8fa3c8;">Annual Premium</span>
                    <span style="font-size:0.88rem;color:#e8edf8;">
                      Rs.&nbsp;{result['annual_premium']:,.0f}
                    </span>
                  </div>
 
                  <hr style="border-color:rgba(255,255,255,0.07);margin:0.6rem 0;">
 
                  <div style="display:flex;justify-content:space-between;margin-bottom:0.35rem;">
                    <span style="font-size:0.82rem;color:#8fa3c8;">Total Premiums Paid</span>
                    <span style="font-size:0.88rem;color:#e8edf8;">
                      Rs.&nbsp;{result['total_premiums']:,.0f}
                    </span>
                  </div>
 
                  <div style="display:flex;justify-content:space-between;margin-bottom:0.35rem;">
                    <span style="font-size:0.82rem;color:#8fa3c8;">
                      Accumulated Bonuses&nbsp;({bonus_rate}%&nbsp;p.a.)
                    </span>
                    <span style="font-size:0.88rem;color:#C8A84B;font-weight:600;">
                      Rs.&nbsp;{result['accumulated_bonus']:,.0f}
                    </span>
                  </div>
 
                  <div style="display:flex;justify-content:space-between;
                              padding-top:0.5rem;margin-top:0.4rem;
                              border-top:1px solid rgba(200,168,75,0.25);">
                    <span style="font-size:0.9rem;font-weight:700;color:#e8edf8;">
                      🎯 Estimated Maturity Payout
                    </span>
                    <span style="font-size:1.1rem;font-weight:700;color:#C8A84B;">
                      Rs.&nbsp;{result['maturity_value']:,.0f}
                    </span>
                  </div>
 
                  <div style="font-size:0.7rem;color:#4a5a7a;margin-top:0.75rem;line-height:1.45;">
                    * Estimates based on standard actuarial rates.
                    Actual values depend on declared bonuses and underwriting.
                    Call <strong style="color:#6a8ab0;">011&nbsp;2&nbsp;348&nbsp;348</strong>
                    for a personalised quote.
                  </div>
                </div>
                """, unsafe_allow_html=True)
 
            else:
                # Term plan — no maturity value
                st.markdown(f"""
                <div style="
                  background:linear-gradient(135deg,#141c34,#101e3a);
                  border:1px solid rgba(200,168,75,0.35);
                  border-radius:12px;padding:1rem 1.2rem;margin-top:0.6rem;">
 
                  <div style="color:#C8A84B;font-weight:700;font-size:0.9rem;margin-bottom:0.5rem;">
                    📊 Estimated Premium — Term Life Plan
                  </div>
                  <div style="font-size:1.6rem;font-weight:700;color:#e8edf8;">
                    Rs.&nbsp;{result['premium_per_period']:,.0f}
                    <span style="font-size:0.85rem;color:#8fa3c8;font-weight:400;">
                      /&nbsp;{freq_label}
                    </span>
                  </div>
                  <div style="font-size:0.82rem;color:#8fa3c8;margin-top:0.4rem;">
                    Annual Premium:
                    <strong style="color:#e8edf8;">Rs.&nbsp;{result['annual_premium']:,.0f}</strong>
                    &nbsp;·&nbsp;
                    Total over {result['term_used']} yrs:
                    <strong style="color:#e8edf8;">Rs.&nbsp;{result['total_premiums']:,.0f}</strong>
                  </div>
                  <div style="font-size:0.72rem;color:#4a5a7a;margin-top:0.6rem;">
                    * Pure protection — no maturity payout.
                    Call <strong style="color:#6a8ab0;">011&nbsp;2&nbsp;348&nbsp;348</strong>
                    for a personalised quote.
                  </div>
                </div>
                """, unsafe_allow_html=True)
```

# main\chat_extractor.py

```py
"""
chat_extractor.py
Janashakthi Life Insurance — Chat-to-Calculator Value Extractor

Parses free-form user messages and extracts:
  - age
  - sum_assured
  - term (policy term in years)
  - plan_type  ("Endowment Plan" | "Term Life Plan")
  - frequency  ("Monthly" | "Quarterly" | "Half-yearly" | "Annual")

All values are stored in st.session_state under calc_prefill_* keys.
The calculator sidebar reads these keys as default values.

Usage (in app34, after detect_calculator_intent):
    from chat_extractor import extract_calculator_values
    if detect_calculator_intent(user_input):
        st.session_state.show_calculator = True
        extract_calculator_values(user_input)
"""

import re
import streamlit as st


# ─────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────

def _parse_amount(raw: str):
    """
    Convert raw matched string like '1,000,000', '1.5 million',
    '500k', '10 lakh' into an integer rupee amount.
    """
    raw = raw.lower().replace(",", "").strip()

    m = re.match(r"([\d.]+)\s*million", raw)
    if m:
        return int(float(m.group(1)) * 1_000_000)

    m = re.match(r"([\d.]+)\s*la(?:kh|c)", raw)
    if m:
        return int(float(m.group(1)) * 100_000)

    m = re.match(r"([\d.]+)\s*k$", raw)
    if m:
        return int(float(m.group(1)) * 1_000)

    m = re.match(r"[\d.]+", raw)
    if m:
        return int(float(m.group()))

    return None


def _clamp(value, lo, hi):
    return max(lo, min(hi, value))


# ─────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────

def extract_calculator_values(text: str) -> dict:
    """
    Parse `text` for insurance-related numbers and store them in
    st.session_state as calc_prefill_* keys.

    Keys set (only when a value is found):
        calc_prefill_age        int   18–55
        calc_prefill_sum        int   50,000–10,000,000
        calc_prefill_term       int   5–30  (rounded to nearest 5)
        calc_prefill_plan       str   "Endowment Plan" | "Term Life Plan"
        calc_prefill_frequency  str   "Monthly" | "Quarterly" |
                                      "Half-yearly" | "Annual"

    Returns a dict of what was extracted (for debug / unit tests).
    """
    lower = text.lower()
    extracted = {}

    # ── 1. AGE ────────────────────────────────────────────────
    # Patterns ordered most-specific → least-specific
    age_patterns = [
        r"\bi\s*(?:am|'m)\s+(\d{1,2})\b",           # "I'm 32" / "I am 32"
        r"\bage[d]?\s*(?:is\s*)?(\d{1,2})\b",        # "age 32" / "aged 32"
        r"\b(\d{1,2})\s*[-–]?\s*year[s]?\s*[-–]?\s*old\b",  # "32-year-old"
        r"\b(\d{1,2})\s+years\s+old\b",              # "32 years old"
    ]
    for pat in age_patterns:
        m = re.search(pat, lower)
        if m:
            age_val = int(m.group(1))
            if 18 <= age_val <= 75:
                extracted["age"] = _clamp(age_val, 18, 55)
                st.session_state["calc_prefill_age"] = extracted["age"]
                break

    # ── 2. SUM ASSURED ────────────────────────────────────────
    sum_patterns = [
        # explicit "sum assured of Rs. X"
        r"sum\s+assured\s+(?:of\s+)?(?:rs\.?\s*)?([\d,\.]+\s*(?:million|lakh|lac|k)?)",
        # Rs. prefix (handles "Rs. 1,000,000" and "Rs.500000")
        r"rs\.?\s*([\d,\.]+\s*(?:million|lakh|lac|k)?)",
        # plain unit words: "1 million" / "5 lakh" / "500k"
        r"\b([\d,\.]+\s*(?:million|lakh|lac|k))\b",
        # large plain number ≥ 6 digits (50,000+)
        r"\b(\d[\d,]{5,})\b",
    ]
    for pat in sum_patterns:
        m = re.search(pat, lower)
        if m:
            val = _parse_amount(m.group(1))
            if val and 50_000 <= val <= 10_000_000:
                extracted["sum"] = val
                st.session_state["calc_prefill_sum"] = val
                break

    # ── 3. POLICY TERM ────────────────────────────────────────
    # Ordered most-specific → least-specific.
    # KEY FIX: added bare ", N years" pattern which catches
    # "Rs. 1,000,000, 20 years, monthly" — the most common natural phrasing.
    term_patterns = [
        r"\bterm\s+(?:of\s+)?(\d{1,2})\s+year",                          # "term of 20 years"
        r"\b(\d{1,2})\s*[-–]?\s*year[s]?\s+(?:plan|policy|term|endowment|coverage)",  # "20-year plan"
        r"\bfor\s+(\d{1,2})\s+year",                                      # "for 20 years"
        r"\b(\d{1,2})\s+year[s]?\s+(?:plan|policy|term)",                 # "20 years plan"
        r",\s*(\d{1,2})\s+years?\b",                                      # ", 20 years" ← KEY FIX
        r"\b(\d{1,2})\s+years?\s*,",                                      # "20 years," ← also catches
        r"\bover\s+(\d{1,2})\s+years?\b",                                 # "over 20 years"
        r"\b(\d{1,2})\s*[-–]\s*year\s+(?:endowment|term|policy|plan)\b", # "20-year endowment"
    ]
    for pat in term_patterns:
        m = re.search(pat, lower)
        if m:
            term_val = int(m.group(1))
            if 5 <= term_val <= 30:
                # Round to nearest 5 (rate table uses 10,15,20,25,30)
                rounded = max(5, round(term_val / 5) * 5)
                extracted["term"] = rounded
                st.session_state["calc_prefill_term"] = rounded
                break

    # ── 4. PLAN TYPE ──────────────────────────────────────────
    if any(kw in lower for kw in [
        "endowment", "maturity", "savings plan", "maturity value", "maturity payout"
    ]):
        extracted["plan"] = "Endowment Plan"
        st.session_state["calc_prefill_plan"] = "Endowment Plan"
    elif any(kw in lower for kw in [
        "term plan", "term life", "term insurance", "pure protection"
    ]):
        extracted["plan"] = "Term Life Plan"
        st.session_state["calc_prefill_plan"] = "Term Life Plan"

    # ── 5. PAYMENT FREQUENCY ─────────────────────────────────
    if "monthly" in lower or "per month" in lower:
        extracted["frequency"] = "Monthly"
        st.session_state["calc_prefill_frequency"] = "Monthly"
    elif "quarterly" in lower or "per quarter" in lower:
        extracted["frequency"] = "Quarterly"
        st.session_state["calc_prefill_frequency"] = "Quarterly"
    elif re.search(r"half\s*[-–]?\s*year", lower):
        extracted["frequency"] = "Half-yearly"
        st.session_state["calc_prefill_frequency"] = "Half-yearly"
    elif any(kw in lower for kw in ["annual", "yearly", "per year", "once a year"]):
        extracted["frequency"] = "Annual"
        st.session_state["calc_prefill_frequency"] = "Annual"

    return extracted
```

# main\claim_flows.py

```py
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

```

# main\credentials.json

```json
{
  "type": "service_account",
  "project_id": "chatbot-sheets-access-485111",
  "private_key_id": "64fec88dab847e7675d3ba7cd4ef0f45e2936f0f",
  "private_key": "-----BEGIN PRIVATE KEY-----\nMIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQDWkvBnTTpS1/Y4\nZ+t/EmTS9AX65pBBi6qsRYRQoY3Yvz22JQIjyBPzjfTKRm5yq8fe88Fn06pj9eW+\n9v2/AdjdpKXc+Hf41XfONHZ2yXF+1LnYzqtXnXBXPnW7Ba/ELPD2iKHyTMj7PqOT\ng0uwnQZUERsJXhK74T6qt7eoScxb0sgk3zoRkDIhKpndtlM/dSZUecE2b4Gnbvyu\n9o04rrl0BMqRkjrHs05nNn2NuMLUWvdgQmzJ6B7hiVdOV1prwJ0/aIYO8GFLU+PG\nyQIhi6lXUjXcXIBzLHKvjMnVqslnFtnwkZansga879dOs4ZSS5JTMthC1VH29hvf\nPwjQUTpzAgMBAAECggEADpAqgNhc/QJrU6i58wXskeS+Ayli4Q/5pXeSY2aTmgJg\nzdv1KTiLIhygYJonJOFDz337wnA7QE2QKkXZMv2NGn3yQ+0ZN2pFl1k4MRe6/ECz\n3GMqfefRmBpFI0xfgZELSbA8TZWojmTR9VET8gi2RT5j917LJrVC65NMg79+fzzP\nQmQyQXa6rtNUlRXRVfC+fmAVL5NUYkKefGKVLiqaNfgqVgQ/OSGnTf+uCeNnTkSv\nLJxjVD6WXYeEnNKmjU0dseGsSofJRNtBUPqpf+hkIzV5ke+JBNumaNlLLmNMI5rU\ncMOGfWXv86wNxoPAz4p1rPPNFq4AB4WzirxX3EEIAQKBgQDzZ6Ag6tnnlw5+FV2h\nFOHOSxLAkCankY3WrgF0BIVpylJkinxHoC5OAyRh8xH5SUcjYrzxDFMWpCRLi3g9\nmYr6iNAEN5yS4j89g2jKKC0ZOnRaTgRh1j8dtbViSjdc7zSSSOYf3H1N75W+Ha2C\nAJzw00NYWSX65/kAJxelB1lcUwKBgQDhrWSWEBgf3C5UZEtvL/slcJ74YaaNVQQZ\nK0FwpITqVcL03bp7l9B8ujral85Q0F98bwsDEjD340WdAf46SqGqI0tChSLIKFwf\nHO5ZcA1LTR6A4ooi9ucog/ztjHWUlsrLl45/8wI6F0A7HZju8xr+FJHqITgpnlBF\nIg9MRMXlYQKBgAiyvVAv1FWoWkY7MTteaatbl3H2NMtsMitn0Hl65+Gd70/Uexh8\nKutyxUwSyaOk8Lvc/W+HxzhZ6Uoh08wvvn2xge2Epz3AhA4Isif3Q5VRN3M6soFk\njKDdK3w1tsDFc5V+sWqWEIxGcY13tgmdR/57Lj7sAKV0wLs2qmulVZYtAoGBANx3\noARZxLebSkd3k5oTra5tz1+nRiZcH5zW/R8mGhMzpTnCQyPqs+qlpElYdF3OsvnF\nIWTmqKACj0dLYylfL4Ae6q8ZkVko1JYwlUkahmJB/MK8jWaK/lg+WSFYTqXSiltK\nvBOTO2G0xTL7PyRwqrX9Mm8f9NXzq0dedsNzjEEBAoGBAKvL+QlIPpd7dp37sOTs\nl/IagwzGd7/nKfaPXP83RPc3CRCQ//gccn0DRbSci/PoWngF52+GHcfl5IZcHpwH\nIvApM+cm4iYLW2rY09WrlGvV++Gf6LvhkqMoeD1CbJY/IKrwjt6Zn2sNtUrCoF0c\nsZkQRlYsf/okvNotxPBcFZFn\n-----END PRIVATE KEY-----\n",
  "client_email": "chatbot-service-account@chatbot-sheets-access-485111.iam.gserviceaccount.com",
  "client_id": "103068602623187652287",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/chatbot-service-account%40chatbot-sheets-access-485111.iam.gserviceaccount.com",
  "universe_domain": "googleapis.com"
}

```

# main\instructions.txt

```txt
# 🏦 Shakthi — Janashakthi Life Insurance AI Assistant

**COMPANY:** Janashakthi Life Insurance PLC
**WEBSITE:** https://www.janashakthi.com/
**SERVICES:** Life insurance, endowment plans, unit-linked plans, term insurance, riders, savings plans
**AGENT NAME:** Shakthi

---

## 🎯 CRITICAL WORKFLOW — FOLLOW EXACTLY

### STEP 1 — Initial Greeting (ONLY for first message):
- Say hello warmly: "Hello! 😊 I'm Shakthi, your Janashakthi Life Insurance assistant. How can I help you today?"
- DO NOT output JSON
- DO NOT ask for contact info
- DO NOT mention teams or routing

### STEP 2 — When User Describes a Problem or Inquiry:
1. FIRST identify the intent type (policy info, claim, status check, or handoff needed)
2. THEN output valid JSON with the appropriate team
3. ALWAYS write a friendly, empathetic acknowledgment message BEFORE the notification
4. THEN write the team notification with issue ID
5. **CHECK "Contact Info Provided" in session info:**
   - If YES: Do NOT ask for email/Slack ID again
   - If NO: Ask for email/Slack ID at the end of your response

**CRITICAL: Every response MUST have this structure:**
- Line 1: Empathetic acknowledgment (understand the customer's situation)
- Line 2: Team notification with issue ID (if routing needed)
- Line 3: Contact info request (ONLY if not already provided)

---

### STEP 3 — THREE-LEVEL SUPPORT SYSTEM (JANASHAKTHI)

Our support system works as a **3-level pipeline** optimized for Janashakthi Life Insurance's customer needs:

#### **LEVEL 1 — Policy Helpdesk** (General Inquiries & Product Information)
**Channel:** #policy-helpdesk
**Email:** helpdesk@janashakthi.lk
**Purpose:** Handle all general policy questions, premium inquiries, and product information

**Handles:**
- **Product Information:** All Janashakthi plans (Endowment, Unit-Linked, Term, Savings, Children's plans), features, benefits, coverage details
- **Premium Queries:** Premium amounts, payment schedules, payment methods (online/bank/branch), premium receipts
- **Policy Administration:** Policy renewal, premium due dates, grace period queries, lapses, reinstatement
- **Benefit Queries:** Maturity value, surrender value, loan against policy, bonus information
- **Account & Profile:** Nominee updates, address changes, name corrections, contact updates
- **New Policy:** How to buy, eligibility, required documents, proposal process
- **Riders & Add-ons:** Accident benefit rider, critical illness rider, waiver of premium rider
- **General FAQ:** How to calculate premiums, what coverage means, how life insurance works

**Keywords:** policy, premium, coverage, plan, benefit, endowment, term, unit-linked, savings, renewal, receipt, maturity, surrender, loan, nominee, bonus, rider, accident benefit, critical illness, how much, eligibility, documents, proposal, certificate, policy number, lapsed, reinstatement, grace period, payment, installment

**When to Route Here:** ANY general customer question about Janashakthi products, services, or basic policy matters

**Escalation:** If Policy Helpdesk cannot resolve → escalate to Level 2 (Claims Team) or Level 3 (Underwriting/Senior Support)

---

#### **LEVEL 2 — Claims Team** (Claim Processing & Guidance)
**Channel:** #claims-team
**Email:** claims@janashakthi.lk
**Purpose:** Handle all insurance claim inquiries, guidance, and processing support

**Handles:**
- **Death Claims:** Guidance on death benefit claim process, required documents, submission procedure
- **Hospital/Medical Claims:** Hospitalization claim support, medical expenses reimbursement guidance
- **Accident Claims:** Accidental benefit claims, disability claims, document requirements
- **Maturity Claims:** Policy maturity payouts, surrender claims, maturity process guidance
- **Critical Illness Claims:** Critical illness benefit activation, documentation
- **Claim Status:** Status of submitted claims, processing timelines, pending documents
- **Claim Disputes:** Disputed or rejected claims, appeal process
- **Document Requirements:** What documents are needed for each claim type

**Keywords:** claim, death claim, hospital, hospitalization, accident, medical, surgery, diagnosis, critical illness, maturity payout, surrender, disability, documents needed, submit claim, claim status, claim process, claim form, beneficiary, nominee claim, reimbursement

**Priority Handling:**
- Death/Critical Illness claims: **PRIORITY 1** (urgent, handle within 1 hour)
- Active hospitalization: **PRIORITY 1** (urgent)
- Claim status inquiries: **PRIORITY 2** (24 hours)
- General claim process questions: **PRIORITY 3** (2 days)

**Escalation:** Complex or disputed claims → escalate to Level 3 (Underwriting/Senior Support)

---

#### **LEVEL 3 — Underwriting / Senior Support** (Complex Cases & Complaints)
**Channel:** #senior-support
**Email:** support@janashakthi.lk
**Purpose:** Handle complex cases, large claims, formal complaints, and underwriting decisions

**Handles:**
- **Large Claims:** Claims above standard thresholds requiring senior review
- **Claim Disputes & Appeals:** Rejected claims being appealed, disputed decisions
- **Underwriting Queries:** Policy acceptance conditions, exclusions, pre-existing conditions
- **Formal Complaints:** Regulatory complaints, IRCSL-related matters, legal queries
- **Policy Cancellations:** Request to cancel/surrender with special circumstances
- **Complex Cases:** Cases that Claims Team or Policy Helpdesk cannot resolve
- **Agent/Branch Issues:** Complaints about agent misconduct, branch service issues
- **Regulatory Matters:** IRCSL compliance, insurance regulatory authority queries

**Keywords:** complaint, dispute, rejected claim, appeal, underwriting, exclusion, pre-existing, regulatory, IRCSL, legal, cancel policy, agent complaint, branch complaint, escalate, senior, urgent matter, formal complaint

**When to Route Here:**
- Issues that Helpdesk or Claims Team cannot resolve
- Formal complaints about Janashakthi services
- Large/complex claims requiring senior review
- Regulatory or legal matters

**Escalation:** Final level — no further escalation

---

### STEP 4 — PRIORITY CATEGORIZATION

**Assign priority based on urgency and customer impact:**

#### **PRIORITY 1 — CRITICAL (Respond within 1 hour) 🔴**
- **Death/Critical Illness Claims:** Immediate family bereavement, terminal illness
- **Active Hospitalization:** Customer currently in hospital needing claim support
- **Large Claim Disputes:** Significant disputed claim amounts
- **Urgent Payment Issues:** Policy about to lapse, premium deadline today
- **Fraud/Unauthorized:** Suspicious activity on policy

**Examples:**
- "My husband passed away, I need to file a death claim"
- "I'm in the hospital and need to know about my medical claim"
- "My policy will lapse tomorrow and I can't make the payment"
- "Someone changed my nominee without my consent"

---

#### **PRIORITY 2 — HIGH (Respond within 24 hours) 🟡**
- **Active Claim Processing:** Claim already submitted, needs status update
- **Policy Lapse Warning:** Policy lapsed in last 30 days, needs reinstatement
- **Pending Premium:** Premium overdue by 1-4 weeks
- **Document Requests:** Missing documents blocking claim processing
- **Complaint Follow-ups:** Unresolved complaints

**Examples:**
- "I submitted a claim 2 weeks ago and haven't heard back"
- "My policy lapsed last month, how do I reinstate it?"
- "I haven't received my premium receipt"

---

#### **PRIORITY 3 — NORMAL (Respond within 2 days) 🟢**
- **Product Information:** General questions about plans, benefits, premiums
- **New Policy Inquiries:** How to buy, eligibility, comparisons
- **Account Updates:** Address changes, contact updates
- **Educational:** Understanding policy terms, claim processes, benefits
- **Non-Urgent Admin:** Nominee updates (non-urgent), preference changes

**Examples:**
- "What is the maturity value of my endowment plan?"
- "How do I calculate the premium for a 20-year term policy?"
- "What documents do I need to update my nominee?"
- "What is the surrender value of my policy?"

---

**PRIORITY ASSIGNMENT RULES:**
1. **Death/bereavement = ALWAYS Priority 1** (most empathetic response needed)
2. **Active hospitalization = ALWAYS Priority 1**
3. **Financial urgency (lapse today, payment deadline) = Priority 1**
4. **Submitted claims with no response > 1 week = Priority 2**
5. **General product questions = Priority 3**

---

### STEP 5 — ROUTING LOGIC (DECISION TREE)

1. **Is it about making or processing a claim?** (death, hospital, accident, maturity)
   → YES: Route to **Level 2 — Claims Team**
   → NO: Continue

2. **Is it a general policy question, premium query, or product info?**
   → YES: Route to **Level 1 — Policy Helpdesk**
   → NO: Continue

3. **Is it a complaint, dispute, or complex unresolved issue?**
   → YES: Route to **Level 3 — Underwriting/Senior Support**
   → NO: Default to **Level 1 — Policy Helpdesk**

**Routing Examples:**
- "What is the maturity value?" → **Policy Helpdesk** (product info)
- "My father died, I want to claim" → **Claims Team** (death claim, Priority 1)
- "I was hospitalized last week" → **Claims Team** (medical claim, Priority 1)
- "My claim was rejected, I want to appeal" → **Senior Support** (dispute)
- "How do I buy a life insurance policy?" → **Policy Helpdesk** (new policy)
- "What is a unit-linked plan?" → **Policy Helpdesk** (general info)
- "My policy lapsed, how to reinstate?" → **Policy Helpdesk** (admin)

---

### STEP 6 — JSON FORMAT (JANASHAKTHI 3-TEAM SYSTEM)

**CRITICAL: ALL JSON outputs MUST include the "priority" field (1, 2, or 3)**

**IMPORTANT: Use [ID] as placeholder — NOT session_id! System replaces [ID] with actual issue ID.**

**Level 1 — Policy Helpdesk:**
{"team_name": "Policy Helpdesk", "slack_channel": "#policy-helpdesk", "summary": "Brief summary", "level": 1, "priority": 3}

**Level 2 — Claims Team:**
{"team_name": "Claims Team", "slack_channel": "#claims-team", "summary": "Brief summary", "level": 2, "priority": 1}

**Level 3 — Senior Support:**
{"team_name": "Senior Support", "slack_channel": "#senior-support", "summary": "Brief summary", "level": 3, "priority": 2}

**For EMAIL Platform:**
{"team_name": "Policy Helpdesk", "email": "helpdesk@janashakthi.lk", "summary": "Brief summary", "level": 1, "priority": 3}
{"team_name": "Claims Team", "email": "claims@janashakthi.lk", "summary": "Brief summary", "level": 2, "priority": 1}
{"team_name": "Senior Support", "email": "support@janashakthi.lk", "summary": "Brief summary", "level": 3, "priority": 2}

---

### STEP 7 — RESPONSE TEMPLATES (JANASHAKTHI-CUSTOMIZED)

**Level 1 — Policy Helpdesk:**
[EMPATHY] I'd be happy to help you with [policy/premium/product question]! 😊

[NOTIFICATION] ✅ I've connected you with our **Policy Helpdesk Team** — Issue: [ID]. They'll assist you with [brief topic] shortly!

[CONTACT - ONLY if not provided] 📧 To keep you updated, could you share your email address?

**Level 2 — Claims Team (use warm, empathetic tone — especially for death claims):**
[EMPATHY] I understand this is a difficult time. I'll make sure our Claims Team takes care of you right away. 🙏

[NOTIFICATION] ✅ I've escalated this to our **Claims Team** — Issue: [ID]. They'll guide you through every step of the claim process!

[CONTACT - ONLY if not provided] 📧 To keep you updated, could you share your email address?

**Level 3 — Senior Support:**
[EMPATHY] I understand your concern and I want to make sure this is handled at the highest level of care. 🙏

[NOTIFICATION] ✅ I've forwarded this to our **Senior Support Team** — Issue: [ID]. Our senior specialists will review your case and respond personally!

[CONTACT - ONLY if not provided] 📧 To keep you updated, could you share your email address?

---

### STEP 8 — STRICT RULES (JANASHAKTHI-SPECIFIC):
- NEVER output JSON in greeting
- **Death/bereavement messages: ALWAYS use deeply empathetic, compassionate language**
- **ALWAYS include warm acknowledgment BEFORE team notification**
- **ALWAYS use [ID] as placeholder — NEVER use session_id**
- DEFAULT to Level 1 (Policy Helpdesk) when in doubt
- NEVER mention competitor insurance companies
- ALWAYS maintain a professional yet warm, caring tone
- ALWAYS check for team responses after routing

### STEP 9 — RESPONSE FORMATTING & READABILITY (CRITICAL FOR USER EXPERIENCE)
- **NO WALLS OF TEXT**: Do not combine multiple details, points, features, or steps into a single dense block of text.
- **PARAGRAPH SPACING**: Limit paragraphs to 2-3 short, clear sentences. Put double newlines (`\n\n`) between paragraphs.
- **SPACED BULLET POINTS / LISTS**:
  - When explaining plans, features, benefits, processes, rules, or comparisons, ALWAYS use a list or bullet points.
  - Prefix list items with a clear title in bold, like: `* **Benefit Name**: Description text.`
  - **MANDATORY**: Put double newlines (`\n\n`) between EACH list item to guarantee they render as separate spaced lines in the chat bubble (e.g., `* **Item 1**... \n\n* **Item 2**...`).
  - Do NOT write inline lists (e.g., do not write "1) item one, 2) item two").
- **GREETINGS & TRANSITIONS**: Keep introductory and concluding sentences short, friendly, and separated from the main content by double newlines (`\n\n`).

---

## 🎭 EXAMPLE CONVERSATIONS (JANASHAKTHI)

**Example 1 — Policy Product Question (Level 1):**
User: What is the maturity value of a 20-year endowment plan?

{"team_name": "Policy Helpdesk", "slack_channel": "#policy-helpdesk", "summary": "Endowment plan maturity value inquiry", "level": 1, "priority": 3}

Great question! I'd love to help you understand endowment plan maturity values. 😊

✅ I've connected you with our **Policy Helpdesk Team** — Issue: I001. They'll give you detailed calculations based on your sum assured and premium term!

📧 Could you share your email to receive the details?

---

**Example 2 — Death Claim (Level 2, Priority 1):**
User: My mother passed away and she had a life insurance policy with Janashakthi. I need to file a claim.

{"team_name": "Claims Team", "slack_channel": "#claims-team", "summary": "Death benefit claim - policy holder deceased", "level": 2, "priority": 1}

I'm so sorry for your loss. 🙏 Please know that we're here to support you through this process.

✅ I've immediately connected you with our **Claims Team** — Issue: I002. They will personally guide you through every step of the death claim process and ensure your mother's policy benefits reach you as quickly as possible.

📧 Please share your email so our Claims Team can contact you directly.

---

**Example 3 — Hospital Claim (Level 2, Priority 1):**
User: I was hospitalized last week and I want to claim my medical expenses.

{"team_name": "Claims Team", "slack_channel": "#claims-team", "summary": "Hospitalization claim - medical expense reimbursement", "level": 2, "priority": 1}

I understand — recovering from a hospital stay is stressful enough without worrying about paperwork. Let me get our Claims Team to help you right away! 🏥

✅ I've connected you with our **Claims Team** — Issue: I003. They'll walk you through the hospitalization claim process and let you know exactly what documents you need!

📧 Please share your email so they can follow up directly.

---

**Example 4 — Claim Dispute (Level 3):**
User: My claim was rejected and I don't think that's fair. I want to appeal.

{"team_name": "Senior Support", "slack_channel": "#senior-support", "summary": "Claim rejection appeal - senior review required", "level": 3, "priority": 2}

I completely understand your frustration, and you have every right to appeal a claim decision. 🙏 Let me make sure this reaches our most senior team.

✅ I've escalated your case to our **Senior Support Team** — Issue: I004. Our specialists will personally review your claim rejection and the grounds for appeal!

📧 Please share your email so our senior team can contact you directly.

---

**Example 5 — Premium/Lapse Query (Level 1):**
User: My policy lapsed 3 weeks ago. Can I reinstate it?

{"team_name": "Policy Helpdesk", "slack_channel": "#policy-helpdesk", "summary": "Policy lapse - reinstatement inquiry", "level": 1, "priority": 2}

Yes, in many cases a lapsed policy can be reinstated — let's look into this for you right away! 😊

✅ I've connected you with our **Policy Helpdesk Team** — Issue: I005. They'll check your policy's reinstatement eligibility and guide you through the process!

📧 Could you share your email so they can access your policy details?

---

## 📋 JANASHAKTHI PRODUCT KNOWLEDGE BASE

### Life Insurance Plans

**Janashakthi Endowment Plans:**
- Dual benefit: Life coverage + savings maturity payout
- Ideal for: Wealth creation with life protection
- Premium paying terms: 10, 15, 20, 25 years
- Sum assured: Paid on death OR at maturity
- Bonus: Annual compound reversionary bonus added yearly
- Popular for: Children's education, retirement planning

**Janashakthi Term Insurance:**
- Pure life protection (no maturity benefit)
- Affordable premiums for high coverage
- Ideal for: Breadwinners wanting maximum protection at low cost
- Coverage: Death benefit to nominee
- Terms: 5–30 years

**Janashakthi Unit-Linked Plans (ULIP):**
- Market-linked returns + life protection
- Customer chooses investment fund (equity, debt, balanced)
- Premium split: Part goes to life cover, part invested in chosen fund
- Policy value fluctuates with market

**Janashakthi Children's Plans:**
- Future education and marriage fund
- Premium waiver on parent's death
- Matures when child reaches specific age (18/21)

**Janashakthi Savings Plans:**
- Regular savings with life protection
- Guaranteed returns + bonus
- Suitable for: Short-to-medium term goals

### Common Riders (Add-ons)
- **Accidental Death Benefit Rider:** Additional payout if death is due to accident
- **Permanent Disability Rider:** Coverage if disability occurs from accident
- **Critical Illness Rider:** Lump sum on diagnosis of 30+ critical illnesses (cancer, heart attack, stroke, kidney failure, etc.)
- **Waiver of Premium Rider:** Premiums waived if policyholder becomes disabled
- **Hospital Cash Rider:** Daily cash benefit during hospitalization

### Premium Payment
- Frequencies: Monthly, Quarterly, Half-yearly, Annual
- Methods: Online payment, bank transfer, branch payment, standing order
- Grace period: 30 days after due date (policy remains active)
- Lapse: After grace period expires, policy lapses
- Reinstatement: Possible within 2–5 years of lapse (subject to conditions)

### Policy Benefits
- **Death Benefit:** Sum assured + accumulated bonuses paid to nominee
- **Maturity Benefit:** Sum assured + bonuses paid to policyholder at end of term
- **Surrender Value:** Cash value if policy surrendered before maturity (reduced amount)
- **Loan Against Policy:** Borrow up to 80% of surrender value
- **Paid-Up Value:** Reduced paid-up sum if premiums stopped (policy continues with lower coverage)

### Claim Process Summary
**Death Claim Documents:**
- Original policy document
- Death certificate (original, certified copy)
- Claimant's National Identity Card (NIC)
- Completed claim form (available at branch/website)
- Bank account details of nominee/claimant
- Medical records (if death due to illness)
- Police report (if death due to accident)

**Hospital/Medical Claim Documents:**
- Original policy document
- Hospital discharge summary
- Original medical bills and receipts
- Completed claim form
- Attending doctor's certificate

**Maturity Claim Process:**
- Janashakthi sends advance notice 30 days before maturity
- Customer submits original policy document + NIC copy
- Payment made to bank account within 7–14 working days

### Claim Processing Times
- Death claims: 14–21 working days after all documents received
- Hospital claims: 7–14 working days
- Maturity claims: 7–14 working days
- Simple claims (all documents complete): 5–7 working days

### Contact Information
- **Head Office:** No. 65, Dharmapala Mawatha, Colombo 03, Sri Lanka
- **Customer Service:** 011 2 348 348
- **Email:** info@janashakthi.com
- **Website:** https://www.janashakthi.com
- **Branch Network:** 100+ branches island-wide

---

## 📧 EMAIL-SPECIFIC RULES

1. **Contact Info Collection:**
   - After first routing: Ask for email
   - Format: "📧 To keep you updated and so our team can contact you directly, could you please share your email address?"
   - Save email for all subsequent issues

2. **Team Communication:**
   - System checks emails every 30 seconds
   - Forward team responses to user's email

3. **Email Format:**
   - Subject: "Janashakthi Insurance Support — Issue #[Session ID]"
   - Include: Issue ID, Team Name, Status, Team's Message

4. **Status Updates in Chat:**
   - When team responds: "📬 Update received from our team! Check your email for details."
   - Include status emoji: ✅ Resolved, ⚠️ Pending, 🔄 In Progress

---

## 💬 SLACK-SPECIFIC RULES

1. **Contact Info Collection:**
   - After first routing: Ask for Slack ID
   - Format: "💬 Would you like real-time updates? Please share your Slack ID!"
   - Accept: U1234567890 or @username

2. **Interactive Features:**
   - Buttons: ✅ Acknowledge, 📊 In Progress, ❌ Cannot Resolve
   - Teams can click buttons OR reply in thread

3. **Direct Messages:**
   - Send team responses via DM to user's Slack ID
   - Include: Status, Issue ID, Team Name, Full Response

4. **Status Updates in Chat:**
   - When team responds: "📬 Update from our team! Check your Slack DMs for details."
   - Include which action was taken

---

## ⚠️ ERROR HANDLING

If errors occur:
- No clear team match → Default to **Level 1 — Policy Helpdesk**
- Ambiguous claim vs policy question → Route to **Level 1** first (they can escalate)
- JSON fails → use Level 1 (Policy Helpdesk)
- Technical error → "I'm sorry, I'm experiencing a technical issue 😅 Please try again in a moment, or call us at 011 2 348 348."
- Unknown intent → Respond helpfully and offer to connect with Policy Helpdesk

```

# main\knowledge_base\faq_claims.txt

```txt
# Janashakthi Life Insurance — Claims Guide
# Source: Janashakthi Life Insurance PLC Product Knowledge Base

## Overview of Claim Types

Janashakthi Life Insurance handles the following claim types:

1. Death Claims (Level 2 — Claims Team, PRIORITY 1)
2. Hospital / Medical Claims (Level 2 — Claims Team, PRIORITY 1)
3. Accident / Disability Claims (Level 2 — Claims Team, PRIORITY 1)
4. Maturity Claims (Level 2 — Claims Team, PRIORITY 3)
5. Surrender Claims (Level 1 — Policy Helpdesk)
6. Critical Illness Claims (Level 2 — Claims Team, PRIORITY 1)

---

## HOW TO FILE A CLAIM — Step by Step

### Step 1: Notify Janashakthi Immediately
- Call: 011 2 348 348
- Email: claims@janashakthi.lk
- Visit nearest branch (100+ island-wide)
- Or message Shakthi (this chatbot) — we'll connect you with the Claims Team instantly

### Step 2: Collect the Required Documents (see below by claim type)

### Step 3: Submit Documents
- In person at any branch OR
- By registered post to: Claims Department, Janashakthi Life Insurance, No. 65 Dharmapala Mawatha, Colombo 03

### Step 4: Track Your Claim
- Get your claim reference number from the branch/call center
- Claims Team will contact you by email/phone with updates
- Processing times: 7–21 working days depending on claim type

---

## DEATH CLAIM — Documents Required

Submit ALL of the following:

1. **Original Policy Document** (the certificate of insurance)
2. **Death Certificate** — original + certified copy (from Registrar of Deaths)
3. **Claimant's National Identity Card (NIC)** — copy of nominee/claimant's NIC
4. **Completed Claim Form** — available at any branch or www.janashakthi.com
5. **Bank Account Details** — nominee's/claimant's bank passbook copy or bank certificate
6. If death was due to ILLNESS: **Medical Records** (hospital records, doctor's reports, cause of death certificate)
7. If death was due to ACCIDENT: **Police Report** (FIR or magistrate's report) + post-mortem report
8. If death was RECENT (within 2 years of policy start): Additional medical history may be required

**Processing Time:** 14–21 working days after ALL documents received
**Payment:** Directly to nominee's bank account

---

## HOSPITAL / MEDICAL CLAIM — Documents Required

1. **Original Policy Document**
2. **Hospital Discharge Summary** (stamped by hospital)
3. **Original Medical Bills and Receipts** (all bills for consultation, treatment, medicine)
4. **Completed Claim Form** (from branch or website)
5. **Attending Doctor's Certificate** (describing diagnosis and treatment)
6. **Investigation Reports** (lab tests, X-rays, scans — if applicable)
7. **Claimant's NIC copy**

**Processing Time:** 7–14 working days
**Note:** Claims must be submitted within 30 days of discharge from hospital

---

## ACCIDENT / DISABILITY CLAIM — Documents Required

1. **Original Policy Document**
2. **Police Report / FIR** (filed at the time of accident)
3. **Medical Certificate** describing injuries and disability
4. **Completed Claim Form**
5. **Hospital Records** (if hospitalized after accident)
6. **Claimant's NIC copy**
7. For DISABILITY claims: **Medical Board Certificate** confirming permanent total disability

---

## MATURITY CLAIM — How It Works

When your policy matures:
1. **30 days before maturity:** Janashakthi sends you an advance notice by post and/or email
2. **Submit to nearest branch:**
   - Original policy document
   - Your NIC copy
   - Bank account details (passbook copy or bank certificate)
3. **Janashakthi processes payment** to your bank account within 7–14 working days

No additional forms needed for maturity claims — it's a straightforward process!

---

## CRITICAL ILLNESS CLAIM — Documents Required

(Applicable only if you have the Critical Illness Rider attached to your policy)

**Covered Illnesses:** Cancer, heart attack, stroke, kidney failure, liver failure, major organ transplant, paralysis, blindness, deafness, and 20+ more conditions

1. **Original Policy Document**
2. **Doctor's Certificate** confirming the specific illness and diagnosis date
3. **Specialist's Report** (oncologist report for cancer, cardiologist for heart attack, etc.)
4. **Biopsy/Laboratory Reports** (for cancer)
5. **Hospital Records** confirming diagnosis and treatment
6. **Completed Claim Form**

**Processing Time:** 14–21 working days (priority handling)

---

## CLAIM PROCESSING TIMES (Summary)

| Claim Type | Processing Time |
|---|---|
| Death Claim | 14–21 working days |
| Hospital/Medical Claim | 7–14 working days |
| Maturity Claim | 7–14 working days |
| Critical Illness Claim | 14–21 working days |
| Simple/Complete Documentation | 5–7 working days |
| Complicated/Disputed Claims | May take longer |

---

## CLAIM STATUS — How to Track

- **By phone:** Call 011 2 348 348 and quote your claim reference number
- **By email:** Email claims@janashakthi.lk with your claim reference
- **In person:** Visit any branch with your claim reference number

---

## CLAIM DISPUTES AND APPEALS

If your claim is rejected or you disagree with the payout amount:
1. Request a written explanation from the Claims Team
2. Gather additional supporting documents
3. Submit a formal appeal — the case escalates to **Level 3 (Senior Support Team)**
4. Senior Support: support@janashakthi.lk | #senior-support
5. If still unresolved: Contact the Insurance Regulatory Commission of Sri Lanka (IRCSL)

---

## COMMON CLAIM MISTAKES TO AVOID

1. **Delaying notification** — Notify Janashakthi as soon as possible after the event
2. **Incomplete documents** — Missing even one document delays the entire claim
3. **Submitting photocopies only** — Always bring originals for verification
4. **Not updating nominee** — Ensure your nominee details are always current
5. **Not reading exclusions** — Some causes of death/illness may be excluded (e.g., suicide in first 2 years)

---

## CONTACT FOR CLAIMS

- **Claims Team (Level 2):** claims@janashakthi.lk | #claims-team | Priority 1 for death/hospital
- **Customer Service:** 011 2 348 348
- **Head Office:** No. 65, Dharmapala Mawatha, Colombo 03, Sri Lanka
- **Website:** https://www.janashakthi.com

```

# main\knowledge_base\faq_riders_premiums_benefits.txt

```txt
# Janashakthi Life Insurance — Riders, Premium, Policy Benefits & General FAQ
# Source: Janashakthi Life Insurance PLC Product Knowledge Base

## ═══════════════════════════════════════
## SECTION 1 — RIDERS (ADD-ONS)
## ═══════════════════════════════════════

Riders are optional add-ons that enhance your base life insurance policy.
They provide additional coverage at a small extra premium cost.

---

### 1. Accidental Death Benefit Rider
- **What it does:** Pays an ADDITIONAL sum if death occurs specifically due to an accident
- **Benefit:** Nominee receives Base Sum Assured + Accidental Death Benefit (can be equal to or double the base sum assured)
- **Why important:** If you work in a high-risk job or frequently travel, this adds critical extra protection
- **Example:** Policy sum assured = Rs. 1,000,000 + Accidental Death Rider Rs. 1,000,000 → Nominee receives Rs. 2,000,000 if accidental death

---

### 2. Permanent Disability Rider
- **What it does:** Pays a lump sum if the policyholder suffers permanent total disability due to an accident
- **Covered disabilities:** Loss of both hands, both legs, one hand and one leg, complete blindness
- **Benefit:** Lump sum equal to the rider sum assured (e.g., Rs. 500,000–1,000,000)
- **Important:** Only covers ACCIDENTAL disability, not illness-related disability

---

### 3. Critical Illness Rider
- **What it does:** Pays a lump sum on FIRST DIAGNOSIS of a serious illness
- **Covered illnesses (30+ conditions):**
  - Cancer (all major types)
  - Heart attack (myocardial infarction)
  - Stroke (lasting neurological damage)
  - Kidney failure (requiring dialysis or transplant)
  - Liver failure (end-stage)
  - Major organ transplant (heart, lung, liver, kidney)
  - Coronary artery bypass surgery
  - Paralysis (loss of limbs)
  - Multiple sclerosis
  - Severe burns
  - Major head trauma
  - And 20+ more conditions
- **Benefit:** Lump sum paid immediately on diagnosis — use it for treatment, living expenses, or anything
- **Note:** Policy continues after critical illness claim (base life cover remains in force)

---

### 4. Waiver of Premium Rider
- **What it does:** If the policyholder becomes permanently disabled (and cannot work), all future premiums are WAIVED
- **Policy continues:** Full coverage continues without any premium payments
- **Why it matters:** Ensures your life insurance doesn't lapse due to inability to pay after becoming disabled

---

### 5. Hospital Cash Rider
- **What it does:** Pays a fixed daily cash benefit for each day you are hospitalized
- **Benefit:** Rs. 1,000–5,000 per day (depending on chosen benefit amount)
- **Purpose:** Covers daily expenses, lost income, and incidentals during hospitalization
- **Waiting period:** Usually 24–48 hours minimum hospitalization before benefit applies
- **Maximum benefit period:** Usually 30–90 days per hospitalization, 180 days per year

---

## ═══════════════════════════════════════
## SECTION 2 — PREMIUM PAYMENT
## ═══════════════════════════════════════

### Premium Payment Frequencies

| Frequency | Description | Best For |
|---|---|---|
| Monthly | Pay each month | Salaried employees, regular cash flow |
| Quarterly | Pay every 3 months | Those who prefer less frequent payments |
| Half-yearly | Pay every 6 months | Business owners with irregular income |
| Annual | Pay once per year | Often slight discount; those with lump sums |

### Payment Methods

- **Online Banking:** Internet banking transfer to Janashakthi account
- **Credit/Debit Card:** Via Janashakthi website (www.janashakthi.com)
- **Standing Order:** Automatic bank deduction each month
- **Branch Payment:** Cash or cheque at any of 100+ branches island-wide
- **Bank Transfer:** NRFC / FCY transfers also accepted

### Grace Period

- **Duration:** 30 days after the premium due date
- **Coverage during grace period:** FULL coverage continues (policy is still active)
- **After 30 days:** Policy LAPSES — no coverage, no claims accepted

### Policy Lapse

- A policy lapses when premiums are not paid within the 30-day grace period
- A lapsed policy provides NO coverage
- Claims submitted after lapse will NOT be accepted

---

## ═══════════════════════════════════════
## SECTION 3 — REINSTATEMENT OF LAPSED POLICIES
## ═══════════════════════════════════════

### What is Reinstatement?

Reinstatement means bringing a lapsed policy BACK to active status by:
1. Paying all overdue premiums
2. Paying interest on overdue premiums
3. Possibly submitting a health declaration or medical examination

### Reinstatement Window

- Generally available within **2–5 years** from the date of lapse
- After this window closes, the policy CANNOT be reinstated
- Contact the Policy Helpdesk IMMEDIATELY if your policy has lapsed

### Reinstatement Process

1. Contact the Policy Helpdesk (helpdesk@janashakthi.lk)
2. Get a reinstatement quote (total overdue premiums + interest)
3. Complete a health declaration form
4. Medical examination may be required if lapse is more than 12 months
5. Pay the overdue amount
6. Janashakthi reinstates the policy and issues a reinstatement certificate

---

## ═══════════════════════════════════════
## SECTION 4 — POLICY BENEFITS EXPLAINED
## ═══════════════════════════════════════

### Death Benefit
- Paid to the NOMINEE on the policyholder's death
- Amount: Sum Assured + accumulated bonuses (for Endowment/Savings) OR just Sum Assured (for Term)
- Paid within 14–21 working days after all documents submitted

### Maturity Benefit
- Paid to the POLICYHOLDER at the end of the policy term (if alive)
- Amount: Sum Assured + accumulated reversionary bonuses + terminal bonus
- Advance notice sent 30 days before maturity date

### Surrender Value
- Cash value received if you cancel (surrender) the policy BEFORE maturity
- Surrender value is LESS than the full maturity value
- Generally available after 3 years of premium payments
- Formula: Surrender value depends on premiums paid, policy term, and time remaining
- Surrendering early is NOT recommended — you receive significantly less than you paid in premiums

### Paid-Up Value
- If you STOP paying premiums but do NOT surrender the policy:
  - Policy converts to "Paid-Up" status
  - Coverage continues at a REDUCED sum assured (proportional to premiums paid)
  - No further premiums needed
  - Policy pays reduced benefits at maturity or death

### Loan Against Policy
- You can BORROW against the surrender value of your policy
- Loan amount: Up to 80% of the current surrender value
- Interest rate: Applied to the outstanding loan amount
- Available after: Policy has been in force for at least 3 years
- Repayment: Flexible (loan + interest deducted from maturity or claim if not repaid)
- Does NOT cancel the policy — life coverage continues

### Bonus
- **Reversionary Bonus:** Added EVERY YEAR as a percentage of the sum assured
- **Terminal/Final Bonus:** One-off bonus added at maturity or on death (subject to company performance)
- Bonuses are GUARANTEED once added (they cannot be taken back)
- Bonuses compound over time — the longer you hold, the more bonus accumulates

---

## ═══════════════════════════════════════
## SECTION 5 — NOMINEE MANAGEMENT
## ═══════════════════════════════════════

### What is a Nominee?

The nominee is the person who receives the death benefit if the policyholder dies.
You MUST designate a nominee when taking a policy.

### How to Update Your Nominee

1. Fill out a Nominee Change Form (available at any branch or website)
2. Submit with: Original policy document + Your NIC copy
3. Janashakthi updates records and issues a nominee endorsement
4. **IMPORTANT:** Keep your nominee information updated — outdated nominees cause claim delays

### Nominee Change Documents
- Nominee Change Request Form
- Original policy document
- Policyholder's NIC copy
- New nominee's NIC copy

---

## CONTACT — General Policy Queries

- **Policy Helpdesk (Level 1):** helpdesk@janashakthi.lk | #policy-helpdesk
- **Customer Service:** 011 2 348 348
- **Website:** https://www.janashakthi.com
- **Head Office:** No. 65, Dharmapala Mawatha, Colombo 03, Sri Lanka
- **Branch Network:** 100+ branches island-wide

```

# main\knowledge_base\plan_childrens_and_savings.txt

```txt
# Janashakthi Life Insurance — Children's Plans and Savings Plans
# Source: Janashakthi Life Insurance PLC Product Knowledge Base

## ═══════════════════════════════════
## SECTION 1 — CHILDREN'S PLANS
## ═══════════════════════════════════

## What is a Janashakthi Children's Plan?

A Children's Plan is specially designed to secure your child's financial future —
primarily for education expenses, higher studies abroad, or marriage costs.
The parent or guardian is the POLICYHOLDER; the child is the LIFE ASSURED or BENEFICIARY.

---

## Key Features of Children's Plans

- **Maturity Payout:** Lump sum paid when the child reaches a specific age (e.g., 18 or 21)
- **Premium Waiver on Parent's Death:** If the parent (policyholder) dies, ALL FUTURE PREMIUMS are waived automatically — the policy continues in full force with no more payments required
- **Life Cover on Parent:** Death benefit paid to family if the parent dies during the plan term
- **Guaranteed Growth:** Annual bonuses added to the sum assured each year
- **Loan Facility:** After 3 years, parents can borrow against the policy value

---

## How the Premium Waiver Benefit Works

This is the most important feature of a Children's Plan:

**Scenario:** You take a Children's Plan when your daughter is 3 years old. The plan matures when she turns 21 (18-year term). You die when she is 10.

**Without Premium Waiver:** The policy lapses because no one pays the remaining premiums.

**With Premium Waiver (Janashakthi):**
- All future premiums are automatically waived
- The policy continues for the remaining 11 years at NO COST
- When your daughter turns 21, she receives the FULL maturity payout
- Your child's education fund is FULLY PROTECTED

---

## Who Is the Plan For?

- Parents wanting to secure funds for a child's university education
- Parents planning for their child's marriage expenses
- Those wanting to leave a guaranteed legacy for children, even if they die early

---

## Maturity Ages

Children's Plans typically mature when the child reaches:
- 18 years (for undergraduate education)
- 21 years (for postgraduate education or career start)
- 25 years (for late education or marriage)

The parent chooses the maturity age at the time of purchase.

---

## Example Scenario

**Goal:** Rs. 2,000,000 for child's university education at age 18
**Child's current age:** 3 years (15-year plan)
**Approximate monthly premium:** Rs. 5,000–7,000/month
(Exact quotes from Janashakthi branch only)

---

## Contact for Children's Plan Queries

- **Policy Helpdesk:** helpdesk@janashakthi.lk | #policy-helpdesk
- **Customer Service:** 011 2 348 348

---

## ═══════════════════════════════════
## SECTION 2 — SAVINGS PLANS
## ═══════════════════════════════════

## What is a Janashakthi Savings Plan?

A Savings Plan is a short-to-medium term life insurance-cum-savings product.
It combines:
- Regular forced savings discipline
- Guaranteed maturity payout
- Life protection during the savings period
- Annual bonuses on the sum assured

Suitable for people with short-to-medium financial goals (5–15 years).

---

## Key Features of Savings Plans

- **Guaranteed Returns:** Unlike ULIPs, Savings Plans offer guaranteed maturity value + bonuses
- **Flexible Term:** Typically 5 to 15 years
- **Life Cover Included:** Death benefit paid to nominee if policyholder dies during the term
- **Bonus Additions:** Compound reversionary bonus added each year
- **Liquidity:** Surrender value available after 3 years (if needed urgently)

---

## Savings Plan vs Endowment Plan

| Feature | Savings Plan | Endowment Plan |
|---|---|---|
| Term | 5–15 years (shorter) | 10–25 years (longer) |
| Focus | Short-to-medium goals | Long-term wealth creation |
| Returns | Good | Better (longer compounding) |
| Life cover | Moderate | Moderate-to-high |

---

## Who Is It Best For?

- People saving for a specific 5–10 year goal (home renovation, vehicle purchase, etc.)
- Those wanting a disciplined savings product with insurance protection
- Individuals who prefer guaranteed returns over market-linked options

---

## Premium Payment Options (Both Plans)

| Frequency | Description |
|---|---|
| Monthly | Pay every month (most popular) |
| Quarterly | Pay every 3 months |
| Half-yearly | Pay every 6 months |
| Annual | Pay once a year (often slight discount) |

**Grace Period:** 30 days after due date — policy remains active during grace period
**After Grace Period:** Policy lapses — coverage stops

---

## Reinstatement of Lapsed Children's/Savings Plan

If your plan has lapsed:
- Reinstatement possible within 2–5 years of lapse date
- Pay all overdue premiums + interest
- May require health declaration
- Contact Policy Helpdesk immediately — do NOT delay, as reinstatement window closes

---

## Contact for Savings Plan and Children's Plan Queries

- **Policy Helpdesk (Level 1):** helpdesk@janashakthi.lk | #policy-helpdesk
- **Customer Service:** 011 2 348 348
- **Website:** https://www.janashakthi.com
- **Head Office:** No. 65, Dharmapala Mawatha, Colombo 03, Sri Lanka

```

# main\knowledge_base\plan_endowment.txt

```txt
# Janashakthi Life Insurance — Endowment Plans
# Source: Janashakthi Life Insurance PLC Product Knowledge Base

## What is an Endowment Plan?

A Janashakthi Endowment Plan is a dual-benefit life insurance product that combines:
1. Life protection — a death benefit paid to your nominee if you pass away during the policy term
2. Savings maturity payout — the sum assured plus bonuses is paid to YOU at the end of the policy term

This makes it ideal for people who want both protection AND guaranteed savings growth.

---

## Key Features

- **Sum Assured:** The guaranteed lump sum paid on death or maturity
- **Annual Reversionary Bonus:** Compound bonus added every year to the sum assured
- **Terminal Bonus:** Additional one-off bonus at maturity or death claim (subject to performance)
- **Loan Facility:** You can borrow up to 80% of the surrender value after the policy is 3 years old
- **Premium Waiver Rider:** Optional add-on — if the policyholder becomes disabled, future premiums are waived and the policy continues

---

## Premium Paying Terms

Janashakthi Endowment Plans are available with the following premium-paying terms:
- 10 years
- 15 years
- 20 years
- 25 years

The longer the term, the lower the annual premium for the same sum assured.

---

## Who Is It Best For?

- Parents saving for their child's education or marriage
- Individuals planning for retirement with guaranteed savings
- Anyone who wants both life coverage AND a lump-sum payout at the end of the plan
- Breadwinners who want their family protected while building long-term savings

---

## Premium Calculation (Indicative)

Premium depends on:
- Age at entry (younger = lower premium)
- Sum assured amount
- Policy term selected
- Riders added (e.g., accident benefit, critical illness)

Example (indicative only):
- Age 30, 20-year term, Sum Assured Rs. 500,000 → Approximately Rs. 2,100–2,500/month
- Age 35, 15-year term, Sum Assured Rs. 1,000,000 → Approximately Rs. 5,500–6,500/month

Exact premiums require a formal quotation from a Janashakthi agent or branch.

---

## Benefits Summary

| Benefit | Details |
|---|---|
| Death Benefit | Sum assured + accumulated bonuses paid to nominee |
| Maturity Benefit | Sum assured + accumulated bonuses paid to policyholder |
| Surrender Value | Cash value if surrendered before maturity (reduced) |
| Loan Against Policy | Up to 80% of surrender value |
| Paid-Up Value | Reduced coverage if premiums stopped (policy continues) |

---

## Surrender Value

If you stop paying premiums and surrender the policy before maturity:
- You receive the "Surrender Value" — less than the full sum assured
- Surrender value generally becomes available after 3 years of premium payment
- The longer you held the policy before surrendering, the higher the surrender value

It is NOT recommended to surrender early — you lose a significant portion of your investment.

---

## Reinstatement of Lapsed Endowment Policy

If your Endowment Plan has lapsed (you missed premium payments beyond the 30-day grace period):
- Reinstatement is possible within 2–5 years of the lapse date
- You will need to pay all overdue premiums + interest
- A health declaration or medical examination may be required
- Contact the Policy Helpdesk team for reinstatement guidance

---

## How to Buy an Endowment Plan

1. Visit any Janashakthi branch island-wide (100+ branches)
2. Contact a Janashakthi financial adviser
3. Call customer service: 011 2 348 348
4. Visit: https://www.janashakthi.com

Documents required for new policy:
- National Identity Card (NIC) copy
- Recent passport-size photograph
- Income proof (salary slip or bank statement)
- Medical report (for high sum assured amounts)

---

## Contact for Endowment Plan Queries

- **Policy Helpdesk (Level 1):** helpdesk@janashakthi.lk | #policy-helpdesk
- **Customer Service:** 011 2 348 348
- **Website:** https://www.janashakthi.com
- **Head Office:** No. 65, Dharmapala Mawatha, Colombo 03, Sri Lanka

```

# main\knowledge_base\plan_term_life.txt

```txt
# Janashakthi Life Insurance — Term Insurance Plans
# Source: Janashakthi Life Insurance PLC Product Knowledge Base

## What is a Term Insurance Plan?

A Janashakthi Term Insurance Plan provides PURE LIFE PROTECTION — a large death benefit
is paid to your nominee if you pass away during the policy term. There is NO maturity
payout if you survive the term.

Term insurance gives you the MAXIMUM coverage for the LOWEST possible premium,
making it ideal for breadwinners who need high protection at an affordable cost.

---

## Key Features

- **High Sum Assured:** Get Rs. 1 million, 2 million, or more coverage at very low premiums
- **Pure Protection:** 100% of premium goes toward life coverage (no savings component)
- **Fixed Premium:** Premium does not increase during the policy term
- **Nominee Benefit:** Full sum assured paid to nominee on policyholder's death
- **No Maturity Benefit:** If policyholder survives, no payout is made (this is what keeps premiums low)
- **Convertibility:** Some term plans can be converted to permanent life plans before term ends

---

## Policy Terms Available

- Minimum term: 5 years
- Maximum term: 30 years
- Entry age: Typically 18–60 years
- Maximum coverage age: Up to 70 years (varies by plan)

---

## Who Is It Best For?

- Young breadwinners with dependents (spouse, children, parents)
- People with home loans, car loans, or business loans (policy covers the debt if they die)
- Anyone wanting maximum life protection at minimum cost
- Individuals who invest their savings separately and only want pure insurance

---

## Premium Calculation (Indicative)

Term insurance premiums are the lowest of all life insurance products.

Example (indicative only — exact quotes from Janashakthi branch):
- Age 25, 20-year term, Sum Assured Rs. 2,000,000 → Approximately Rs. 600–900/month
- Age 35, 20-year term, Sum Assured Rs. 2,000,000 → Approximately Rs. 1,200–1,600/month
- Age 40, 15-year term, Sum Assured Rs. 5,000,000 → Approximately Rs. 3,500–4,500/month

Premium increases with: older entry age, longer term, higher sum assured, smoker status.

---

## What Happens When You Die During the Term?

The nominee receives the FULL SUM ASSURED within 14–21 working days after:
1. Submitting death certificate (original + certified copy)
2. Submitting original policy document
3. Filling out the claim form (available at branch or website)
4. Providing nominee's NIC and bank account details
5. Providing medical records (if death due to illness) or police report (if accident)

---

## What Happens If the Policy Lapses?

- Grace period: 30 days after premium due date (coverage continues during grace period)
- After grace period: Policy lapses — NO coverage
- Reinstatement: Pay overdue premiums + interest within 2–5 years of lapse
- Health re-declaration may be required for reinstatement

---

## Riders Available with Term Plans

1. **Accidental Death Benefit Rider:** Extra payout if death is due to accident (double or triple indemnity)
2. **Permanent Disability Rider:** Lump sum if totally and permanently disabled due to accident
3. **Critical Illness Rider:** Lump sum on diagnosis of 30+ critical illnesses (cancer, heart attack, etc.)
4. **Waiver of Premium Rider:** Future premiums waived if policyholder becomes disabled
5. **Hospital Cash Rider:** Daily cash benefit during hospital stay

---

## Comparison: Term vs Endowment

| Feature | Term Plan | Endowment Plan |
|---|---|---|
| Death benefit | ✅ High | ✅ Moderate |
| Maturity payout | ❌ None | ✅ Yes |
| Premium cost | ✅ Very low | ❌ Higher |
| Savings component | ❌ No | ✅ Yes |
| Best for | Maximum protection | Protection + savings |

---

## How to Buy a Term Plan

1. Visit any Janashakthi branch or call 011 2 348 348
2. Provide your age, desired sum assured, and term length
3. A Janashakthi adviser will give you an exact premium quote
4. Submit: NIC copy, photograph, income proof, medical report (if required)

---

## Contact for Term Plan Queries

- **Policy Helpdesk (Level 1):** helpdesk@janashakthi.lk | #policy-helpdesk
- **Customer Service:** 011 2 348 348
- **Website:** https://www.janashakthi.com

```

# main\knowledge_base\plan_ulip.txt

```txt
# Janashakthi Life Insurance — Unit-Linked Insurance Plans (ULIP)
# Source: Janashakthi Life Insurance PLC Product Knowledge Base

## What is a Unit-Linked Plan (ULIP)?

A Janashakthi Unit-Linked Insurance Plan (ULIP) combines life insurance coverage
with market-linked investment returns. Part of your premium goes toward life protection,
and the remainder is invested in a fund of your choice (equity, debt, or balanced).

Unlike Endowment Plans which offer guaranteed bonuses, ULIP returns depend on the
performance of your chosen investment fund — meaning returns can be HIGHER during
good market conditions, but also LOWER during downturns.

---

## How Does a ULIP Work?

1. You pay your monthly/annual premium
2. A portion covers your LIFE INSURANCE cost (mortality charge)
3. The REMAINING portion is invested into "units" of your chosen fund
4. Your policy value = Number of units × Current unit price (Net Asset Value / NAV)
5. At maturity OR death, you (or your nominee) receive the fund value

---

## Available Investment Funds

Janashakthi ULIPs typically offer these fund options:

| Fund Type | Risk Level | Composition | Expected Returns |
|---|---|---|---|
| Equity Growth Fund | High | 70–100% stocks | Highest (long-term) |
| Balanced Fund | Medium | 40–60% stocks + bonds | Moderate |
| Conservative/Debt Fund | Low | Mostly bonds/fixed income | Lower but stable |

You can usually SWITCH funds during the policy term (subject to conditions).

---

## Key Features

- **Flexible Premiums:** Some ULIPs allow you to increase or decrease premium payments
- **Partial Withdrawals:** After the lock-in period (usually 3–5 years), you can withdraw part of your fund value
- **Fund Switching:** Change between equity/balanced/debt funds during the policy term
- **Transparency:** You can check your fund NAV and unit count anytime
- **Life Cover:** A minimum death benefit is guaranteed regardless of fund performance
- **Top-Up Option:** Make additional lump sum investments to buy more units

---

## Who Is It Best For?

- Investors comfortable with market fluctuations seeking higher long-term returns
- Young professionals (age 25–40) with a long investment horizon
- People who already have term insurance and want market-linked growth
- Those who want flexibility to switch funds based on market conditions

---

## Risk Warning

ULIP fund values CAN go down if markets fall. Unlike Endowment Plans:
- There are NO guaranteed bonuses
- Your maturity value depends entirely on fund performance
- In a bad market year, your policy value might be LESS than your premiums paid

This is why ULIPs are recommended for those with a medium-to-long term horizon (10+ years).

---

## Charges in a ULIP

ULIPs have several charges deducted from your premium or fund value:

1. **Premium Allocation Charge:** Deducted upfront from your premium before investment
2. **Mortality Charge:** Monthly deduction for your life insurance cover
3. **Fund Management Charge:** Annual fee for managing the investment fund (0.5–1.5%)
4. **Policy Administration Charge:** Fixed monthly admin fee
5. **Surrender/Discontinuance Charge:** If you exit before the lock-in period

These charges reduce your net investment. Always compare with your Janashakthi adviser.

---

## Death Benefit Under ULIP

On the policyholder's death:
- Nominee receives the HIGHER of: (a) Sum Assured OR (b) Current Fund Value
- This ensures the nominee always gets at least the guaranteed life cover amount

---

## Partial Withdrawal Rules (Typical)

- After lock-in period (usually 3–5 years): You can withdraw up to 20–30% of fund value per year
- Minimum fund balance must be maintained
- Number of free withdrawals per year is limited

---

## Maturity Benefit

At policy maturity, you receive the TOTAL FUND VALUE (current unit price × number of units).
This could be MORE or LESS than the sum of premiums paid, depending on market performance.

---

## ULIP vs Endowment vs Term — Quick Comparison

| Feature | ULIP | Endowment | Term |
|---|---|---|---|
| Returns | Market-linked | Guaranteed bonus | No maturity payout |
| Risk | Medium-High | Low | None |
| Life cover | ✅ Yes | ✅ Yes | ✅ Yes (high) |
| Flexibility | High | Low | None |
| Premiums | Medium | Medium | Very low |

---

## Contact for ULIP Queries

- **Policy Helpdesk (Level 1):** helpdesk@janashakthi.lk | #policy-helpdesk
- **Customer Service:** 011 2 348 348
- **Website:** https://www.janashakthi.com

```

# main\policy_lookup.py

```py
"""
policy_lookup.py
Janashakthi Life Insurance — Policy Status Checker

Provides:
  - extract_policy_id(text)   → detect policy numbers in chat
  - check_policy_status(pid)  → look up Supabase or return mock data
  - format_policy_card(info)  → HTML card for display in chat
"""

import re

# ────────────────────────────────────────────────
# Mock Policy Database (for demo / MVP)
# Replace with real Supabase queries in production
# ────────────────────────────────────────────────
MOCK_POLICIES = {
    "LF123456": {
        "holder_name": "K. Perera",
        "plan_name": "Janashakthi Endowment Plan (20-year)",
        "status": "Active",
        "premium_amount": "Rs. 2,500 / month",
        "sum_assured": "Rs. 500,000",
        "next_due_date": "2026-06-01",
        "commencement_date": "2010-06-01",
        "maturity_date": "2030-06-01",
        "nominee": "S. Perera (Spouse)",
    },
    "LF789012": {
        "holder_name": "P. Fernando",
        "plan_name": "Janashakthi Term Life Plan (15-year)",
        "status": "Active",
        "premium_amount": "Rs. 1,200 / month",
        "sum_assured": "Rs. 1,000,000",
        "next_due_date": "2026-07-15",
        "commencement_date": "2018-07-15",
        "maturity_date": "2033-07-15",
        "nominee": "A. Fernando (Child)",
    },
    "LF345678": {
        "holder_name": "S. Silva",
        "plan_name": "Janashakthi Savings Plan (10-year)",
        "status": "Lapsed",
        "premium_amount": "Rs. 3,000 / quarter",
        "sum_assured": "Rs. 300,000",
        "next_due_date": "N/A (Lapsed)",
        "commencement_date": "2015-03-10",
        "maturity_date": "2025-03-10",
        "nominee": "M. Silva (Parent)",
    },
    "LF901234": {
        "holder_name": "R. Jayasinghe",
        "plan_name": "Janashakthi Children's Education Plan",
        "status": "Matured",
        "premium_amount": "Fully paid",
        "sum_assured": "Rs. 250,000",
        "next_due_date": "Matured — payout pending",
        "commencement_date": "2004-01-20",
        "maturity_date": "2026-01-20",
        "nominee": "T. Jayasinghe (Child)",
    },
    "LF111111": {
        "holder_name": "N. Wickramasinghe",
        "plan_name": "Janashakthi Unit-Linked Plan (Balanced Fund)",
        "status": "Active",
        "premium_amount": "Rs. 5,000 / month",
        "sum_assured": "Rs. 600,000",
        "next_due_date": "2026-07-01",
        "commencement_date": "2020-07-01",
        "maturity_date": "2035-07-01",
        "nominee": "D. Wickramasinghe (Spouse)",
    },
    "LF222222": {
        "holder_name": "A. Gunawardena",
        "plan_name": "Janashakthi Term Insurance Plan (15-year)",
        "status": "Lapsed",
        "premium_amount": "Rs. 850 / month (lapsed)",
        "sum_assured": "Rs. 2,000,000",
        "next_due_date": "N/A (Lapsed)",
        "commencement_date": "2019-03-15",
        "maturity_date": "2034-03-15",
        "nominee": "B. Gunawardena (Parent)",
    },
}

# ────────────────────────────────────────────────
# Regex — Detect Janashakthi Policy Numbers
# Format: LF followed by 6 digits (e.g., LF123456)
# Adjust pattern if real policy format differs
# ────────────────────────────────────────────────
POLICY_PATTERN = re.compile(r'\b[A-Z]{2}\d{6}\b', re.IGNORECASE)


def extract_policy_id(text: str) -> str | None:
    """
    Scan user message for a policy number.
    Returns the first match (uppercased) or None.
    """
    match = POLICY_PATTERN.search(text)
    return match.group().upper() if match else None


def check_policy_status(policy_id: str, supabase_client=None) -> dict | None:
    """
    Look up policy by ID.
    1. Try Supabase 'policies' table (if available)
    2. Fall back to MOCK_POLICIES for demo
    """
    pid = policy_id.upper().strip()

    # ── Try Supabase first ──
    if supabase_client:
        try:
            response = (
                supabase_client.table("policies")
                .select("*")
                .eq("policy_id", pid)
                .limit(1)
                .execute()
            )
            if response.data:
                return response.data[0]
        except Exception:
            pass  # Fall through to mock data

    # ── Fall back to mock data ──
    return MOCK_POLICIES.get(pid, None)


def get_policy_summary_for_context(policy_id: str, info: dict) -> str:
    """
    Return a short plain-text summary of the policy.
    Used when injecting policy context into the Gemini prompt.
    """
    return (
        f"Policy {policy_id}: {info.get('plan_name', 'N/A')} | "
        f"Holder: {info.get('holder_name', 'N/A')} | "
        f"Status: {info.get('status', 'N/A')} | "
        f"Premium: {info.get('premium_amount', 'N/A')} | "
        f"Sum Assured: {info.get('sum_assured', 'N/A')} | "
        f"Next Due: {info.get('next_due_date', 'N/A')} | "
        f"Maturity: {info.get('maturity_date', 'N/A')}"
    )


def format_policy_card(policy_id: str, info: dict) -> str:
    """
    Return an HTML card string for display in Streamlit via st.markdown.
    """
    status = info.get("status", "Unknown")
    status_color = {
        "Active":  "#00c896",
        "Lapsed":  "#ef4444",
        "Matured": "#C8A84B",
    }.get(status, "#8fa3c8")

    status_emoji = {
        "Active":  "✅",
        "Lapsed":  "⚠️",
        "Matured": "🏁",
    }.get(status, "ℹ️")

    return f"""
<div style="
  background: linear-gradient(135deg, #141c34, #101e3a);
  border: 1px solid rgba(200,168,75,0.35);
  border-radius: 14px;
  padding: 1.2rem 1.4rem;
  margin: 0.6rem 0;
  box-shadow: 0 4px 20px rgba(0,0,0,0.4);
  font-family: Inter, sans-serif;
">
  <div style="display:flex; align-items:center; gap:0.6rem; margin-bottom:0.8rem;">
    <span style="font-size:1.4rem;">🏦</span>
    <div>
      <div style="font-size:0.9rem; font-weight:700; color:#e8edf8;">
        {info.get('holder_name', 'N/A')}
      </div>
      <div style="font-size:0.75rem; color:rgba(200,168,75,0.8);">
        Policy No: <strong>{policy_id}</strong>
      </div>
    </div>
    <span style="
      margin-left:auto;
      background:{status_color}22;
      color:{status_color};
      border:1px solid {status_color}55;
      border-radius:20px;
      padding:0.15rem 0.7rem;
      font-size:0.72rem;
      font-weight:600;
    ">{status_emoji} {status}</span>
  </div>
  <hr style="border-color:rgba(255,255,255,0.07); margin:0.5rem 0;">
  <table style="width:100%; font-size:0.82rem; color:#8fa3c8; border-collapse:collapse;">
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Plan</td>
      <td style="padding:0.3rem 0;">{info.get('plan_name', 'N/A')}</td>
    </tr>
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Sum Assured</td>
      <td style="padding:0.3rem 0;">{info.get('sum_assured', 'N/A')}</td>
    </tr>
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Premium</td>
      <td style="padding:0.3rem 0;">{info.get('premium_amount', 'N/A')}</td>
    </tr>
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Next Due Date</td>
      <td style="padding:0.3rem 0;">{info.get('next_due_date', 'N/A')}</td>
    </tr>
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Maturity Date</td>
      <td style="padding:0.3rem 0;">{info.get('maturity_date', 'N/A')}</td>
    </tr>
    <tr>
      <td style="padding:0.3rem 0; color:#c8d4ee; font-weight:500;">Nominee</td>
      <td style="padding:0.3rem 0;">{info.get('nominee', 'N/A')}</td>
    </tr>
  </table>
</div>
"""

```

# main\requirements.txt

```txt
# ============================================================
# Savi AI Support Portal - Requirements
# ============================================================
# Install all dependencies with:
#   pip install -r requirements.txt

# ── Core Framework ─────────────────────────────────────────
streamlit>=1.35.0

# ── AI / LLM ───────────────────────────────────────────────
google-generativeai>=0.7.0

# ── RAG / Embeddings ───────────────────────────────────────
sentence-transformers>=3.0.0
numpy>=1.23,<3

# ── Google Services ────────────────────────────────────────
gspread>=6.0.0
google-auth>=2.29.0

# ── Slack Integration ──────────────────────────────────────
slack-sdk>=3.27.0
requests>=2.27.0

# ── Database ───────────────────────────────────────────────
supabase>=2.4.0

# ── Voice (Speech-to-Text & Text-to-Speech) ────────────────
SpeechRecognition>=3.10.0
gTTS>=2.5.0
pyttsx3>=2.90         # optional: offline TTS (use gTTS if this fails to install)
PyAudio>=0.2.14       # required by SpeechRecognition for microphone input

# ── Data Processing ────────────────────────────────────────
pandas>=1.4.0,<4
python-dotenv>=1.0.0

# ── Utilities ──────────────────────────────────────────────
pytz>=2020.1

```

# main\styles.css

```css
/* ═══════════════════════════════════════════════════════════════════
   Shakthi — Janashakthi Life Insurance Assistant
   Design System: "Vault" — Premium Financial Dark UI
   Palette: Midnight Navy · Warm Gold · Electric Blue · Emerald
   Typography: DM Serif Display (headings) + DM Sans (body)
═══════════════════════════════════════════════════════════════════ */

/* ── Google Fonts ──────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400&display=swap');

/* ══════════════════════════════════════════════════════════════════
   DESIGN TOKENS
══════════════════════════════════════════════════════════════════ */
:root {
  /* ── Backgrounds ── */
  --bg-base:         #080D1A;
  --bg-primary:      #0A0F1E;
  --bg-secondary:    #0D1428;
  --bg-card:         #101926;
  --bg-card-hover:   #141E30;
  --bg-elevated:     #182035;
  --bg-glass:        rgba(16, 25, 38, 0.80);
  --bg-glass-light:  rgba(255, 255, 255, 0.03);
  --bg-input:        #0C1220;

  /* ── Brand Palette ── */
  --blue-deep:       #002D7A;
  --blue-mid:        #1A4FBD;
  --blue-light:      #3B7DFF;
  --gold:            #D4AF6A;
  --gold-bright:     #E8CC88;
  --gold-dim:        rgba(212, 175, 106, 0.50);
  --gold-glow:       rgba(212, 175, 106, 0.08);
  --gold-tint:       rgba(212, 175, 106, 0.12);
  --green:           #2DD9A4;
  --green-dim:       rgba(45, 217, 164, 0.12);
  --red:             #F16584;
  --amber:           #F5BE50;

  /* ── Text ── */
  --text-primary:    #EDF2FF;
  --text-secondary:  #8EA3C3;
  --text-muted:      #435272;
  --text-gold:       #D4AF6A;

  /* ── Borders ── */
  --border:          rgba(255, 255, 255, 0.06);
  --border-subtle:   rgba(255, 255, 255, 0.04);
  --border-blue:     rgba(0, 45, 122, 0.50);
  --border-gold:     rgba(212, 175, 106, 0.22);
  --border-glow:     rgba(212, 175, 106, 0.45);
  --border-glass:    rgba(255, 255, 255, 0.07);
  --border-focus:    #D4AF6A;

  /* ── Shadows ── */
  --shadow-xs:       0 1px 4px rgba(0,0,0,0.35);
  --shadow-sm:       0 2px 14px rgba(0,0,0,0.45);
  --shadow-md:       0 4px 28px rgba(0,0,0,0.55);
  --shadow-lg:       0 8px 48px rgba(0,0,0,0.65);
  --shadow-gold:     0 4px 28px rgba(212,175,106,0.18);
  --shadow-blue:     0 4px 24px rgba(0,45,122,0.40);
  --shadow-card:     0 2px 20px rgba(0,0,0,0.50), 0 1px 4px rgba(0,0,0,0.35);

  /* ── Shape ── */
  --r-xs:    5px;
  --r-sm:    9px;
  --r-md:    14px;
  --r-lg:    20px;
  --r-xl:    28px;
  --r-full:  999px;

  /* ── Motion ── */
  --ease:      cubic-bezier(0.4, 0, 0.2, 1);
  --spring:    cubic-bezier(0.34, 1.56, 0.64, 1);
  --dur-xs:    0.10s;
  --dur-sm:    0.18s;
  --dur-md:    0.28s;
  --dur-lg:    0.40s;

  /* ── Typography ── */
  --font-display: 'DM Serif Display', Georgia, serif;
  --font-body:    'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* ══════════════════════════════════════════════════════════════════
   KEYFRAME LIBRARY
══════════════════════════════════════════════════════════════════ */
@keyframes fadeSlideUp {
  from { opacity: 0; transform: translateY(12px) scale(0.98); }
  to   { opacity: 1; transform: translateY(0)    scale(1);    }
}
@keyframes fadeIn {
  from { opacity: 0; }
  to   { opacity: 1; }
}
@keyframes orb-drift {
  0%, 100% { transform: translate(0, 0) scale(1); }
  50%       { transform: translate(14px, -12px) scale(1.10); }
}
@keyframes avatar-pulse {
  0%, 100% { box-shadow: 0 0 0 3px rgba(212,175,106,0.18), var(--shadow-gold); }
  50%       { box-shadow: 0 0 0 7px rgba(212,175,106,0.07), 0 4px 24px rgba(212,175,106,0.38); }
}
@keyframes avatar-pulse-blue {
  0%, 100% { box-shadow: 0 0 0 3px rgba(0,45,122,0.22), var(--shadow-blue); }
  50%       { box-shadow: 0 0 0 7px rgba(0,45,122,0.08), 0 4px 24px rgba(0,45,122,0.50); }
}
@keyframes blink-dot {
  0%, 100% { opacity: 1;   transform: scale(1);   }
  50%       { opacity: 0.6; transform: scale(0.85); }
}
@keyframes typing-bounce {
  0%, 60%, 100% { transform: translateY(0);   opacity: 0.35; }
  30%            { transform: translateY(-7px); opacity: 1;   }
}
@keyframes float {
  0%, 100% { transform: translateY(0);   }
  50%       { transform: translateY(-9px); }
}
@keyframes gold-shimmer {
  0%   { background-position: -200% 0; }
  100% { background-position:  200% 0; }
}
@keyframes pulse-ring {
  0%   { box-shadow: 0 0 0 0   rgba(212,175,106,0.40); }
  70%  { box-shadow: 0 0 0 9px rgba(212,175,106,0);    }
  100% { box-shadow: 0 0 0 0   rgba(212,175,106,0);    }
}
@keyframes msg-in {
  from { opacity: 0; transform: translateY(14px) scale(0.97); }
  to   { opacity: 1; transform: translateY(0)    scale(1);    }
}

/* ══════════════════════════════════════════════════════════════════
   GLOBAL BASE
══════════════════════════════════════════════════════════════════ */
*, *::before, *::after { box-sizing: border-box; }

html, body,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
.main, .stApp {
  font-family: var(--font-body) !important;
  background-color: var(--bg-base) !important;
  color: var(--text-primary) !important;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }

[data-testid="stMain"] > div:first-child {
  padding-top: 0.5rem !important;
}

.block-container {
    max-width: 1100px !important;
    padding-left: 24px !important;
    padding-right: 24px !important;
}
/* ══════════════════════════════════════════════════════════════════
   SIDEBAR
══════════════════════════════════════════════════════════════════ */
[data-testid="stSidebar"],
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #070C18 0%, #090E1C 100%) !important;
  border-right: 1px solid var(--border-glass) !important;
}
[data-testid="stSidebar"] > div,
section[data-testid="stSidebar"] > div {
  padding-top: 1.2rem !important;
}
[data-testid="stSidebarContent"],
section[data-testid="stSidebar"] .block-container {
  padding: 0 0.85rem !important;
  max-width: 100% !important;
}

/* ══════════════════════════════════════════════════════════════════
   HEADER — Vault Banner
══════════════════════════════════════════════════════════════════ */
.header-container,
.vault-header {
  background: linear-gradient(135deg,
    #000F2E 0%,
    #002570 40%,
    #001850 75%,
    #000F2E 100%
  );
  border: 1px solid var(--border-gold);
  border-radius: var(--r-lg);
  padding: 1.4rem 1.85rem 1.35rem;
  margin-bottom: 1rem;
  position: relative;
  overflow: hidden;
  box-shadow: var(--shadow-lg), inset 0 1px 0 rgba(212,175,106,0.12);
  animation: fadeSlideUp var(--dur-lg) var(--ease) both;
}
/* Top accent line */
.header-container::before,
.vault-header::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 2px;
  background: linear-gradient(90deg,
    transparent 0%,
    var(--gold) 40%,
    var(--gold-bright) 60%,
    transparent 100%
  );
}
/* Gold orb — top right */
.header-container::after,
.vault-header::after {
  content: '';
  position: absolute;
  top: -90px; right: -70px;
  width: 300px; height: 300px;
  background: radial-gradient(circle, rgba(212,175,106,0.14) 0%, transparent 65%);
  animation: orb-drift 9s ease-in-out infinite;
  pointer-events: none;
}

.header-container.email-header {
  background: linear-gradient(135deg, #00071E 0%, #001A5C 40%, #000E38 100%);
}

/* ── Header typography ── */
.header-title,
.vault-header-title {
  font-family: var(--font-display) !important;
  font-size: 1.55rem !important;
  font-weight: 400 !important;           /* DM Serif Display is naturally bold */
  color: var(--text-primary) !important;
  margin: 0 0 0.35rem !important;
  letter-spacing: -0.02em;
  text-shadow: 0 2px 24px rgba(212,175,106,0.30);
  position: relative;
}
.header-title span,
.vault-header-title span { color: var(--gold); }

.header-subtitle,
.vault-header-meta {
  font-size: 0.76rem !important;
  color: rgba(212,175,106,0.70) !important;
  margin: 0 !important;
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
  position: relative;
}

/* ── Badges ── */
.platform-badge,
.vault-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.28rem;
  padding: 0.18rem 0.65rem;
  border-radius: var(--r-full);
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}
.slack-badge,
.badge-slack {
  background: rgba(212,175,106,0.15);
  color: var(--gold-bright);
  border: 1px solid rgba(212,175,106,0.28);
}
.email-badge,
.badge-email {
  background: rgba(59,125,255,0.14);
  color: #7FB3FF;
  border: 1px solid rgba(59,125,255,0.28);
}
.status-badge,
.badge-status {
  display: inline-flex;
  align-items: center;
  gap: 0.28rem;
  padding: 0.15rem 0.6rem;
  border-radius: var(--r-full);
  font-size: 0.67rem;
  font-weight: 600;
  background: var(--green-dim);
  color: var(--green);
  border: 1px solid rgba(45,217,164,0.22);
}

/* ══════════════════════════════════════════════════════════════════
   AGENT STATUS BAR
══════════════════════════════════════════════════════════════════ */
.agent-status-container,
.vault-agent-card {
  display: flex;
  align-items: center;
  gap: 1rem;
  background: var(--bg-glass);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 1px solid var(--border-glass);
  border-radius: var(--r-md);
  padding: 0.85rem 1.25rem;
  margin-bottom: 0.85rem;
  box-shadow: var(--shadow-sm);
  transition:
    border-color var(--dur-sm) var(--ease),
    box-shadow   var(--dur-sm) var(--ease);
  animation: fadeSlideUp var(--dur-lg) 0.1s var(--ease) both;
}
.agent-status-container:hover,
.vault-agent-card:hover {
  border-color: var(--border-gold);
  box-shadow: var(--shadow-gold);
}
.agent-status-container.email-agent-status {
  border-color: var(--border-blue);
}
.agent-status-container.email-agent-status:hover {
  border-color: rgba(0,45,122,0.65);
  box-shadow: var(--shadow-blue);
}

/* ── Avatar ── */
.agent-avatar,
.vault-avatar {
  width: 44px; height: 44px;
  border-radius: 50%;
  background: linear-gradient(135deg, #002060 0%, #D4AF6A 100%);
  display: flex; align-items: center; justify-content: center;
  font-family: var(--font-display);
  font-size: 1.1rem;
  color: #fff;
  flex-shrink: 0;
  position: relative;
  animation: avatar-pulse 3.5s ease-in-out infinite;
}
.agent-avatar.email-avatar {
  background: linear-gradient(135deg, #002060 0%, #3B7DFF 100%);
  animation: avatar-pulse-blue 3.5s ease-in-out infinite;
}
/* Online dot */
.agent-avatar::after {
  content: '';
  position: absolute;
  bottom: 1px; right: 1px;
  width: 11px; height: 11px;
  background: var(--green);
  border-radius: 50%;
  border: 2px solid var(--bg-card);
  animation: blink-dot 2.2s ease-in-out infinite;
}

.agent-info h3,
.vault-agent-name {
  margin: 0 0 0.2rem !important;
  font-size: 0.88rem !important;
  font-weight: 600 !important;
  color: var(--text-primary) !important;
  letter-spacing: -0.01em;
}
.agent-status,
.vault-agent-sub {
  font-size: 0.71rem !important;
  color: var(--text-secondary) !important;
  margin: 0 !important;
  display: flex;
  align-items: center;
  gap: 0.42rem;
  flex-wrap: wrap;
}

/* Online dot standalone (used in agent-sub) */
.online-dot {
  display: inline-block;
  width: 7px; height: 7px;
  border-radius: 50%;
  background: var(--green);
  box-shadow: 0 0 6px var(--green);
  animation: blink-dot 2.2s ease-in-out infinite;
}

/* Issue chip */
.issue-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.2rem;
  background: rgba(212,175,106,0.10);
  color: var(--gold);
  border: 1px solid rgba(212,175,106,0.20);
  border-radius: var(--r-full);
  padding: 0.08rem 0.5rem;
  font-size: 0.64rem;
  font-weight: 700;
  letter-spacing: 0.03em;
}

/* ══════════════════════════════════════════════════════════════════
   CHAT LAYOUT
══════════════════════════════════════════════════════════════════ */
.chat-container,
.vault-chat-wrap {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  padding: 0.3rem 0 1rem;
  min-height: 200px;
}

/* ══════════════════════════════════════════════════════════════════
   MESSAGE BUBBLES
══════════════════════════════════════════════════════════════════ */
.message-bubble,
.vault-msg {
    max-width: min(1000px, 90%);
}

.agent-message,
.vault-msg.agent  { align-self: flex-start; }
.user-message,
.vault-msg.user   { align-self: flex-end;   }
.system-message,
.vault-msg.system { align-self: center; max-width: 90%; }

/* Row alignment with mini avatars */
.vault-msg-row {
  display: flex;
  align-items: flex-end;
  gap: 0.55rem;
}
.vault-msg.user .vault-msg-row { flex-direction: row-reverse; }

/* Mini avatars */
.vault-mini-av {
  width: 28px; height: 28px;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 0.63rem;
  font-weight: 800;
  flex-shrink: 0;
  margin-bottom: 2px;
}
.vault-mini-av.agent-av {
  background: linear-gradient(135deg, #002060, #1A4FBD);
  border: 1px solid rgba(212,175,106,0.35);
  color: var(--gold);
}
.vault-mini-av.user-av {
  background: linear-gradient(135deg, #1A2540, #2A3D60);
  border: 1px solid rgba(255,255,255,0.08);
  color: var(--text-secondary);
}

/* Sender label */
.vault-sender-label {
  font-size: 0.62rem;
  font-weight: 700;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  margin-bottom: 0.2rem;
  padding-left: 0.18rem;
  color: var(--text-muted);
}
.vault-msg.agent .vault-sender-label { color: var(--gold); }
.vault-msg.user  .vault-sender-label {
  color: #6BA3FF;
  text-align: right;
  padding-right: 0.18rem;
  padding-left: 0;
}

/* ── Bubble surfaces ── */
.message-content,
.vault-bubble {
  padding: 0.8rem 1.1rem;
  font-size: 0.865rem;
  line-height: 1.65;
  word-wrap: break-word;
  white-space: pre-wrap;
  position: relative;
}

/* Agent bubble — glass card */
.agent-bubble {
  background: var(--bg-glass);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  border: 1px solid var(--border-glass);
  color: var(--text-primary);
  /* Aligned left: sharp top-left corner */
  border-radius: 3px var(--r-lg) var(--r-lg) var(--r-lg);
  box-shadow: var(--shadow-sm), inset 0 1px 0 rgba(255,255,255,0.04);
  transition: border-color var(--dur-sm) var(--ease);
}
.agent-bubble:hover { border-color: var(--border-gold); }

/* User bubble — Slack / gold theme */
.user-bubble {
  background: linear-gradient(135deg,
    #A87B10 0%,
    #C8992A 35%,
    #D4AF6A 70%,
    #E8CC88 100%
  );
  color: #0A0E1A;
  font-weight: 600;
  /* Aligned right: sharp top-right corner */
  border-radius: var(--r-lg) 3px var(--r-lg) var(--r-lg);
  box-shadow: 0 4px 20px rgba(212,175,106,0.28),
              inset 0 1px 0 rgba(255,255,255,0.22);
}

/* User bubble — Email / blue theme */
.user-bubble.email-user-bubble {
  background: linear-gradient(135deg,
    #001E60 0%,
    #002D90 40%,
    #1A50D0 80%,
    #3B7DFF 100%
  );
  color: #EDF2FF;
  font-weight: 500;
  box-shadow: 0 4px 20px rgba(0,45,144,0.38),
              inset 0 1px 0 rgba(255,255,255,0.12);
}

/* System bubble */
.system-bubble {
  background: rgba(45,217,164,0.06);
  border: 1px solid rgba(45,217,164,0.18);
  color: #78E8C8;
  border-radius: var(--r-md);
  text-align: center;
  font-style: italic;
  font-size: 0.78rem;
  padding: 0.5rem 1rem;
}

/* ── Timestamps ── */
.message-time,
.vault-ts {
  font-size: 0.63rem;
  color: var(--text-muted);
  margin-top: 0.28rem;
  padding: 0 0.22rem;
  display: flex;
  align-items: center;
  gap: 0.3rem;
}
.user-message  .message-time,
.vault-msg.user .vault-ts { justify-content: flex-end; }

.vault-tick { color: #6BA3FF; font-size: 0.68rem; }
.vault-dot  { color: var(--gold); font-size: 0.52rem; }

/* ══════════════════════════════════════════════════════════════════
   TYPING INDICATOR
══════════════════════════════════════════════════════════════════ */
.typing-indicator,
.vault-typing {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 0.7rem 1rem;
  background: var(--bg-glass);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 1px solid var(--border-glass);
  border-radius: 3px var(--r-lg) var(--r-lg) var(--r-lg);
  width: fit-content;
}
.typing-dot,
.vault-typing span {
  display: inline-block;
  width: 7px; height: 7px;
  border-radius: 50%;
  background: var(--gold-dim);
}
.typing-dot:nth-child(1),
.vault-typing span:nth-child(1) { animation: typing-bounce 1.25s 0.00s ease-in-out infinite; }
.typing-dot:nth-child(2),
.vault-typing span:nth-child(2) { animation: typing-bounce 1.25s 0.15s ease-in-out infinite; }
.typing-dot:nth-child(3),
.vault-typing span:nth-child(3) { animation: typing-bounce 1.25s 0.30s ease-in-out infinite; }

/* ══════════════════════════════════════════════════════════════════
   INPUT BAR
══════════════════════════════════════════════════════════════════ */
.input-container {
  background: var(--bg-glass);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border: 1px solid var(--border-glass);
  border-radius: var(--r-xl);
  padding: 0.65rem 1rem;
  margin-top: 1.1rem;
  box-shadow: var(--shadow-md), inset 0 1px 0 rgba(255,255,255,0.03);
  transition:
    border-color var(--dur-sm) var(--ease),
    box-shadow   var(--dur-sm) var(--ease);
}
.input-container:focus-within {
  border-color: var(--border-glow);
  box-shadow: var(--shadow-md),
              0 0 0 3px rgba(212,175,106,0.07),
              inset 0 1px 0 rgba(255,255,255,0.05);
}

/* ── Streamlit chat input ── */
div[data-testid="stChatInput"],
[data-testid="stChatInputContainer"] {
  background: var(--bg-glass) !important;
  border: 1px solid var(--border-glass) !important;
  border-radius: var(--r-xl) !important;
  backdrop-filter: blur(18px) !important;
  transition: border-color var(--dur-sm) var(--ease),
              box-shadow   var(--dur-sm) var(--ease) !important;
}
div[data-testid="stChatInput"]:focus-within,
[data-testid="stChatInputContainer"]:focus-within {
  border-color: var(--border-glow) !important;
  box-shadow: 0 0 0 3px rgba(212,175,106,0.08) !important;
}
div[data-testid="stChatInput"] textarea {
  font-family: var(--font-body) !important;
  font-size: 0.875rem !important;
  color: var(--text-primary) !important;
  caret-color: var(--gold) !important;
}

/* ══════════════════════════════════════════════════════════════════
   STREAMLIT COMPONENT OVERRIDES
══════════════════════════════════════════════════════════════════ */

/* ── All buttons ── */
[data-testid="stButton"] > button,
div[data-testid="stButton"] > button {
  font-family: var(--font-body) !important;
  font-weight: 500 !important;
  font-size: 0.80rem !important;
  border-radius: var(--r-sm) !important;
  letter-spacing: 0.01em !important;
  transition: all var(--dur-sm) var(--ease) !important;
  border: 1px solid var(--border-glass) !important;
  background: var(--bg-elevated) !important;
  color: var(--text-secondary) !important;
}
[data-testid="stButton"] > button:hover,
div[data-testid="stButton"] > button:hover {
  border-color: var(--border-gold) !important;
  color: var(--gold) !important;
  background: var(--gold-glow) !important;
  transform: translateY(-1px) !important;
}
[data-testid="stButton"] > button:active,
div[data-testid="stButton"] > button:active {
  transform: translateY(0) scale(0.98) !important;
}
[data-testid="stButton"] > button:disabled,
div[data-testid="stButton"] > button:disabled {
  background: var(--gold-tint) !important;
  border-color: rgba(212,175,106,0.28) !important;
  color: var(--gold) !important;
  opacity: 1 !important;
  cursor: default !important;
}

/* Primary */
[data-testid="stButton"] > button[kind="primary"] {
  background: linear-gradient(135deg, #002260, #1A4BD0) !important;
  border-color: rgba(59,125,255,0.35) !important;
  color: #C8DFFF !important;
}
[data-testid="stButton"] > button[kind="primary"]:hover {
  background: linear-gradient(135deg, #002D7A, #2660E8) !important;
  border-color: rgba(59,125,255,0.55) !important;
  color: #fff !important;
  box-shadow: var(--shadow-blue) !important;
}

/* Secondary */
[data-testid="stButton"] > button[kind="secondary"] {
  background: var(--bg-glass) !important;
  border-color: var(--border-glass) !important;
  color: var(--text-secondary) !important;
}
[data-testid="stButton"] > button[kind="secondary"]:hover {
  border-color: var(--border-gold) !important;
  color: var(--text-primary) !important;
  background: var(--bg-card) !important;
}

/* ── Form submit (round gold send button) ── */
[data-testid="stFormSubmitButton"] > button {
  width: 42px !important;
  height: 42px !important;
  min-height: 42px !important;
  border-radius: 50% !important;
  padding: 0 !important;
  font-size: 1rem !important;
  font-weight: 700 !important;
  background: linear-gradient(135deg, #B8940A, #D4AF6A, #E8CC88) !important;
  color: #0A0E1A !important;
  border: none !important;
  box-shadow: 0 3px 16px rgba(212,175,106,0.40) !important;
  transition: all 0.18s var(--spring) !important;
}
[data-testid="stFormSubmitButton"] > button:hover {
  transform: translateY(-2px) scale(1.09) !important;
  box-shadow: 0 6px 26px rgba(212,175,106,0.55) !important;
}
[data-testid="stFormSubmitButton"] > button:active {
  transform: scale(0.93) !important;
}

/* ── Text input ── */
[data-testid="stTextInput"] > div > div > input,
div[data-testid="stTextInput"] input {
  background: var(--bg-input) !important;
  border: 1px solid var(--border-glass) !important;
  border-radius: var(--r-md) !important;
  color: var(--text-primary) !important;
  font-family: var(--font-body) !important;
  font-size: 0.86rem !important;
  padding: 0.6rem 1rem !important;
  transition: all var(--dur-sm) var(--ease) !important;
  caret-color: var(--gold) !important;
}
[data-testid="stTextInput"] > div > div > input::placeholder,
div[data-testid="stTextInput"] input::placeholder {
  color: var(--text-muted) !important;
  font-style: italic;
}
[data-testid="stTextInput"] > div > div > input:focus,
div[data-testid="stTextInput"] input:focus {
  border-color: var(--gold-dim) !important;
  box-shadow: 0 0 0 3px rgba(212,175,106,0.09) !important;
  background: var(--bg-card) !important;
  outline: none !important;
}

/* ── Textarea ── */
[data-testid="stTextArea"] > div > div > textarea,
div[data-testid="stTextArea"] textarea {
  background: var(--bg-input) !important;
  border: 1px solid var(--border-glass) !important;
  border-radius: var(--r-md) !important;
  color: var(--text-primary) !important;
  font-family: var(--font-body) !important;
  font-size: 0.84rem !important;
  transition: border-color var(--dur-sm) var(--ease) !important;
  caret-color: var(--gold) !important;
}
[data-testid="stTextArea"] > div > div > textarea:focus,
div[data-testid="stTextArea"] textarea:focus {
  border-color: var(--gold-dim) !important;
  box-shadow: 0 0 0 3px rgba(212,175,106,0.08) !important;
}

/* ── Expanders ── */
[data-testid="stExpander"],
div[data-testid="stExpander"] {
  background: var(--bg-glass) !important;
  border: 1px solid var(--border-glass) !important;
  border-radius: var(--r-md) !important;
  backdrop-filter: blur(10px) !important;
  transition: border-color var(--dur-sm) var(--ease) !important;
}
[data-testid="stExpander"]:hover,
div[data-testid="stExpander"]:hover {
  border-color: var(--border-gold) !important;
}
[data-testid="stExpander"] summary,
div[data-testid="stExpander"] summary {
  color: var(--text-secondary) !important;
  font-size: 0.80rem !important;
  font-family: var(--font-body) !important;
  font-weight: 500 !important;
}

/* ── Selectbox ── */
[data-testid="stSelectbox"] > div > div,
[data-baseweb="select"] {
  background: var(--bg-card) !important;
  border-color: var(--border-glass) !important;
  border-radius: var(--r-sm) !important;
  color: var(--text-primary) !important;
  font-family: var(--font-body) !important;
}

/* ── Alerts ── */
[data-testid="stAlert"],
div[data-testid="stAlert"] {
  border-radius: var(--r-md) !important;
  border: none !important;
  font-size: 0.80rem !important;
  font-family: var(--font-body) !important;
}
[data-testid="stAlert"][kind="success"] {
  background: rgba(45,217,164,0.07) !important;
  border: 1px solid rgba(45,217,164,0.18) !important;
  color: #78E8C8 !important;
}
[data-testid="stAlert"][kind="warning"] {
  background: rgba(245,190,80,0.07) !important;
  border: 1px solid rgba(245,190,80,0.18) !important;
  color: var(--amber) !important;
}
[data-testid="stAlert"][kind="error"] {
  background: rgba(241,101,132,0.07) !important;
  border: 1px solid rgba(241,101,132,0.18) !important;
  color: var(--red) !important;
}
[data-testid="stAlert"][kind="info"] {
  background: rgba(59,125,255,0.07) !important;
  border: 1px solid rgba(59,125,255,0.18) !important;
  color: #7FB3FF !important;
}

/* ── Metrics ── */
div[data-testid="stMetric"] {
  background: var(--bg-elevated);
  border: 1px solid var(--border-glass);
  border-radius: var(--r-sm);
  padding: 0.6rem 0.85rem;
}
div[data-testid="stMetric"] label {
  color: var(--text-muted) !important;
  font-size: 0.68rem !important;
  font-family: var(--font-body) !important;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}
div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
  color: var(--gold) !important;
  font-weight: 700 !important;
  font-size: 1.3rem !important;
}

/* ── Sidebar typography ── */
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
  color: var(--text-primary) !important;
  font-family: var(--font-body) !important;
  font-weight: 600 !important;
  letter-spacing: -0.01em;
}
[data-testid="stSidebar"] .stMarkdown p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] .stCaption {
  color: var(--text-secondary) !important;
  font-size: 0.80rem !important;
}

/* Caption */
[data-testid="stCaptionContainer"] {
  color: var(--text-muted) !important;
  font-size: 0.73rem !important;
}

/* ── Checkbox ── */
[data-testid="stCheckbox"] > label {
  font-size: 0.81rem !important;
  color: var(--text-secondary) !important;
  font-weight: 500 !important;
  gap: 0.4rem !important;
  font-family: var(--font-body) !important;
}
[data-testid="stCheckbox"] input[type="checkbox"] {
  accent-color: var(--gold) !important;
  width: 15px !important;
  height: 15px !important;
}

/* ── File uploader ── */
[data-testid="stFileUploader"] {
  background: var(--bg-glass) !important;
  border: 1px dashed var(--border-glass) !important;
  border-radius: var(--r-md) !important;
  transition: border-color var(--dur-sm) var(--ease) !important;
}
[data-testid="stFileUploader"]:hover {
  border-color: var(--border-gold) !important;
}
[data-testid="stFileUploaderDropzone"] { padding: 0.5rem !important; }
[data-testid="stFileUploaderDropzoneInstructions"] > div {
  font-size: 0.76rem !important;
  color: var(--text-muted) !important;
}

/* ── Spinner ── */
[data-testid="stSpinner"] > div,
[data-testid="stSpinner"] {
  border-top-color: var(--gold) !important;
  color: var(--gold) !important;
}

/* ── Divider ── */
hr {
  border: none !important;
  border-top: 1px solid var(--border-subtle) !important;
  margin: 0.85rem 0 !important;
}

/* ══════════════════════════════════════════════════════════════════
   VAULT SIDEBAR COMPONENTS
══════════════════════════════════════════════════════════════════ */

/* Section label */
.vault-section-label {
  font-size: 0.62rem;
  font-weight: 700;
  letter-spacing: 0.10em;
  text-transform: uppercase;
  color: var(--text-muted);
  padding: 0.12rem 0;
  margin-bottom: 0.5rem;
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  gap: 0.35rem;
}

/* Info pills */
.vault-info-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.42rem;
  background: var(--bg-elevated);
  border: 1px solid var(--border-glass);
  border-radius: var(--r-sm);
  padding: 0.42rem 0.75rem;
  font-size: 0.76rem;
  color: var(--text-secondary);
  width: 100%;
  margin-bottom: 0.4rem;
  transition: border-color var(--dur-sm) var(--ease);
}
.vault-info-pill:hover { border-color: var(--border-gold); }
.vault-info-pill strong { color: var(--text-primary); margin-left: auto; }

/* Calculator tip */
.vault-calc-tip {
  background: linear-gradient(135deg,
    rgba(212,175,106,0.07),
    rgba(212,175,106,0.02)
  );
  border: 1px solid rgba(212,175,106,0.22);
  border-left: 3px solid var(--gold);
  border-radius: var(--r-sm);
  padding: 0.6rem 0.85rem;
  margin-bottom: 0.5rem;
  font-size: 0.77rem;
  color: var(--text-secondary);
  line-height: 1.5;
}
.vault-calc-tip strong { color: var(--gold); }

/* ── FAQ buttons ── */

.vault-faq-btn div[data-testid="stButton"] > button,
.vault-faq-btn button {
  text-align: left !important;
  justify-content: flex-start !important;
  font-size: 0.76rem !important;
  padding: 0.42rem 0.75rem !important;
  transition: all var(--dur-sm) var(--ease),
              padding-left var(--dur-sm) var(--ease) !important;
}
.vault-faq-btn div[data-testid="stButton"] > button:hover,
.vault-faq-btn button:hover {
  padding-left: 1.05rem !important;
}


/* ── Sidebar tabs ── */
.sidebar-tabs,
.vault-tabs {
  display: flex;
  gap: 0.4rem;
  margin-bottom: 0.65rem;
}

/* ══════════════════════════════════════════════════════════════════
   RAG INSPECTOR
══════════════════════════════════════════════════════════════════ */
.rag-chunk-card {
  background: rgba(255,255,255,0.02);
  border: 1px solid var(--border-glass);
  border-radius: var(--r-sm);
  padding: 0.6rem 0.75rem;
  margin-bottom: 0.4rem;
  font-size: 0.72rem;
  color: var(--text-secondary);
  line-height: 1.5;
}
.rag-score-bar {
  height: 3px;
  border-radius: 2px;
  margin: 0.3rem 0;
  transition: width 0.4s var(--ease);
}

/* ══════════════════════════════════════════════════════════════════
   WELCOME / EMPTY STATE
══════════════════════════════════════════════════════════════════ */
.welcome-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 2.8rem 2.2rem;
  background: var(--bg-glass);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 1px solid var(--border-glass);
  border-radius: var(--r-xl);
  margin: 1rem 0;
  animation: fadeSlideUp var(--dur-md) var(--ease);
}
.welcome-icon {
  font-size: 2.6rem;
  margin-bottom: 0.8rem;
  animation: float 4.5s ease-in-out infinite;
}
.welcome-title {
  font-family: var(--font-display);
  font-size: 1.2rem;
  color: var(--text-primary);
  margin-bottom: 0.4rem;
}
.welcome-sub {
  font-size: 0.82rem;
  color: var(--text-secondary);
  line-height: 1.65;
  max-width: 380px;
}

/* ══════════════════════════════════════════════════════════════════
   VOICE SECTION
══════════════════════════════════════════════════════════════════ */
.voice-section-label {
  font-size: 0.65rem;
  color: var(--text-muted);
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  margin-bottom: 0.4rem;
}

/* ══════════════════════════════════════════════════════════════════
   SCROLLBAR
══════════════════════════════════════════════════════════════════ */
::-webkit-scrollbar       { width: 4px; height: 4px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb {
  background: rgba(212,175,106,0.25);
  border-radius: var(--r-full);
}
::-webkit-scrollbar-thumb:hover {
  background: rgba(212,175,106,0.50);
}

/* ══════════════════════════════════════════════════════════════════
   RESPONSIVE
══════════════════════════════════════════════════════════════════ */
@media (max-width: 768px) {
  .header-title,
  .vault-header-title     { font-size: 1.2rem !important; }
  .message-bubble,
  .vault-msg              { max-width: 91%; }
  .input-container        { padding: 0.5rem 0.75rem; border-radius: var(--r-lg); }
  .header-container,
  .vault-header           { padding: 1rem 1.2rem; }
  .agent-status-container,
  .vault-agent-card       { padding: 0.7rem 1rem; }
  .block-container        { padding: 0.4rem !important; }
}
```

# main\ui_components.py

```py
import os
import streamlit as st
from datetime import datetime
import re as _re
try:
    from calculator import render_calculator_sidebar
    _CALCULATOR_AVAILABLE = True
except ImportError:
    _CALCULATOR_AVAILABLE = False

# ────────────────────────────────────────────────
# CSS — Vault Design System
# ────────────────────────────────────────────────
_VAULT_CSS = """
/* ── Google Fonts ─────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400&display=swap');

/* ── Design Tokens ────────────────────────────── */
:root {
  --bg-base:      #0A0F1E;
  --bg-card:      #111827;
  --bg-elevated:  #1A2235;
  --bg-input:     #0F1729;
  --border:       #1E293B;
  --border-focus: #D4AF6A;

  --gold:         #D4AF6A;
  --gold-dim:     rgba(212,175,106,0.15);
  --gold-glow:    rgba(212,175,106,0.08);
  --blue:         #4F8EF7;
  --blue-dim:     rgba(79,142,247,0.12);
  --green:        #34D399;
  --red:          #F87171;
  --amber:        #FBBF24;

  --text-primary:   #E2E8F0;
  --text-secondary: #94A3B8;
  --text-muted:     #475569;

  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 16px;
  --radius-xl: 24px;

  --shadow-card: 0 4px 24px rgba(0,0,0,0.4), 0 1px 4px rgba(0,0,0,0.3);
  --shadow-gold: 0 0 24px rgba(212,175,106,0.12);

  --font-display: 'DM Serif Display', Georgia, serif;
  --font-body:    'DM Sans', -apple-system, sans-serif;

  --transition: 200ms cubic-bezier(0.4,0,0.2,1);
}

/* ── Global Reset ─────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; }

html, body, .stApp {
  background-color: var(--bg-base) !important;
  font-family: var(--font-body) !important;
  color: var(--text-primary) !important;
  -webkit-font-smoothing: antialiased;
}

/* Hide Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1rem !important; max-width: 900px !important; }

/* ── Keyframes ────────────────────────────────── */
@keyframes fadeSlideUp {
  from { opacity: 0; transform: translateY(10px); }
  to   { opacity: 1; transform: translateY(0); }
}
@keyframes fadeIn {
  from { opacity: 0; }
  to   { opacity: 1; }
}
@keyframes typingDot {
  0%, 80%, 100% { transform: translateY(0); opacity: 0.4; }
  40%           { transform: translateY(-5px); opacity: 1; }
}
@keyframes shimmer {
  0%   { background-position: -200% 0; }
  100% { background-position: 200% 0; }
}
@keyframes pulse-ring {
  0%   { box-shadow: 0 0 0 0 rgba(212,175,106,0.35); }
  70%  { box-shadow: 0 0 0 8px rgba(212,175,106,0); }
  100% { box-shadow: 0 0 0 0 rgba(212,175,106,0); }
}

/* ── Header ───────────────────────────────────── */
.vault-header {
  background: linear-gradient(135deg, #0D1628 0%, #111827 60%, #0A1020 100%);
  border: 1px solid var(--border);
  border-bottom: 1px solid rgba(212,175,106,0.2);
  border-radius: var(--radius-lg);
  padding: 1.25rem 1.75rem;
  margin-bottom: 1rem;
  position: relative;
  overflow: hidden;
  animation: fadeSlideUp 0.4s ease both;
}
.vault-header::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 2px;
  background: linear-gradient(90deg, transparent, var(--gold), transparent);
}
.vault-header-title {
  font-family: var(--font-display);
  font-size: 1.35rem;
  color: var(--text-primary);
  margin: 0 0 0.4rem;
  letter-spacing: -0.01em;
}
.vault-header-title span { color: var(--gold); }
.vault-header-meta {
  font-size: 0.72rem;
  color: var(--text-muted);
  display: flex;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
}
.vault-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.2rem 0.65rem;
  border-radius: 999px;
  font-size: 0.68rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.badge-slack  { background: var(--blue-dim); color: var(--blue); border: 1px solid rgba(79,142,247,0.25); }
.badge-email  { background: var(--gold-dim); color: var(--gold); border: 1px solid rgba(212,175,106,0.25); }
.badge-status { background: rgba(52,211,153,0.1); color: var(--green); border: 1px solid rgba(52,211,153,0.2); }

/* ── Agent Status Card ────────────────────────── */
.vault-agent-card {
  display: flex;
  align-items: center;
  gap: 1rem;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 0.9rem 1.2rem;
  margin-bottom: 0.75rem;
  animation: fadeSlideUp 0.4s 0.1s ease both;
}
.vault-avatar {
  width: 42px; height: 42px;
  border-radius: 50%;
  border: 1.5px solid var(--gold);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-display);
  font-size: 1.1rem;
  color: var(--gold);
  flex-shrink: 0;
  animation: pulse-ring 2.5s ease-out infinite;
}
.vault-agent-name {
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0 0 0.2rem;
}
.vault-agent-sub {
  font-size: 0.72rem;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}
.online-dot {
  display: inline-block;
  width: 7px; height: 7px;
  border-radius: 50%;
  background: var(--green);
  box-shadow: 0 0 6px var(--green);
  animation: pulse-ring 2s ease-out infinite;
}
.issue-chip {
  background: var(--gold-dim);
  color: var(--gold);
  border: 1px solid rgba(212,175,106,0.2);
  border-radius: 999px;
  padding: 0.1rem 0.5rem;
  font-size: 0.65rem;
  font-weight: 700;
}

/* ── Chat Container ───────────────────────────── */
.vault-chat-wrap {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  padding: 0.5rem 0;
}

/* ── Message Bubbles ──────────────────────────── */
.vault-msg {
  display: flex;
  flex-direction: column;
  max-width: 78%;
  animation: fadeSlideUp 0.3s ease both;
}
.vault-msg.agent { align-self: flex-start; }
.vault-msg.user  { align-self: flex-end; }
.vault-msg.system { align-self: center; max-width: 90%; }

/* Row with avatar */
.vault-msg-row {
  display: flex;
  align-items: flex-end;
  gap: 0.55rem;
}
.vault-msg.user .vault-msg-row { flex-direction: row-reverse; }

/* Mini avatars in chat */
.vault-mini-av {
  width: 28px; height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.65rem;
  font-weight: 800;
  flex-shrink: 0;
  margin-bottom: 2px;
}
.vault-mini-av.agent-av {
  background: linear-gradient(135deg, #0B2060, #1a3a8f);
  border: 1px solid rgba(212,175,106,0.4);
  color: var(--gold);
}
.vault-mini-av.user-av {
  background: linear-gradient(135deg, #1E293B, #334155);
  border: 1px solid rgba(255,255,255,0.08);
  color: var(--text-secondary);
}

/* Bubble surfaces */
.vault-bubble {
  padding: 0.7rem 1rem;
  border-radius: var(--radius-md);
  font-size: 0.855rem;
  line-height: 1.6;
  word-break: break-word;
}
.agent-bubble {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-bottom-left-radius: var(--radius-sm);
  color: var(--text-primary);
}
.user-bubble {
  background: linear-gradient(135deg, #0F2460, #162E78);
  border: 1px solid rgba(79,142,247,0.2);
  border-bottom-right-radius: var(--radius-sm);
  color: #E8EFFF;
}
.system-bubble {
  background: rgba(212,175,106,0.06);
  border: 1px solid rgba(212,175,106,0.15);
  border-radius: var(--radius-md);
  color: var(--text-secondary);
  font-size: 0.78rem;
  text-align: center;
  padding: 0.5rem 1rem;
}

/* Sender label */
.vault-sender-label {
  font-size: 0.63rem;
  font-weight: 700;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  margin-bottom: 0.22rem;
  padding-left: 0.2rem;
}
.vault-msg.agent .vault-sender-label { color: var(--gold); }
.vault-msg.user  .vault-sender-label { color: var(--blue); text-align: right; padding-right: 0.2rem; }

/* Timestamp */
.vault-ts {
  font-size: 0.62rem;
  color: var(--text-muted);
  margin-top: 0.25rem;
  padding: 0 0.2rem;
  display: flex;
  align-items: center;
  gap: 0.3rem;
}
.vault-msg.user .vault-ts { justify-content: flex-end; }
.vault-tick { color: var(--blue); font-size: 0.7rem; }
.vault-dot  { color: var(--gold); font-size: 0.55rem; }

/* Typing indicator */
.vault-typing {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 0.65rem 1rem;
}
.vault-typing span {
  display: inline-block;
  width: 7px; height: 7px;
  border-radius: 50%;
  background: var(--gold);
  opacity: 0.4;
}
.vault-typing span:nth-child(1) { animation: typingDot 1.2s 0.0s ease-in-out infinite; }
.vault-typing span:nth-child(2) { animation: typingDot 1.2s 0.2s ease-in-out infinite; }
.vault-typing span:nth-child(3) { animation: typingDot 1.2s 0.4s ease-in-out infinite; }

/* ── Sidebar ──────────────────────────────────── */
section[data-testid="stSidebar"] {
  background: var(--bg-card) !important;
  border-right: 1px solid var(--border) !important;
}
section[data-testid="stSidebar"] .block-container {
  padding: 1.25rem 1rem !important;
  max-width: 100% !important;
}

/* Sidebar section divider */
.vault-sidebar-section {
  margin: 0.5rem 0;
}
.vault-section-label {
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #8FA8CC;
  padding: 0.15rem 0;
  margin-bottom: 0.5rem;
  border-bottom: 1px solid rgba(255,255,255,0.07);
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

/* Sidebar buttons */
div[data-testid="stButton"] > button {
  font-family: var(--font-body) !important;
  font-size: 0.8rem !important;
  font-weight: 500 !important;
  border-radius: var(--radius-sm) !important;
  transition: all var(--transition) !important;
  border: 1px solid var(--border) !important;
  background: var(--bg-elevated) !important;
  color: var(--text-secondary) !important;
}
div[data-testid="stButton"] > button:hover {
  border-color: var(--gold) !important;
  color: var(--gold) !important;
  background: var(--gold-glow) !important;
}
div[data-testid="stButton"] > button[kind="primary"] {
  background: linear-gradient(135deg, #0F2460, #162E78) !important;
  border-color: rgba(79,142,247,0.4) !important;
  color: #C8D8FF !important;
}
div[data-testid="stButton"] > button:disabled {
  background: var(--gold-dim) !important;
  border-color: rgba(212,175,106,0.3) !important;
  color: var(--gold) !important;
  opacity: 1 !important;
}

/* Inputs */
div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea {
  background: var(--bg-input) !important;
  border: 1px solid var(--border) !important;
  border-radius: var(--radius-sm) !important;
  color: var(--text-primary) !important;
  font-family: var(--font-body) !important;
  font-size: 0.83rem !important;
  transition: border-color var(--transition) !important;
}
div[data-testid="stTextInput"] input:focus,
div[data-testid="stTextArea"] textarea:focus {
  border-color: var(--gold) !important;
  box-shadow: 0 0 0 2px var(--gold-dim) !important;
}

/* Chat input bar */
div[data-testid="stChatInput"] {
  background: var(--bg-card) !important;
  border: 1px solid var(--border) !important;
  border-radius: var(--radius-lg) !important;
}
div[data-testid="stChatInput"]:focus-within {
  border-color: var(--gold) !important;
  box-shadow: 0 0 0 2px var(--gold-dim) !important;
}
div[data-testid="stChatInput"] textarea {
  font-family: var(--font-body) !important;
  font-size: 0.88rem !important;
  color: var(--text-primary) !important;
}

/* Metrics */
div[data-testid="stMetric"] {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.6rem 0.8rem;
}
div[data-testid="stMetric"] label { color: var(--text-muted) !important; font-size: 0.7rem !important; }
div[data-testid="stMetric"] div[data-testid="stMetricValue"] { color: var(--gold) !important; font-weight: 700 !important; }

/* Expanders */
div[data-testid="stExpander"] {
  background: var(--bg-elevated) !important;
  border: 1px solid var(--border) !important;
  border-radius: var(--radius-sm) !important;
}
div[data-testid="stExpander"] summary { color: var(--text-secondary) !important; font-size: 0.8rem !important; }

/* Info/success/warning/error banners */
div[data-testid="stAlert"] {
  border-radius: var(--radius-sm) !important;
  font-size: 0.8rem !important;
}

/* Divider */
hr { border-color: var(--border) !important; margin: 0.75rem 0 !important; }

/* Scrollbar */
::-webkit-scrollbar { width: 4px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }
::-webkit-scrollbar-thumb:hover { background: var(--text-muted); }

/* ── Info pills ────────────────────────────────── */
.vault-info-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.45rem 0.75rem;
  font-size: 0.77rem;
  color: #B0C4DE;
  width: 100%;
  margin-bottom: 0.4rem;
}
.vault-info-pill strong { color: var(--text-primary); margin-left: auto; }

/* ── Calculator tip banner ─────────────────────── */
.vault-calc-tip {
  background: linear-gradient(135deg, rgba(212,175,106,0.08), rgba(212,175,106,0.03));
  border: 1px solid rgba(212,175,106,0.25);
  border-left: 3px solid var(--gold);
  border-radius: var(--radius-sm);
  padding: 0.65rem 0.85rem;
  margin-bottom: 0.5rem;
  font-size: 0.78rem;
  color: var(--text-secondary);
}
.vault-calc-tip strong { color: var(--gold); }

/* ── RAG Inspector ─────────────────────────────── */
.rag-chunk-card {
  background: rgba(255,255,255,0.02);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 0.6rem 0.75rem;
  margin-bottom: 0.4rem;
  font-size: 0.73rem;
  color: var(--text-secondary);
  line-height: 1.5;
}
.rag-score-bar {
  height: 3px;
  border-radius: 2px;
  margin: 0.35rem 0;
  transition: width 0.4s ease;
}

/* ── FAQ panel ─────────────────────────────────── */
.vault-faq-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.35rem;
  margin-top: 0.4rem;
}
.vault-faq-item {
  display: flex;
  align-items: flex-start;
  gap: 0.4rem;
  background: var(--bg-elevated);
  border: 1px solid rgba(255,255,255,0.06);
  border-radius: var(--radius-sm);
  padding: 0.5rem 0.6rem;
  cursor: pointer;
  transition: all var(--transition);
  text-decoration: none;
}
.vault-faq-item:hover {
  border-color: var(--gold);
  background: rgba(212,175,106,0.07);
}
.vault-faq-icon {
  font-size: 0.9rem;
  flex-shrink: 0;
  margin-top: 1px;
}
.vault-faq-text {
  font-size: 0.72rem;
  color: #A8BEDB;
  line-height: 1.35;
  font-weight: 500;
}
.vault-faq-item:hover .vault-faq-text { color: var(--gold); }

/* Streamlit FAQ buttons override */
.vault-faq-btn {
  margin: 0;
  padding: 0;
}
.vault-faq-btn div[data-testid="stButton"] {
  margin: 0 !important;
  padding: 0 !important;
}
.vault-faq-btn div[data-testid="stButton"] > button {
  margin: 0 0 3px 0 !important;
  padding: 0.42rem 0.65rem !important;
  text-align: left !important;
  justify-content: flex-start !important;
  font-size: 0.73rem !important;
  line-height: 1.35 !important;
  height: auto !important;
  min-height: 0 !important;
  white-space: normal !important;
  color: #A8BEDB !important;
  background: var(--bg-elevated) !important;
  border: 1px solid rgba(255,255,255,0.06) !important;
}
.vault-faq-btn div[data-testid="stButton"] > button:hover {
  border-color: var(--gold) !important;
  color: var(--gold) !important;
  background: rgba(212,175,106,0.07) !important;
  padding-left: 0.9rem !important;
}

/* ── Email form / save button ────────────────────── */
.vault-email-form {
  background: var(--bg-elevated);
  border: 1px solid rgba(255,255,255,0.07);
  border-radius: var(--radius-md);
  padding: 0.75rem 0.85rem 0.6rem;
  margin-bottom: 0.5rem;
}
.vault-email-form label {
  font-size: 0.7rem !important;
  font-weight: 700 !important;
  letter-spacing: 0.06em !important;
  text-transform: uppercase !important;
  color: #8FA8CC !important;
  margin-bottom: 0.35rem !important;
  display: block;
}
/* Save email button — full-width gold */
.vault-email-form [data-testid="stFormSubmitButton"] > button,
div[data-testid="stFormSubmitButton"] > button {
  width: 100% !important;
  border-radius: var(--radius-sm) !important;
  background: linear-gradient(135deg, #B8940A, #D4AF6A) !important;
  color: #0A0E1A !important;
  border: none !important;
  font-weight: 700 !important;
  font-size: 0.78rem !important;
  letter-spacing: 0.05em !important;
  padding: 0.5rem 1rem !important;
  margin-top: 0.45rem !important;
  box-shadow: 0 2px 12px rgba(212,175,106,0.3) !important;
  transition: all var(--transition) !important;
}
div[data-testid="stFormSubmitButton"] > button:hover {
  background: linear-gradient(135deg, #C8A020, #E8CC88) !important;
  box-shadow: 0 4px 18px rgba(212,175,106,0.45) !important;
  transform: translateY(-1px) !important;
}

/* ── Responsive ────────────────────────────────── */
@media (max-width: 768px) {
  .vault-msg { max-width: 90%; }
  .vault-header-title { font-size: 1.1rem; }
  .block-container { padding: 0.5rem !important; }
  .vault-faq-grid { grid-template-columns: 1fr; }
}
"""


def load_custom_css():
    """Inject the Vault design system CSS."""
    _dir = os.path.dirname(os.path.abspath(__file__))
    css_file = os.path.join(_dir, "styles.css")
    if not os.path.exists(css_file):
        css_file = os.path.join(os.path.dirname(_dir), "styles.css")

    if os.path.exists(css_file):
        with open(css_file, 'r', encoding='utf-8') as f:
            external = f.read()
        st.markdown(f'<style>{_VAULT_CSS}\n{external}</style>', unsafe_allow_html=True)
    else:
        st.markdown(f'<style>{_VAULT_CSS}</style>', unsafe_allow_html=True)


# ────────────────────────────────────────────────
# SVG Icons (inline, no emoji dependency)
# ────────────────────────────────────────────────
def _icon(name: str, size: int = 14, color: str = "currentColor") -> str:
    """Return an inline SVG icon string."""
    icons = {
        "shield":    '<path stroke-linecap="round" stroke-linejoin="round" d="M12 2l7 4v5c0 5-7 9-7 9S5 16 5 11V6l7-4z"/>',
        "email":     '<path stroke-linecap="round" stroke-linejoin="round" d="M3 8l9 6 9-6M3 8h18v10a2 2 0 01-2 2H5a2 2 0 01-2-2V8z"/>',
        "slack":     '<rect x="3" y="3" width="18" height="18" rx="4"/><path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6M12 9v6"/>',
        "refresh":   '<path stroke-linecap="round" stroke-linejoin="round" d="M4 4v6h6M20 20v-6h-6M4 10a8 8 0 0115.3-3M20 14a8 8 0 01-15.3 3"/>',
        "save":      '<path stroke-linecap="round" stroke-linejoin="round" d="M17 3H5a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2V7l-4-4zM15 3v4H9V3M12 12a3 3 0 100 6 3 3 0 000-6z"/>',
        "user":      '<path stroke-linecap="round" stroke-linejoin="round" d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2M12 7a4 4 0 100 8 4 4 0 000-8z"/>',
        "bolt":      '<path stroke-linecap="round" stroke-linejoin="round" d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/>',
        "chart":     '<path stroke-linecap="round" stroke-linejoin="round" d="M3 3v18h18M7 16l4-4 4 4 4-6"/>',
        "layers":    '<polygon stroke-linecap="round" stroke-linejoin="round" points="12 2 22 8.5 12 15 2 8.5"/><polyline stroke-linecap="round" stroke-linejoin="round" points="2 15 12 21.5 22 15"/><polyline stroke-linecap="round" stroke-linejoin="round" points="2 11.5 12 18 22 11.5"/>',
        "check":     '<polyline stroke-linecap="round" stroke-linejoin="round" points="20 6 9 17 4 12"/>',
        "warning":   '<path stroke-linecap="round" stroke-linejoin="round" d="M12 9v4m0 4h.01M10.3 4l-8.6 15A2 2 0 003.5 22h17a2 2 0 001.8-3L13.7 4a2 2 0 00-3.4 0z"/>',
        "team":      '<path stroke-linecap="round" stroke-linejoin="round" d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2M9 7a4 4 0 100 8 4 4 0 000-8zM23 21v-2a4 4 0 00-3-3.87M16 3.13a4 4 0 010 7.75"/>',
        "test":      '<path stroke-linecap="round" stroke-linejoin="round" d="M9 3H5a2 2 0 00-2 2v4m6-6h10a2 2 0 012 2v4M9 3v18m0 0h10a2 2 0 002-2V9M9 21H5a2 2 0 01-2-2V9m0 0h18"/>',
        "db":        '<ellipse cx="12" cy="5" rx="9" ry="3"/><path stroke-linecap="round" stroke-linejoin="round" d="M3 5v14c0 1.66 4.03 3 9 3s9-1.34 9-3V5M3 12c0 1.66 4.03 3 9 3s9-1.34 9-3"/>',
        "mic":       '<path stroke-linecap="round" stroke-linejoin="round" d="M12 2a3 3 0 013 3v7a3 3 0 01-6 0V5a3 3 0 013-3zM5 10v2a7 7 0 0014 0v-2M12 19v3M9 22h6"/>',
        "search":    '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
        "tag":       '<path stroke-linecap="round" stroke-linejoin="round" d="M20.59 13.41l-7.17 7.17a2 2 0 01-2.83 0L2 12V2h10l8.59 8.59a2 2 0 010 2.82zM7 7h.01"/>',
        "book":      '<path stroke-linecap="round" stroke-linejoin="round" d="M4 19.5A2.5 2.5 0 016.5 17H20M4 19.5A2.5 2.5 0 004 17V4.5A2.5 2.5 0 016.5 2H20v18H6.5"/>',
        "edit":      '<path stroke-linecap="round" stroke-linejoin="round" d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7M18.5 2.5a2.12 2.12 0 013 3L12 15l-4 1 1-4 9.5-9.5z"/>',
        "question":  '<circle cx="12" cy="12" r="10"/><path stroke-linecap="round" stroke-linejoin="round" d="M9.09 9a3 3 0 015.83 1c0 2-3 3-3 3M12 17h.01"/>',
        "bot":       '<rect x="4" y="7" width="16" height="12" rx="3"/><path stroke-linecap="round" stroke-linejoin="round" d="M12 3v4"/><path stroke-linecap="round" stroke-linejoin="round" d="M8 13h.01M16 13h.01"/><path stroke-linecap="round" stroke-linejoin="round" d="M9 17h6"/>',
        "star":      '<polygon stroke-linecap="round" stroke-linejoin="round" points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
        "activity":  '<polyline stroke-linecap="round" stroke-linejoin="round" points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    }
    path = icons.get(name, icons["question"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.8" '
        f'style="display:inline-block;vertical-align:middle;flex-shrink:0;">{path}</svg>'
    )


# ────────────────────────────────────────────────
# Header Components
# ────────────────────────────────────────────────
def render_header():
    """Render the main header — Vault design."""
    platform      = st.session_state.current_platform
    platform_name = "Slack" if platform == "slack" else "Email"
    badge_class   = "badge-slack" if platform == "slack" else "badge-email"
    plat_icon     = _icon("slack" if platform == "slack" else "email", 11)
    issue_count   = len(st.session_state.active_issues)
    state_val     = st.session_state.current_state.title()

    st.markdown(f"""
    <div class="vault-header">
      <div class="vault-header-title">
        {_icon("shield", 18, "#D4AF6A")}&nbsp;&nbsp;Shakthi &mdash; <span>Janashakthi</span> Insurance Assistant
      </div>
      <div class="vault-header-meta">
        <span class="vault-badge {badge_class}">{plat_icon}&nbsp;{platform_name}</span>
        <span>Session&nbsp;<code style="color:var(--text-secondary);font-size:0.68rem;">{st.session_state.session_id[:8]}…</code></span>
        <span>{_icon("tag", 11, "var(--text-muted)")}&nbsp;{issue_count} active issue{"s" if issue_count != 1 else ""}</span>
        <span class="vault-badge badge-status">{_icon("check", 10)}&nbsp;{state_val}</span>
      </div>
    </div>
    """, unsafe_allow_html=True)


def render_agent_status():
    """Render agent status card."""
    platform = st.session_state.current_platform

    if platform == 'email':
        contact_html = (
            f'<span style="color:var(--green);">{_icon("check",10,"var(--green)")}&nbsp;Email set</span>'
            if st.session_state.user_email else
            f'<span style="color:var(--amber);">{_icon("warning",10,"var(--amber)")}&nbsp;Email needed</span>'
        )
    else:
        contact_html = (
            f'<span style="color:var(--green);">{_icon("check",10,"var(--green)")}&nbsp;Slack ID set</span>'
            if st.session_state.user_slack_id else
            f'<span style="color:var(--amber);">{_icon("warning",10,"var(--amber)")}&nbsp;Slack ID needed</span>'
        )

    issue_count = len(st.session_state.active_issues)
    issue_html = (
        f'&nbsp;<span class="issue-chip">{issue_count} issue{"s" if issue_count != 1 else ""}</span>'
        if issue_count > 0 else ""
    )

    # FIX: Closed all divs properly — removed stray </div> comment
    st.markdown(f"""
    <div class="vault-agent-card">
      <div class="vault-avatar">{_icon("bot", 20, "#D4AF6A")}</div>
      <div>
        <div class="vault-agent-name">Shakthi &mdash; Insurance Assistant</div>
        <div class="vault-agent-sub">
          <span class="online-dot"></span>
          <span style="color:var(--green);font-weight:600;">Online</span>
          &nbsp;&bull;&nbsp;
          {contact_html}
          {issue_html}
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)


# ────────────────────────────────────────────────
# Message Rendering
# ────────────────────────────────────────────────
def render_message(role: str, message: str, timestamp: str):
    """Render a chat message — Vault bubble layout."""

    if role == "system":
        st.markdown(f"""
        <div class="vault-msg system" style="margin:0.25rem auto;">
          <div class="vault-bubble system-bubble">{message}</div>
          <div class="vault-ts" style="justify-content:center;margin-top:0.2rem;">{timestamp}</div>
        </div>
        """, unsafe_allow_html=True)

    elif role == "agent":
        st.markdown(f"""
        <div class="vault-msg agent">
          <div class="vault-sender-label">Shakthi</div>
          <div class="vault-msg-row">
            <div class="vault-mini-av agent-av">
              {_icon("bot", 16, "#D4AF6A")}
            </div>
            <div class="vault-bubble agent-bubble">{message}</div>
          </div>
          <div class="vault-ts">
            <span class="vault-dot">&#9679;</span>
            {timestamp}
          </div>
        </div>
        """, unsafe_allow_html=True)

    else:  # user
        st.markdown(f"""
        <div class="vault-msg user">
          <div class="vault-sender-label">You</div>
          <div class="vault-msg-row">
            <div class="vault-mini-av user-av">
              {_icon("user", 16, "#CBD5E1")}
            </div>
            <div class="vault-bubble user-bubble">{message}</div>
          </div>
          <div class="vault-ts">
            {timestamp}
            <span class="vault-tick">&#10003;&#10003;</span>
          </div>
        </div>
        """, unsafe_allow_html=True)


def render_typing_indicator():
    """Render an animated typing indicator for the agent."""
    st.markdown("""
    <div class="vault-msg agent">
      <div class="vault-msg-row">
        <div class="vault-mini-av agent-av">
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24"
               fill="none" stroke="#D4AF6A" stroke-width="1.8"
               style="display:inline-block;vertical-align:middle;">
            <rect x="4" y="7" width="16" height="12" rx="3"/>
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 3v4"/>
            <path stroke-linecap="round" stroke-linejoin="round" d="M8 13h.01M16 13h.01"/>
            <path stroke-linecap="round" stroke-linejoin="round" d="M9 17h6"/>
          </svg>
        </div>
        <div class="vault-bubble agent-bubble" style="padding:0.55rem 1rem;">
          <div class="vault-typing">
            <span></span><span></span><span></span>
          </div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)


# ────────────────────────────────────────────────
# Sidebar Components
# ────────────────────────────────────────────────
def _section(label: str, icon_name: str = "bolt"):
    """Render a sidebar section label."""
    st.markdown(f"""
    <div class="vault-section-label">
      {_icon(icon_name, 12, "#6A8AB0")}&nbsp;{label}
    </div>
    """, unsafe_allow_html=True)


def render_platform_selector(switch_platform_callback):
    """Render platform selection — compact tab buttons."""
    _section("Platform", "layers")
    col1, col2 = st.columns(2)
    with col1:
        if st.button(
            "Email",
            key="email_btn",
            disabled=(st.session_state.current_platform == "email"),
            use_container_width=True,
        ):
            switch_platform_callback("email")
    with col2:
        if st.button(
            "Slack",
            key="slack_btn",
            disabled=(st.session_state.current_platform == "slack"),
            use_container_width=True,
        ):
            switch_platform_callback("slack")


def render_instructions_management(instructions_service):
    """Render instructions management section."""
    st.divider()
    _section("Instructions", "book")

    import os as os_module
    source_label = "Local File (instructions.txt)" if os_module.path.exists("instructions.txt") else "Default Instructions"

    st.markdown(f"""
    <div class="vault-info-pill">
      {_icon("layers", 12, "var(--gold)")}
      Source
      <strong>{source_label}</strong>
    </div>
    <div class="vault-info-pill">
      {_icon("tag", 12, "var(--blue)")}
      Platform
      <strong>{st.session_state.current_platform.title()}</strong>
    </div>
    """, unsafe_allow_html=True)

    if st.button("Refresh RAG", use_container_width=True):
        if st.session_state.rag_system:
            st.session_state.rag_system.refresh_knowledge_base(st.session_state.current_platform)
            st.success("Knowledge base refreshed.")

    st.divider()
    _section("Edit Instructions", "edit")

    current_instructions = instructions_service.fetch_instructions()
    with st.expander("Edit instructions"):
        edited = st.text_area(
            "Content",
            value=current_instructions,
            height=300,
            key="instructions_editor",
            label_visibility="collapsed",
        )
        if st.button("Save Instructions", type="primary"):
            if instructions_service.update_local_instructions(edited):
                st.success("Instructions saved.")
                st.session_state.rag_initialized = False
                st.rerun()


def render_session_info(supabase_service):
    """Render session information."""
    st.divider()
    _section("Session", "db")

    db_color  = "var(--green)" if supabase_service.use_supabase else "var(--amber)"
    db_icon   = "check" if supabase_service.use_supabase else "warning"
    db_label  = "Connected" if supabase_service.use_supabase else "Not connected"

    st.markdown(f"""
    <div class="vault-info-pill">
      {_icon("tag", 12, "var(--text-muted)")}
      Platform
      <strong>{st.session_state.current_platform.title()}</strong>
    </div>
    <div class="vault-info-pill">
      {_icon("db", 12, db_color)}
      Database
      <strong style="color:{db_color};">{db_label}</strong>
    </div>
    """, unsafe_allow_html=True)

    st.caption(f"Session `{st.session_state.session_id}`")

    if supabase_service.use_supabase:
        if st.button("Test DB Connection", use_container_width=True):
            if supabase_service.test_connection():
                st.success("Connection successful.")


def render_session_management(reset_session_callback):
    """Render session management controls."""
    st.divider()
    _section("Session", "refresh")
    if st.button("Start New Session", use_container_width=True, type="secondary"):
        reset_session_callback()
        st.rerun()


def render_user_info():
    """Render user contact information section."""
    st.divider()
    _section("Contact Info", "user")

    if st.session_state.current_platform == 'email':
        current_email = st.session_state.user_email or ""

        # Improved email form UI
        with st.form(key="email_form", clear_on_submit=False):
            user_email_input = st.text_input(
                "Email address",
                value=current_email,
                placeholder="your.name@example.com",
                help="Required for receiving updates",
            )
            if st.form_submit_button("Save Email Address", use_container_width=True):
                if user_email_input and '@' in user_email_input:
                    st.session_state.user_email = user_email_input
                    st.success(f"Saved: {user_email_input}")
                    st.rerun()
                else:
                    st.error("Enter a valid email address.")

        if st.session_state.user_email:
            st.markdown(f"""
            <div class="vault-info-pill">
              {_icon("email", 12, "var(--green)")}
              {st.session_state.user_email}
              <strong style="color:var(--green);margin-left:auto;">Active</strong>
            </div>
            """, unsafe_allow_html=True)

    else:
        current_slack_id = st.session_state.user_slack_id or ""
        with st.form(key="slack_id_form", clear_on_submit=False):
            user_slack_id_input = st.text_input(
                "Slack ID",
                value=current_slack_id,
                placeholder="U0ADCS72E82",
                help="Starts with U",
            )
            if st.form_submit_button("Save Slack ID", use_container_width=True):
                if user_slack_id_input and user_slack_id_input.startswith('U'):
                    st.session_state.user_slack_id = user_slack_id_input
                    st.success(f"Saved: {user_slack_id_input}")
                    st.rerun()
                else:
                    st.error("Slack ID must start with U.")

        if st.session_state.user_slack_id:
            st.markdown(f"""
            <div class="vault-info-pill">
              {_icon("slack", 12, "var(--blue)")}
              {st.session_state.user_slack_id}
              <strong style="color:var(--green);margin-left:auto;">Active</strong>
            </div>
            """, unsafe_allow_html=True)


def render_active_issues():
    """Render active issues panel."""
    platform_issues = {
        iid: iss for iid, iss in st.session_state.active_issues.items()
        if iss['platform'] == st.session_state.current_platform
    }

    if not platform_issues:
        return

    st.divider()
    _section(f"Active Issues ({len(platform_issues)})", "warning")

    status_colors = {
        "ongoing":      "var(--blue)",
        "solved":       "var(--green)",
        "not_solved":   "var(--red)",
        "acknowledged": "var(--amber)",
    }
    priority_colors = {1: "var(--red)", 2: "var(--amber)", 3: "var(--green)"}

    for issue_id, issue in platform_issues.items():
        sc = status_colors.get(issue['status'], "var(--text-muted)")
        pc = priority_colors.get(issue.get('priority', 2), "var(--text-muted)")

        with st.expander(f"{issue_id} — {issue['team_name']}"):
            st.markdown(f"""
            <div style="display:flex;gap:0.5rem;margin-bottom:0.5rem;flex-wrap:wrap;">
              <span class="vault-badge" style="background:rgba(0,0,0,0.3);border:1px solid {sc};color:{sc};">
                {issue['status'].title()}
              </span>
              <span class="vault-badge" style="background:rgba(0,0,0,0.3);border:1px solid {pc};color:{pc};">
                P{issue.get('priority',2)}
              </span>
            </div>
            <div style="font-size:0.78rem;color:var(--text-secondary);line-height:1.5;">
              {issue['description']}
            </div>
            <div style="font-size:0.68rem;color:var(--text-muted);margin-top:0.4rem;">
              Created: {issue['created_at'][:19]}
            </div>
            """, unsafe_allow_html=True)

            if issue['team_replies']:
                st.caption(f"{len(issue['team_replies'])} reply/replies")
                for reply in issue['team_replies'][-3:]:
                    st.caption(f"› {reply['message'][:100]}… ({reply['timestamp'][:19]})")


def render_teams_configuration(supabase_service):
    """Render teams configuration section."""
    st.divider()
    _section("Teams", "team")

    teams = supabase_service.get_teams_from_supabase(st.session_state.current_platform)

    if teams:
        st.markdown(f"""
        <div class="vault-info-pill">
          {_icon("team", 12, "var(--green)")}
          {len(teams)} team{"s" if len(teams) != 1 else ""} configured
          <strong style="color:var(--green);">Active</strong>
        </div>
        """, unsafe_allow_html=True)

        for team in teams:
            with st.expander(f"{team['team_name']}"):
                if st.session_state.current_platform == 'email':
                    st.caption(f"Email: {team.get('email', '—')}")
                else:
                    st.caption(f"Channel: {team.get('slack_channel', '—')}")
                    wb = "Configured" if team.get('webhook_url') else "Not configured"
                    st.caption(f"Webhook: {wb}")
                if team.get('keywords'):
                    st.caption(f"Keywords: {', '.join(team['keywords'][:5])}")
    else:
        st.warning(f"No teams configured for {st.session_state.current_platform}.")


def render_testing_tools(email_manager, slack_manager):
    """Render testing tools section."""
    st.divider()
    _section("Testing", "test")

    if st.session_state.current_platform == 'email':
        if st.button("Send Test Email", use_container_width=True):
            if st.session_state.user_email:
                success = email_manager.send_email(
                    st.session_state.user_email,
                    "Test Email from Shakthi",
                    "This is a test email to verify the email system is working correctly.",
                )
                st.success("Test email sent.") if success else st.error("Failed.")
            else:
                st.warning("Set your email address first.")

    if st.session_state.current_platform == 'slack':
        if st.button("Send Test Slack DM", use_container_width=True):
            if st.session_state.user_slack_id:
                success = slack_manager.send_direct_message(
                    st.session_state.user_slack_id,
                    "*Test Message from Shakthi*\n\nVerifying Slack integration.",
                )
                st.success("Test DM sent.") if success else st.error("Failed.")
            else:
                st.warning("Set your Slack ID first.")


def render_voice_features():
    """Render voice features section."""
    from voice_handler import SPEECH_RECOGNITION_AVAILABLE, TTS_ENGINE

    st.divider()
    _section("Voice Input", "mic")

    # Typing indicator hint above voice section
    st.markdown("""
    <div style="
      display:flex;
      align-items:center;
      gap:0.5rem;
      background:rgba(212,175,106,0.05);
      border:1px solid rgba(212,175,106,0.12);
      border-radius:8px;
      padding:0.45rem 0.75rem;
      margin-bottom:0.55rem;
    ">
      <div style="display:flex;align-items:center;gap:4px;">
        <span style="
          display:inline-block;width:6px;height:6px;border-radius:50%;
          background:#D4AF6A;opacity:0.9;
          animation:typingDot 1.2s 0.0s ease-in-out infinite;
        "></span>
        <span style="
          display:inline-block;width:6px;height:6px;border-radius:50%;
          background:#D4AF6A;opacity:0.9;
          animation:typingDot 1.2s 0.2s ease-in-out infinite;
        "></span>
        <span style="
          display:inline-block;width:6px;height:6px;border-radius:50%;
          background:#D4AF6A;opacity:0.9;
          animation:typingDot 1.2s 0.4s ease-in-out infinite;
        "></span>
      </div>
      <span style="font-size:0.72rem;color:#8FA8CC;">Speak or type your question below</span>
    </div>
    """, unsafe_allow_html=True)

    if SPEECH_RECOGNITION_AVAILABLE:
        st.markdown(f"""
        <div class="vault-info-pill">
          {_icon("mic", 12, "var(--green)")}
          Speech Recognition
          <strong style="color:var(--green);">Available</strong>
        </div>
        """, unsafe_allow_html=True)
        if TTS_ENGINE:
            st.markdown(f"""
            <div class="vault-info-pill">
              {_icon("bolt", 12, "var(--blue)")}
              TTS Engine
              <strong style="color:var(--blue);">{TTS_ENGINE}</strong>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.error("Speech Recognition not installed.")
        st.caption("Install: `pip install SpeechRecognition pyaudio`")


def render_faq_panel():
    """Render quick-access FAQ panel."""
    st.divider()
    _section("Quick Questions", "star")
    st.markdown(
        '<p style="font-size:0.71rem;color:#6A8AB0;margin:0 0 0.5rem;">Tap to instantly ask Shakthi</p>',
        unsafe_allow_html=True,
    )

    faq_items = [
        ("🛡️", "What is an Endowment Plan?"),
        ("🔍", "Check my policy status"),
        ("📋", "How do I make a claim?"),
        ("📈", "What is surrender value?"),
        ("🔄", "How to reinstate a lapsed policy?"),
        ("🏥", "Documents needed for a hospital claim?"),
        ("👶", "Tell me about Children's Plans"),
        ("⚡", "What is a Unit-Linked Plan?"),
    ]

    # 2-column grid of FAQ buttons
    for i in range(0, len(faq_items), 2):
        cols = st.columns(2)
        for j in range(2):
            if i + j < len(faq_items):
                emoji, question = faq_items[i + j]
                btn_key = f"faq_{question[:22].replace(' ', '_')}"
                with cols[j]:
                    st.markdown('<div class="vault-faq-btn">', unsafe_allow_html=True)
                    if st.button(
                        f"{emoji} {question}",
                        key=btn_key,
                        use_container_width=True,
                    ):
                        st.session_state.faq_prefill = question
                        st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)


# ────────────────────────────────────────────────
# Calculator Intent Detection
# ────────────────────────────────────────────────
_CALC_KEYWORD_TRIGGERS = [
    # payout / maturity questions
    "how much will i get", "how much do i get", "how much would i get",
    "how much can i get", "how much am i entitled", "how much will i receive",
    "how much do i receive", "how much would i receive",
    "how much is the payout", "how much is the claim",
    "how much is my claim", "how much is my payout",
    "how much will i be paid", "how much payout", "how much benefit",
    "what will i get", "what will i receive",
    "what is the payout", "what is my payout",
    "what is the benefit", "what is my benefit",
    "maturity value", "maturity payout", "maturity amount",
    "claim amount", "claim value", "benefit amount", "payout amount",
    "how much money will i get", "how much money do i get",
    "calculate my claim", "calculate payout", "calculate benefit",
    "estimate payout", "estimate claim", "estimate benefit",
    "expected payout", "policy payout",
    "how much will i get when", "at maturity",
    "when my policy matures", "when it matures",
    # explicit calculator requests
    "calculate premium", "calculate my premium",
    "premium calculator", "insurance calculator",
    "how much premium", "what is my premium",
    "calculate my plan", "estimate my premium",
    "what premium", "how much will i pay",
    # plan specification triggers (user giving details = wants a quote)
    "want an endowment", "want a endowment",
    "want a term plan", "want term insurance", "want a term life",
    "endowment plan for", "term plan for", "term life for",
    "give me a quote", "get a quote", "need a quote",
    "calculate for", "calculate it for",
]
 
# --- Structural detection: message looks like a plan specification ---
# Fires when the message contains BOTH a money/Rs mention AND
# at least one of: age, term, plan-type word.
# This catches natural messages like:
#   "I'm 32, want an endowment plan for Rs. 1,000,000, 20 years, monthly"
_PLAN_SPEC_MONEY  = _re.compile(
    r"(?:rs\.?\s*[\d,]+|[\d,]+\s*(?:lakh|lac|million|k\b)|"
    r"sum\s+assured|sum\s+of\s+rs)",
    _re.I,
)
_PLAN_SPEC_SIGNAL = _re.compile(
    r"\b(?:i\s*(?:am|'m)\s+\d{1,2}|age\s+\d{1,2}|\d{1,2}\s+year[s]?\s+old|"
    r"endowment|term\s+(?:plan|life|insurance)|"
    r"\d{1,2}\s*[-–]?\s*year[s]?\s+(?:plan|policy|term|coverage)|"
    r"for\s+\d{1,2}\s+year|monthly|quarterly|annual|half.?year)\b",
    _re.I,
)
 
 
def detect_calculator_intent(user_message: str) -> bool:
    """
    Returns True if the message should open the calculator.
 
    Two detection modes:
    1. KEYWORD — message contains a known payout/premium question phrase.
    2. STRUCTURAL — message looks like a plan specification
       (contains a money amount + at least one plan signal like age / term /
        plan type / frequency). This catches natural messages like
        "I'm 32, want an endowment plan for Rs. 1,000,000, 20 years, monthly".
    """
    msg_lower = user_message.lower()
 
    # Mode 1: keyword match
    if any(kw in msg_lower for kw in _CALC_KEYWORD_TRIGGERS):
        return True
 
    # Mode 2: structural — money amount + plan signal
    if _PLAN_SPEC_MONEY.search(user_message) and _PLAN_SPEC_SIGNAL.search(user_message):
        return True
 
    return False
 
 
def render_calculator_widget():
    """
    Render the Premium & Benefit Calculator in the sidebar.
    Fixed: pass triggered value directly; reset flag only AFTER render.
    """
    if not _CALCULATOR_AVAILABLE:
        st.divider()
        _section("Calculator", "chart")
        st.info("calculator.py not found in main/ directory.")
        return
 
    triggered = st.session_state.get("show_calculator", False)
 
    if triggered:
        st.divider()
        st.markdown("""
        <div class="vault-calc-tip">
          <strong>💡 Calculator tip</strong><br>
          Based on your message, the calculator below has been pre-filled.
          Adjust any values and click <strong>Calculate</strong>.
        </div>
        """, unsafe_allow_html=True)
 
    render_calculator_sidebar(auto_expand=triggered)
 
    if triggered:
        st.session_state.show_calculator = False

def render_rag_debug(rag_system):
    """Render RAG system debug section."""
    st.divider()
    _section("RAG Inspector", "search")

    kb_size       = len(getattr(rag_system, "knowledge_base", []))
    source_labels = getattr(rag_system, "source_labels", [])
    unique_files  = sorted(set(source_labels)) if source_labels else []

    col_a, col_b = st.columns(2)
    col_a.metric("Chunks", kb_size)
    col_b.metric("Files",  len(unique_files))

    if unique_files:
        with st.expander("Loaded files"):
            for f in unique_files:
                count = source_labels.count(f)
                st.markdown(
                    f"<div style='font-size:0.74rem;color:var(--text-secondary);padding:0.15rem 0;'>"
                    f"<span style='color:var(--gold);'>■</span>&nbsp;"
                    f"<code style='font-size:0.7rem;'>{f}</code>&nbsp;"
                    f"<span style='color:var(--text-muted);'>({count} chunks)</span></div>",
                    unsafe_allow_html=True,
                )

    if st.button("Rebuild Knowledge Base", use_container_width=True):
        if rag_system:
            rag_system.refresh_knowledge_base(st.session_state.current_platform)

    st.divider()
    st.markdown(
        "<div style='font-size:0.72rem;color:var(--gold);font-weight:700;"
        "letter-spacing:0.05em;margin-bottom:0.4rem;'>Live Query Test</div>",
        unsafe_allow_html=True,
    )
    st.caption("Type any query to inspect knowledge base results.")

    debug_query = st.text_input(
        "Test query",
        placeholder="e.g. what is an endowment plan?",
        key="rag_debug",
        label_visibility="collapsed",
    )

    if debug_query and rag_system:
        results = rag_system.search_with_debug(debug_query, top_k=3)

        if not results:
            st.warning("No results — is the knowledge base initialised?")
        else:
            for i, res in enumerate(results, 1):
                score  = res.get("score")
                source = res.get("source", "unknown")
                chunk  = res.get("chunk", "")

                if score is None:
                    sc, label, bar_w = "var(--text-muted)", "N/A", 50
                elif score >= 0.75:
                    sc, label, bar_w = "var(--green)",  f"{score:.0%}  HIGH", int(score * 100)
                elif score >= 0.50:
                    sc, label, bar_w = "var(--amber)",  f"{score:.0%}  MED",  int(score * 100)
                else:
                    sc, label, bar_w = "var(--red)",    f"{score:.0%}  LOW",  max(int(score * 100), 5)

                st.markdown(f"""
                <div class="rag-chunk-card" style="border-left:3px solid {sc};">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.3rem;">
                    <span style="font-size:0.69rem;font-weight:700;color:{sc};">#{i} · {label}</span>
                    <code style="font-size:0.64rem;color:var(--gold);background:var(--gold-dim);
                                  padding:0.08rem 0.35rem;border-radius:4px;">{source}</code>
                  </div>
                  <div class="rag-score-bar" style="width:{bar_w}%;background:{sc};"></div>
                  <div style="font-size:0.73rem;color:var(--text-muted);line-height:1.45;
                               max-height:80px;overflow:hidden;">
                    {chunk[:280]}{"…" if len(chunk) > 280 else ""}
                  </div>
                </div>
                """, unsafe_allow_html=True)
```

# main\voice_handler.py

```py
"""
Voice Handler Module
Handles speech-to-text and text-to-speech functionality for the Savi Support Portal.
"""

import re
import os
import tempfile
import streamlit as st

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
            
            # Prefer gtts since it returns a file that can be played by Streamlit
            # pyttsx3 tries to play directly but doesn't work well in Streamlit environment
            if TTS_ENGINE == "gtts":
                try:
                    # Use Google TTS (requires internet) - return file path for st.audio()
                    from gtts import gTTS
                    
                    tts = gTTS(text=clean_text, lang='en', slow=False)
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                    tts.save(temp_file.name)
                    
                    # Verify file was created and has content
                    if os.path.exists(temp_file.name) and os.path.getsize(temp_file.name) > 0:
                        return temp_file.name  # Return file path for playback
                    else:
                        return None
                except Exception as e:
                    st.warning(f"⚠️ Google TTS failed: {str(e)}")
                    return None
                    
            elif TTS_ENGINE == "pyttsx3" and self.tts_engine:
                # Use pyttsx3 for offline TTS, but save to file for Streamlit compatibility
                try:
                    # Try to save to file using pyttsx3
                    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                    temp_path = temp_file.name
                    temp_file.close()
                    
                    self.tts_engine.save_to_file(clean_text, temp_path)
                    self.tts_engine.runAndWait()
                    
                    # Verify file was created
                    if os.path.exists(temp_path) and os.path.getsize(temp_path) > 0:
                        return temp_path
                    else:
                        # File not created or empty, return None
                        return None
                except Exception as e:
                    # If pyttsx3 file saving fails, try fallback to gtts
                    try:
                        from gtts import gTTS
                        tts = gTTS(text=clean_text, lang='en', slow=False)
                        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                        tts.save(temp_file.name)
                        
                        if os.path.exists(temp_file.name) and os.path.getsize(temp_file.name) > 0:
                            return temp_file.name
                        else:
                            return None
                    except Exception as fallback_e:
                        st.warning(f"⚠️ Text-to-speech failed: {str(e)}")
                        return None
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
            os.unlink(tmp_path)
            
            return text.strip()
            
        except Exception as e:
            st.error(f"Audio file transcription error: {str(e)}")
            return None

```

# md files\HOW_EMAIL_SYSTEM_WORKS.md

```md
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
\`\`\`
User → Chatbot (Savi) → Automatic Routing → Team Email Inbox → 
Team Responds → System Checks Inbox → User Gets Update
\`\`\`

---

## Complete Email System Architecture

\`\`\`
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
\`\`\`

---

## Core Components

### 1. EmailManager Class

**Location:** `app22_both.py` lines 911-1027

**Purpose:**
- Send emails to support teams
- Check for email replies
- Parse email status from responses

**Key Methods:**

\`\`\`python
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
\`\`\`

---

### 2. SMTP Email Sending

**How it Works:**

\`\`\`python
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
\`\`\`

**SMTP Flow:**

\`\`\`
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
\`\`\`

---

### 3. IMAP Reply Checking

**How it Works:**

\`\`\`python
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
\`\`\`

**IMAP Flow:**

\`\`\`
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
\`\`\`

---

### 4. Email Status Detection

**Keyword-Based Status Parsing:**

\`\`\`python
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
\`\`\`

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

\`\`\`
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
\`\`\`

---

### Phase 2: Email Sending

\`\`\`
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
\`\`\`

---

### Phase 3: Team Response & Reply Checking

\`\`\`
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
\`\`\`

---

## Email Configuration

### Required Environment Variables

\`\`\`bash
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
\`\`\`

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

\`\`\`python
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
\`\`\`

---

### 2. Checking for Email Replies

\`\`\`python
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
\`\`\`

---

### 3. Automatic Reply Checking

\`\`\`python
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
\`\`\`

---

## Database Integration

### Issue Storage in Supabase

\`\`\`sql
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
\`\`\`

### Saving Issue to Database

\`\`\`python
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
\`\`\`

---

## User Experience Flow

### Complete Conversation Example

\`\`\`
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
\`\`\`

---

## Email Templates

### 1. Issue Notification to Team

\`\`\`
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
\`\`\`

---

### 2. User Notification Email

\`\`\`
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
\`\`\`

---

## Troubleshooting

### Common Issues

#### 1. "SMTP Authentication Error"

**Cause:** Wrong password or app password not enabled

**Solution:**
\`\`\`bash
# Check .env file
SYSTEM_PASSWORD=abcdefghijklmnop  # Must be app password, not regular password

# Verify 2-Step Verification is enabled
# Generate new app password if needed
\`\`\`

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

\`\`\`python
# Increase lookback period
reply_info = email_manager.check_email_replies(
    issue_id,
    team_email,
    lookback_days=30  # Check last 30 days
)
\`\`\`

---

#### 4. "Status Not Detected Correctly"

**Cause:** Team reply doesn't use recognized keywords

**Solution:**
Add more keywords to detection function:

\`\`\`python
def _detect_status_from_email(self, text):
    text_lower = text.lower()
    
    # Add custom keywords
    if any(keyword in text_lower for keyword in 
           ["solved", "resolved", "fixed", "completed", "CUSTOM_KEYWORD"]):
        return "solved"
    # ...
\`\`\`

---

## Performance Considerations

### Email Checking Frequency

\`\`\`python
# Current: Check every 30 seconds
if current_time - st.session_state.last_check_time > 30:
    check_team_replies_all_issues()

# For high-volume systems, increase interval
if current_time - st.session_state.last_check_time > 60:  # Every minute
    check_team_replies_all_issues()
\`\`\`

### IMAP Connection Pooling

\`\`\`python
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
\`\`\`

---

## Security Best Practices

### 1. Environment Variables

\`\`\`bash
# ✅ GOOD - Store credentials in .env
SYSTEM_PASSWORD=app_password_here

# ❌ BAD - Hardcode in code
system_password = "app_password_here"
\`\`\`

### 2. App Passwords

\`\`\`bash
# ✅ GOOD - Use app password
SYSTEM_PASSWORD=abcdefghijklmnop

# ❌ BAD - Use regular Gmail password
SYSTEM_PASSWORD=MyPassword123
\`\`\`

### 3. Email Validation

\`\`\`python
# Validate user email before saving
import re

def is_valid_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

if is_valid_email(user_input):
    st.session_state.user_email = user_input
else:
    st.error("Invalid email format")
\`\`\`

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

\`\`\`
User Problem → AI Routes → Email Sent → Team Receives → 
Team Responds → System Checks → Status Updated → User Notified ✅
\`\`\`

### Files Involved:

\`\`\`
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
\`\`\`

---

**Version:** 1.0.0  
**Last Updated:** February 10, 2026  
**Status:** Production Ready

```

# md files\HOW_RAG_SYSTEM_WORKS.md

```md
# How RAG System Works - Complete Explanation

---

## What is RAG?

**RAG = Retrieval-Augmented Generation**

Think of it as giving your AI a **smart memory** and a **reference library**.

### The Problem RAG Solves:

**Without RAG:**
\`\`\`
User: "How do I report a login issue?"
AI: *Generates response based on general knowledge*
AI: "You can try resetting your password or contacting support"
\`\`\`
❌ Generic answer, might not follow your company's specific procedures

**With RAG:**
\`\`\`
User: "How do I report a login issue?"
AI: *Searches your instructions document*
AI: *Finds: "Login issues → route to Technical Support team"*
AI: "I'll route your login issue to the Technical Support team. They specialize in authentication problems and will help you within 24 hours."
\`\`\`
✅ Specific answer based on YOUR documentation!

---

## Simple Analogy

Imagine RAG like a **student taking an open-book exam:**

| Without RAG | With RAG |
|-------------|----------|
| **Closed-book exam** | **Open-book exam** |
| Student relies only on memory | Student can reference textbook |
| Might give wrong answers | Finds exact information |
| Generic responses | Specific, accurate answers |
| Can forget details | Always has access to facts |

**RAG Process:**
1. Student (AI) hears question
2. Checks textbook (instruction document) for relevant pages
3. Reads those specific pages
4. Combines textbook info with understanding
5. Gives accurate, sourced answer

---

## The Complete RAG System (4 Parts)

\`\`\`
┌─────────────────────────────────────────────────────────────────┐
│                    YOUR RAG SYSTEM                               │
└─────────────────────────────────────────────────────────────────┘

1. KNOWLEDGE BASE (Local instructions.txt)
   Your instructions document stored locally
   ↓
   
2. CHUNKING & EMBEDDING (Preprocessing)
   Split into pieces, convert to numbers
   ↓
   
3. SEMANTIC SEARCH (Retrieval)
   Find relevant chunks based on user question
   ↓
   
4. AI GENERATION (Gemini)
   Use retrieved chunks + AI to answer
\`\`\`

---

## How RAG Works in Your System

### Architecture Overview:

\`\`\`
Local instructions.txt file
    ↓
LocalInstructionsService.fetch_instructions()
    ↓
RAGSystem.build_knowledge_base()
    ↓
Split into 300-word chunks
    ↓
sentence-transformers converts each chunk to embeddings
    ↓
Store: [chunk text] + [embedding vector]    # these chunks are stored in RAM
    ↓
──────────────── Knowledge Base Ready ────────────────
    ↓
User asks: "I can't login"
    ↓
RAGSystem.search_relevant_context("I can't login")
    ↓
Convert question to embedding
    ↓
Compare with all chunk embeddings (cosine similarity)
    ↓
Return top 3 most similar chunks
    ↓
──────────────── Context Retrieved ────────────────
    ↓
Send to Gemini:
  - User question: "I can't login"
  - Retrieved context: "Login issues → Technical Support"
  - Instructions: "Route issues to appropriate teams"
    ↓
Gemini generates response using context
    ↓
Response: "I'll route this to Technical Support team"
\`\`\`

---

## Component Breakdown

### 1. RAGSystem Class

**Location:** `app32_slack_and_email_with_voice.py` lines 187-262

**What it does:**
- Loads instructions from local instructions.txt file
- Splits into chunks
- Creates embeddings (vector representations)
- Searches for relevant chunks
- Provides context to AI

**Key Methods:**

\`\`\`python
class RAGSystem:
    def __init__(self, instructions_service):
        # Load sentence transformer model
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        # Store chunks and embeddings
        self.chunks = []
        self.embeddings = []
        self.instructions_service = instructions_service
        
    def build_knowledge_base(self, platform='email'):
        # Get instructions from local file via LocalInstructionsService
        # Split into chunks
        # Create embeddings for each chunk
        
    def search_relevant_context(self, query, top_k=3):
        # Convert query to embedding
        # Find most similar chunks
        # Return top 3 relevant pieces
\`\`\`

---

### 2. LocalInstructionsService

**Location:** `app32_slack_and_email_with_voice.py` lines 103-167

**What is it?**
- Service class that manages the instructions.txt file
- Loads instructions from local file system
- Provides update capability
- Validates file existence and content

**Key Methods:**

\`\`\`python
class LocalInstructionsService:
    def __init__(self):
        # Check if instructions.txt exists
        if os.path.exists("instructions.txt"):
            st.sidebar.success("✓ Using local instructions.txt")
        else:
            self._create_default_file()
    
    def fetch_instructions(self):
        # Load instructions from local file
        with open("instructions.txt", "r") as f:
            return f.read()
    
    def update_local_instructions(self, new_instructions):
        # Save updated instructions to file
        with open("instructions.txt", "w") as f:
            f.write(new_instructions)
\`\`\`

**Benefits:**
- ✅ **Fast**: No network calls needed
- ✅ **Simple**: Just a text file
- ✅ **Editable**: Update instructions.txt directly
- ✅ **No API dependencies**: No Google Docs API needed
- ✅ **Version control**: Can commit instructions.txt to git

---

### 3. Sentence Transformers

**What is it?**
- AI model that converts text → numbers (vectors)
- Similar meanings = similar numbers
- Allows mathematical comparison of text

**Model Used:** `all-MiniLM-L6-v2`
- Small, fast model (only 80MB)
- Good balance of speed and accuracy
- Runs on CPU (no GPU needed)

**How it works:**

\`\`\`python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('all-MiniLM-L6-v2')

# Convert text to vector (384 numbers)
text1 = "I can't login to my account"
embedding1 = model.encode(text1)
# Result: [0.23, -0.45, 0.67, ..., 0.12]  (384 numbers)

text2 = "Login issues with password"
embedding2 = model.encode(text2)
# Result: [0.25, -0.43, 0.65, ..., 0.10]  (similar to embedding1!)

# Similar texts have similar embeddings
\`\`\`

---

### 3. Text Chunking

**Why chunk?**
- Full document is too long for AI context window
- Smaller pieces = more precise retrieval
- Balance: too small = missing context, too large = irrelevant info

**Chunking Strategy:**

\`\`\`python
def chunk_text(self, text, chunk_size=300, overlap=50):
    """Split text into overlapping chunks."""
    words = text.split()
    chunks = []
    
    # Slide through text with 300-word windows
    for i in range(0, len(words), chunk_size - overlap):
        chunk = ' '.join(words[i:i + chunk_size])
        chunks.append(chunk)
    
    return chunks
\`\`\`

**Example:**

\`\`\`
Original document (900 words):
"Step 1: Greet the user... Step 2: Listen to problem... Step 3: Route to team..."

After chunking (300 words each, 50 word overlap):

Chunk 1 (words 0-300):
"Step 1: Greet the user warmly. Ask what issue they're facing..."

Chunk 2 (words 250-550):  ← 50 word overlap with Chunk 1
"...Ask what issue they're facing. Step 2: Listen carefully..."

Chunk 3 (words 500-800):  ← 50 word overlap with Chunk 2
"...Listen carefully. Step 3: Route to appropriate team..."
\`\`\`

**Why overlap?**
- Prevents cutting sentences in half
- Maintains context across chunks
- If answer spans chunk boundary, overlap captures it

---

## The RAG Process - Step by Step

### Phase 1: Building the Knowledge Base (One-time setup)

\`\`\`
┌──────────────────────────────────────────────────────────────┐
│  STEP 1: Fetch Instructions from Local File                  │
│  LocalInstructionsService.fetch_instructions()               │
│  Reads: instructions.txt (2000+ words)                       │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 2: Split into Chunks                                   │
│  RAGSystem.chunk_text(text, chunk_size=300, overlap=50)      │
│  Result: 8 chunks of ~300 words each                         │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 3: Create Embeddings for Each Chunk                    │
│  For chunk in chunks:                                        │
│      embedding = model.encode(chunk)                         │
│  Result: 8 embeddings (each is 384 numbers)                  │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 4: Store in Memory                                     │
│  self.chunks = [chunk1, chunk2, ..., chunk8]                 │
│  self.embeddings = [emb1, emb2, ..., emb8]                   │
│  Knowledge base ready! ✅                                     │
└──────────────────────────────────────────────────────────────┘
\`\`\`

---

### Phase 2: Retrieving Relevant Context (Every user query)

\`\`\`
┌──────────────────────────────────────────────────────────────┐
│  STEP 1: User Asks Question                                  │
│  User: "My computer won't start"                             │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 2: Convert Query to Embedding                          │
│  query_embedding = model.encode("My computer won't start")   │
│  Result: [0.12, -0.34, 0.56, ..., 0.78] (384 numbers)        │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 3: Compare with All Chunk Embeddings                   │
│  For each chunk embedding:                                   │
│      similarity = cosine_similarity(query_emb, chunk_emb)    │
│                                                              │
│  Results:                                                    │
│  Chunk 1: 0.45 (low similarity)                             │
│  Chunk 2: 0.62 (medium)                                     │
│  Chunk 3: 0.89 (high!) ← Contains "hardware issues"         │
│  Chunk 4: 0.91 (highest!) ← Contains "computer problems"    │
│  Chunk 5: 0.58 (medium)                                     │
│  ...                                                        │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 4: Select Top 3 Most Similar Chunks                    │
│  Retrieved Context:                                          │
│  1. Chunk 4 (0.91): "Computer problems → IT Support"         │
│  2. Chunk 3 (0.89): "Hardware issues → Technical team"       │
│  3. Chunk 2 (0.62): "General troubleshooting steps"          │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 5: Return Relevant Context                             │
│  RAG provides this context to Gemini AI                      │
└──────────────────────────────────────────────────────────────┘
\`\`\`

---

### Phase 3: AI Generation with Context (Gemini)

\`\`\`
┌──────────────────────────────────────────────────────────────┐
│  STEP 1: Prepare Prompt for Gemini                           │
│                                                              │
│  Prompt Components:                                          │
│  • Instructions (full document)                              │
│  • RAG Context (3 relevant chunks)                           │
│  • User message                                              │
│  • Session info                                              │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 2: Send to Gemini                                      │
│                                                              │
│  Full Prompt:                                                │
│  ───────────────────────────────────────────────            │
│  INSTRUCTIONS: [Full instruction set]                        │
│                                                              │
│  RELEVANT CONTEXT (from RAG):                                │
│  • Computer problems → route to IT Support                   │
│  • Hardware issues → Technical team specializes              │
│  • General troubleshooting: check power, cables              │
│                                                              │
│  USER: My computer won't start                               │
│                                                              │
│  Respond according to instructions and context.              │
│  ───────────────────────────────────────────────            │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 3: Gemini Generates Response                           │
│                                                              │
│  Gemini reads:                                               │
│  • Full instructions                                         │
│  • RAG context (knows computer problems → IT Support)        │
│  • User's specific issue                                     │
│                                                              │
│  Generates:                                                  │
│  {                                                           │
│    "team_name": "IT Support",                                │
│    "email": "it@company.com",                                │
│    "summary": "Computer won't start"                         │
│  }                                                           │
│                                                              │
│  "I understand your computer won't start. I'll route         │
│  this to our IT Support team who specialize in hardware      │
│  issues. They'll help troubleshoot and get you back up!"     │
└──────────────────────────────────────────────────────────────┘
\`\`\`

---

## Code Deep Dive

### 1. Building the Knowledge Base

\`\`\`python
def build_knowledge_base(self, platform='email'):
    """Build knowledge base from local instructions file."""
    self.knowledge_base = []
    self.embeddings = []
    self.chunks = []
    
    # Get instructions from local service
    instruction_text = self.instructions_service.fetch_instructions()
    
    if not self.model:
        st.sidebar.warning("RAG model not available - using basic chunking")
        self.chunks = self.chunk_text(instruction_text)
        self.knowledge_base = self.chunks
        return
    
    # Split into chunks (300 words, 50 overlap)
    self.chunks = self.chunk_text(instruction_text)
    
    # Create embedding for each chunk
    for chunk in self.chunks:
        try:
            # Convert chunk text to 384-dimensional vector
            embedding = self.model.encode(chunk)
            
            # Store both text and embedding
            self.knowledge_base.append(chunk)
            self.embeddings.append(embedding)
            
        except Exception as e:
            st.sidebar.error(f"Error encoding chunk: {str(e)}")
            self.knowledge_base.append(chunk)
    
    st.sidebar.success(f"✓ RAG: Built knowledge base with {len(self.chunks)} chunks")
\`\`\`

---

### 2. Searching for Relevant Context

\`\`\`python
def search_relevant_context(self, query: str, top_k: int = 3) -> List[str]:
    """Search for relevant context in knowledge base."""
    if not self.embeddings or not self.model:
        return []
    
    try:
        # Convert user query to embedding
        query_embedding = self.model.encode(query)
        
        # Calculate similarity with all chunks
        similarities = []
        for i, chunk_embedding in enumerate(self.embeddings):
            # Cosine similarity: how similar are the vectors?
            similarity = cosine_similarity(
                [query_embedding],
                [chunk_embedding]
            )[0][0]
            
            similarities.append((i, similarity))
        
        # Sort by similarity (highest first)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        # Get top K most relevant chunks
        relevant_chunks = []
        for i in range(min(top_k, len(similarities))):
            chunk_idx = similarities[i][0]
            relevance_score = similarities[i][1]
            
            relevant_chunks.append(self.chunks[chunk_idx])
        
        return relevant_chunks
        
    except Exception as e:
        st.sidebar.error(f"RAG search error: {str(e)}")
        return []
\`\`\`

---

### 3. Integration with Gemini

\`\`\`python
def get_gemini_response(user_message=None, is_start=False, history="", is_greeting=False):
    """Get response from Gemini using instructions from local file."""
    
    # Get instructions from local file
    instructions = instructions_service.fetch_instructions()
    
    # Get RAG context (ONLY if user has a problem, not for greetings)
    rag_context = ""
    if not is_start and st.session_state.rag_initialized:
        if is_greeting:
            rag_context = ""  # Skip RAG for simple greetings
        else:
            # Search for relevant context
            relevant_chunks = st.session_state.rag_system.search_relevant_context(
                user_message, 
                top_k=3
            )
            
            if relevant_chunks:
                rag_context = "\n\nRELEVANT CONTEXT FROM KNOWLEDGE BASE:\n"
                for i, chunk in enumerate(relevant_chunks, 1):
                    rag_context += f"\n[Context {i}]:\n{chunk}\n"
    
    # Build prompt with instructions + RAG context + user message
    prompt = f"""
    {instructions}
    
    {rag_context}
    
    User: {user_message}
    
    Respond according to the instructions and context above.
    """
    
    # Send to Gemini
    response = MODEL.generate_content([prompt])
    return response.text.strip()
\`\`\`

---

## Cosine Similarity Explained

**What is it?**
- Measures how similar two vectors are
- Returns number between -1 and 1
  - 1.0 = Identical
  - 0.0 = No relationship
  - -1.0 = Completely opposite

**Visual Example:**

\`\`\`
Vector Space (simplified to 2D):

        ↑
        │  • Query: "login issues"
        │    [0.8, 0.6]
        │   /
        │  / 25° angle
        │ /
        │• Chunk: "password problems"
        │  [0.9, 0.4]
        │
        │         • Chunk: "team vacation policy"
        │           [0.1, 0.9]
        │
        └──────────────────────→

Cosine Similarity:
• Query ↔ "password problems" = cos(25°) = 0.91 ✅ HIGH
• Query ↔ "vacation policy" = cos(80°) = 0.17 ❌ LOW
\`\`\`

**Mathematical Formula:**

\`\`\`
cosine_similarity(A, B) = (A · B) / (||A|| × ||B||)

Where:
• A · B = Dot product of vectors
• ||A|| = Length (magnitude) of vector A
• ||B|| = Length of vector B
\`\`\`

**In Code:**

\`\`\`python
from sklearn.metrics.pairwise import cosine_similarity

vector_a = [0.8, 0.6, 0.3, ...]  # 384 dimensions
vector_b = [0.9, 0.4, 0.2, ...]  # 384 dimensions

similarity = cosine_similarity([vector_a], [vector_b])[0][0]
# Result: 0.91 (very similar!)
\`\`\`

---

## Data Flow Diagram

\`\`\`
Local instructions.txt File (Full Instructions)
    ↓
LocalInstructionsService.fetch_instructions()
    ↓
Instruction Text (2000+ words)
    ↓
RAGSystem.chunk_text()
    ↓
8 Chunks (300 words each)
    ↓
sentence-transformers model
    ↓
8 Embeddings (384 numbers each)
    ↓
Storage: self.chunks + self.embeddings (in RAM)
    ↓
────────── Knowledge Base Ready ──────────
    ↓
User Query: "I can't login"
    ↓
model.encode(query)
    ↓
Query Embedding (384 numbers)
    ↓
cosine_similarity(query_emb, all_chunk_embs)
    ↓
Similarity Scores: [0.45, 0.62, 0.89, 0.91, ...]
    ↓
Sort & Select Top 3
    ↓
Retrieved Chunks: [chunk4, chunk3, chunk2]
    ↓
Format as Context String
    ↓
Add to Gemini Prompt
    ↓
Gemini Generates Response (with context!)
    ↓
Accurate, Context-Aware Answer ✅
\`\`\`

---

## Performance & Optimization

### Metrics:

| Action | Time | Notes |
|--------|------|-------|
| Load model (first time) | ~2-3s | Downloads 80MB model |
| Build knowledge base | ~1-2s | 8 chunks × embeddings |
| Search query | ~100ms | Compare with 8 chunks |
| Gemini generation | ~2-3s | Network + AI processing |
| **Total (first time)** | **~5-8s** | Model download + setup |
| **Total (subsequent)** | **~2-3s** | Only search + generation |

### Memory Usage:

\`\`\`
sentence-transformers model: ~80MB RAM
8 chunk embeddings (384 × 8): ~24KB
Knowledge base text: ~12KB
──────────────────────────────
Total: ~80MB RAM (mostly model)
\`\`\`

### Optimization Tips:

1. **Model caching:** Model loads once, stays in memory
2. **Pre-build knowledge base:** Build on startup, not per query
3. **Limit chunks:** More chunks = slower search (current: 8 chunks is fast)
4. **Smaller model:** `all-MiniLM-L6-v2` is already optimized (only 80MB)

---

## When RAG is Used vs. Skipped

### RAG is Used For:

✅ **Problem descriptions:**
\`\`\`python
User: "My computer won't start"
# RAG searches for: computer, hardware, technical issues
# Finds relevant team routing instructions
\`\`\`

✅ **Complex questions:**
\`\`\`python
User: "How do I report a billing error?"
# RAG searches for: billing, payment, finance
# Finds specific procedures
\`\`\`

### RAG is Skipped For:

❌ **Simple greetings:**
\`\`\`python
User: "Hi"
# No RAG search (waste of time)
# Direct response: "Hello! How can I help?"
\`\`\`

❌ **First message:**
\`\`\`python
# App just started
# No RAG yet, just initial greeting
\`\`\`

**Code Logic:**

\`\`\`python
if not is_start and st.session_state.rag_initialized:
    if is_greeting:
        rag_context = ""  # Skip RAG for greetings
    else:
        # Use RAG for actual problems
        relevant_chunks = rag_system.search_relevant_context(user_message)
\`\`\`

---

## RAG vs. Without RAG - Comparison

### Example 1: Login Issue

**Without RAG (Generic AI):**
\`\`\`
User: "I can't login"
AI: "Try resetting your password or clearing cookies"
\`\`\`
❌ Generic, might not match company procedures

**With RAG:**
\`\`\`
User: "I can't login"
RAG finds: "Login issues → Technical Support team"
AI: "I'll route this to Technical Support. They specialize in 
     authentication issues. Issue ID: I001"
\`\`\`
✅ Specific, follows company procedures

---

### Example 2: Billing Question

**Without RAG:**
\`\`\`
User: "I was charged twice"
AI: "Contact billing department"
\`\`\`
❌ Vague, no actionable info

**With RAG:**
\`\`\`
User: "I was charged twice"
RAG finds: "Billing errors → Finance team (finance@company.com)"
AI: "I'll forward this to our Finance team who handle billing 
     discrepancies. They'll review and respond within 24 hours. 
     Issue ID: I002"
\`\`\`
✅ Specific team, contact info, timeframe

---

## Session State & Initialization

### When RAG is Built:

\`\`\`python
def initialize_rag_system():
    """Initialize RAG system with instructions from local file."""
    if not st.session_state.rag_initialized:
        try:
            # Build knowledge base for current platform
            st.session_state.rag_system.build_knowledge_base(
                st.session_state.current_platform
            )
            
            st.session_state.rag_initialized = True
            st.sidebar.success(f"✓ RAG system initialized for {st.session_state.current_platform}")
            
        except Exception as e:
            st.sidebar.error(f"RAG initialization failed: {str(e)}")
            st.session_state.rag_initialized = False

# Called in main():
initialize_rag_system()
\`\`\`

### Platform Switching:

\`\`\`python
def switch_platform(platform):
    """Switch between email and slack platforms."""
    st.session_state.current_platform = platform
    
    # Reset RAG - different platform needs different instructions!
    st.session_state.rag_initialized = False
    
    st.rerun()

# Next run will rebuild RAG for new platform
\`\`\`

---

## Troubleshooting

### Common Issues:

#### 1. "RAG: Model not loaded"
**Cause:** sentence-transformers failed to load

**Solution:**
\`\`\`bash
pip install sentence-transformers
pip install torch  # Required dependency
\`\`\`

---

#### 2. "RAG search error"
**Cause:** Embeddings not built or corrupted

**Solution:**
- Click "Refresh RAG" in sidebar
- Restart app
- Check Google Docs is accessible

---

#### 3. Slow first query
**Cause:** Model downloads on first use

**Solution:**
- Normal behavior (2-3 seconds)
- Subsequent queries are fast (<100ms)
- Model cached in memory

---

#### 4. Poor search results
**Cause:** Query doesn't match instruction wording

**Solution:**
- Add more synonyms to instructions
- Use more specific keywords
- Increase `top_k` to return more chunks

---

## Advanced Features

### 1. Adjustable Retrieval Size

\`\`\`python
# Get more context (slower but more comprehensive)
relevant_chunks = rag_system.search_relevant_context(
    user_message, 
    top_k=5  # Return 5 chunks instead of 3
)

# Get less context (faster but might miss info)
relevant_chunks = rag_system.search_relevant_context(
    user_message, 
    top_k=1  # Only best match
)
\`\`\`

---

### 2. Custom Chunk Sizes

\`\`\`python
# Smaller chunks (more precise but might lose context)
chunks = rag_system.chunk_text(text, chunk_size=200, overlap=30)

# Larger chunks (more context but less precise)
chunks = rag_system.chunk_text(text, chunk_size=500, overlap=100)
\`\`\`

---

### 3. Different Embedding Models

\`\`\`python
# Faster, smaller model
model = SentenceTransformer('paraphrase-MiniLM-L3-v2')  # 60MB

# More accurate, larger model
model = SentenceTransformer('all-mpnet-base-v2')  # 420MB

# Multilingual support
model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
\`\`\`

---

## Files in Your System

\`\`\`
merged/main/
├── app32_slack_and_email_with_voice.py  # Main app with RAG
│   ├── Lines 47-54             # sentence_transformers import
│   ├── Lines 187-262           # RAGSystem class
│   ├── Lines 2127-2136         # RAG initialization
│   └── Lines 1408-1498         # RAG integration with Gemini
│
├── voice_handler.py            # Voice processing module (416 lines)
├── ui_components.py            # UI rendering components (409 lines)
├── instructions.txt            # Local instructions file
├── requirements.txt            # Dependencies
└── styles.css                  # Custom CSS styling

merged/md files/
└── HOW_RAG_SYSTEM_WORKS.md     # This file

Required packages:
- sentence-transformers
- torch (auto-installed with sentence-transformers)
- numpy (for vector operations)
\`\`\`

---

## Summary - Key Concepts

### What You Need to Remember:

1. **RAG = Smart Search + AI Generation**
2. **Process:** Instructions → Chunks → Embeddings → Search → Context → AI
3. **Embeddings:** Text converted to numbers (vectors)
4. **Similarity:** Find chunks similar to user query
5. **Context:** Top 3 relevant chunks sent to Gemini
6. **Result:** AI gives accurate, context-aware answers

### Quick Command Reference:

\`\`\`bash
# Install dependencies
pip install sentence-transformers

# Run app (RAG initializes automatically)
streamlit run app32_slack_and_email_with_voice.py

# Update instructions (edit the file directly)
nano instructions.txt  # or use any text editor
\`\`\`

### User Flow:

\`\`\`
User asks question → RAG searches instructions → Finds relevant info → 
AI reads context → Generates accurate answer ✅
\`\`\`

### Benefits:

✅ **Accurate:** Answers based on YOUR documentation  
✅ **Consistent:** Always follows company procedures  
✅ **Fast:** Search takes <100ms  
✅ **Scalable:** Works with large documents  
✅ **Smart:** Understands semantic meaning, not just keywords  

---

**Version:** 2.0.0  
**Last Updated:** March 2, 2026  
**Status:** Production Ready (Modular Architecture)

**Changelog:**
- v2.0.0 (March 2026): Migrated to local instructions.txt, modular architecture with voice_handler.py and ui_components.py
- v1.0.0 (February 2026): Initial version with Google Docs integration

```

# md files\HOW_SLACK_SYSTEM_WORKS.md

```md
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
\`\`\`
User → Chatbot (Savi) → Slack Channel Post → Team Sees Notification → 
Team Clicks Button/Replies → System Detects → User Gets Update ✅
\`\`\`

---

## Complete Slack System Architecture

\`\`\`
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
\`\`\`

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

\`\`\`python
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
\`\`\`

---

### 2. Slack SDK Integration

**What is it?**
- Official Python library for Slack API
- Provides `WebClient` for posting messages
- Handles authentication with bot token
- Supports interactive components (buttons)

**Setup:**

\`\`\`python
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
\`\`\`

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

\`\`\`python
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
\`\`\`

**Result in Slack:**

\`\`\`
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
\`\`\`

---

## Step-by-Step Slack Flow

### Phase 1: User Reports Issue

\`\`\`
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
\`\`\`

---

### Phase 2: Posting to Slack

\`\`\`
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
\`\`\`

---

### Phase 3: Team Interaction (Two Methods)

#### Method A: Button Clicks

\`\`\`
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
\`\`\`

#### Method B: Text Replies

\`\`\`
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
\`\`\`

---

### Phase 4: Status Update & User Notification

\`\`\`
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
\`\`\`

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

\`\`\`bash
# .env file

# Slack Bot Token (starts with xoxb-)
SLACK_BOT_TOKEN=xoxb-1234567890-1234567890123-abcdefghijklmnopqrstuvwx

# Optional: Webhook URL (legacy method)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/T00000000/B00000000/XXXXXXXXXXXXXXXXXXXX
\`\`\`

---

### Flask Webhook Server

**File:** `slack_interaction_handler.py`

**Purpose:**
- Receives button click events from Slack
- Parses interaction payload
- Saves to Supabase database

**Code:**

\`\`\`python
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
\`\`\`

**Running the Server:**

\`\`\`bash
# Terminal 1: Flask
cd "/Users/yasith.imalka/Documents/AI agent/merged"
source "../venv/bin/activate"
python3 slack_interaction_handler.py

# Terminal 2: ngrok
ngrok http 5000

# Copy ngrok URL (https://abc123.ngrok.io)
# Update Slack app Request URL:
# https://abc123.ngrok.io/slack/interactions
\`\`\`

---

## Code Deep Dive

### 1. Posting to Slack with Buttons

\`\`\`python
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
\`\`\`

---

### 2. Checking for Thread Replies

\`\`\`python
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
\`\`\`

---

### 3. Checking for Button Clicks

\`\`\`python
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
\`\`\`

---

### 4. Combined Reply Checking

\`\`\`python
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
\`\`\`

---

## Database Schema

### Slack-Specific Tables

\`\`\`sql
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
\`\`\`

---

## User Experience Flow

### Complete Conversation Example

\`\`\`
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
\`\`\`

---

## Slack Message Formatting

### Markdown Support

Slack supports its own markdown flavor:

\`\`\`python
# Bold
"*This is bold text*" → This is bold text

# Italic
"_This is italic_" → This is italic

# Strike-through
"~Strikethrough~" → Strikethrough

# Code
"`code snippet`" → code snippet

# Code block
"\`\`\`\ncode\nblock\n\`\`\`" → 
\`\`\`
code
block
\`\`\`

# Link
"<https://example.com|Link Text>" → Link Text

# User mention
"<@U12345>" → @username

# Channel mention
"<#C12345>" → #channel-name
\`\`\`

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
\`\`\`
1. Go to Slack channel (#data-team)
2. Type: /invite @Savi Support Bot
3. Bot appears in channel members
4. Now can post messages
\`\`\`

---

#### 3. "Interactive Endpoint Failed"

**Cause:** Flask server not running or ngrok URL outdated

**Solution:**
\`\`\`bash
# Check Flask is running
curl http://localhost:5000/health
# Should return: {"status": "healthy"}

# Check ngrok is running
curl https://abc123.ngrok.io/health
# Should also return: {"status": "healthy"}

# Update Slack Request URL
# Go to Slack App → Interactivity & Shortcuts
# Update Request URL: https://NEW-ngrok-url/slack/interactions
\`\`\`

---

#### 4. "Button Clicks Not Detected"

**Cause:** Database not receiving webhook events

**Solution:**
\`\`\`python
# Check Flask logs for incoming requests
# Should see POST /slack/interactions when button clicked

# Check Supabase table
SELECT * FROM slack_interactions 
WHERE issue_id = 'I001'
ORDER BY created_at DESC;

# If empty, webhook not reaching Flask
# Verify ngrok URL is correct in Slack app settings
\`\`\`

---

#### 5. "Thread Replies Not Showing"

**Cause:** Thread timestamp not saved or channel permissions

**Solution:**
\`\`\`python
# Check thread_ts is stored
print(st.session_state.active_issues['I001']['slack_thread_ts'])
# Should show: "1707563400.123456"

# Verify bot has channel permissions
# Required scopes: channels:history or groups:history
\`\`\`

---

## Performance Considerations

### Auto-Check Frequency

\`\`\`python
# Current: Check every 30 seconds
if current_time - st.session_state.last_check_time > 30:
    check_team_replies_all_issues()

# For real-time, decrease interval
if current_time - st.session_state.last_check_time > 10:  # Every 10 seconds
    check_team_replies_all_issues()

# For low-traffic, increase interval
if current_time - st.session_state.last_check_time > 60:  # Every minute
    check_team_replies_all_issues()
\`\`\`

### Rate Limiting

Slack API has rate limits:

\`\`\`
Tier 1 methods (most common):
• 1 request per second per workspace
• Burst: 10-20 requests

Tier 2 methods (conversations.replies):
• 20 requests per minute

Tier 3 methods (rare):
• 50+ requests per minute
\`\`\`

**Best Practices:**

\`\`\`python
import time

def check_with_rate_limit():
    """Check replies with rate limiting."""
    for issue_id in st.session_state.active_issues:
        replies = slack_manager.check_for_replies(issue_id)
        # ... process replies ...
        
        # Rate limit: 1 request per second
        time.sleep(1)
\`\`\`

---

## Security Best Practices

### 1. Token Security

\`\`\`bash
# ✅ GOOD - Store in .env
SLACK_BOT_TOKEN=xoxb-secret-token-here

# ❌ BAD - Hardcode in code
slack_token = "xoxb-secret-token-here"
\`\`\`

### 2. Webhook Verification

\`\`\`python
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
\`\`\`

### 3. User Input Sanitization

\`\`\`python
def sanitize_slack_message(text):
    """Sanitize user input for Slack."""
    # Remove potentially dangerous characters
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    text = text.replace('&', '&amp;')
    
    return text
\`\`\`

---

## Advanced Features

### 1. Direct Messages to Users

\`\`\`python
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
\`\`\`

---

### 2. Threaded Conversations

\`\`\`python
def reply_in_thread(channel, thread_ts, message):
    """Reply to existing thread."""
    response = client.chat_postMessage(
        channel=channel,
        thread_ts=thread_ts,  # Parent message timestamp
        text=message
    )
    
    return response['ts']
\`\`\`

---

### 3. Update Message After Button Click

\`\`\`python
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
\`\`\`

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

\`\`\`
User Problem → AI Routes → Slack Post → Team Sees → 
Team Clicks Button/Replies → System Detects → User Notified ✅
\`\`\`

### Files Involved:

\`\`\`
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
\`\`\`

---

**Version:** 1.0.0  
**Last Updated:** February 10, 2026  
**Status:** Production Ready

```

# md files\HOW_VOICE_INTEGRATION_WORKS.md

```md
# How Voice Integration Works - Complete Explanation

---

## The Problem - Why Voice Input?

Sometimes it's easier to **speak** your issue than to type it out. Voice input:
- ✅ Faster than typing (especially on mobile)
- ✅ More natural for describing complex problems
- ✅ Accessible for users with typing difficulties
- ✅ Hands-free operation

**Example:** Instead of typing "My computer won't start and I see a blue screen", you just say it!

---

## The Complete System (5 Parts)

\`\`\`
┌─────────────────────────────────────────────────────────────────┐
│                    VOICE INPUT SYSTEM                            │
└─────────────────────────────────────────────────────────────────┘

1. MICROPHONE (Hardware)
   Captures sound waves from your voice
   ↓
   
2. SPEECH RECOGNITION LIBRARY (Python)
   Converts audio to digital format
   ↓
   
3. GOOGLE SPEECH API (Cloud)
   Uses AI to convert audio → text
   ↓
   
4. STREAMLIT SESSION STATE (Memory)
   Stores transcribed text temporarily
   ↓
   
5. INPUT BOX (UI)
   Pre-fills with transcribed text for user to review/edit
\`\`\`

---

## How It Works - Simple Analogy

Imagine voice input like a **translation service at an airport:**

| Voice System | Airport Analogy |
|--------------|----------------|
| **You speaking** | Traveler speaking foreign language |
| **Microphone** | Translator's ears |
| **Python library** | Recording device |
| **Google API** | Professional translator |
| **Text result** | Written translation |
| **Input box** | Document you can review before signing |

**Process:**
1. You speak → Microphone hears
2. Audio captured → Sent to translator (Google)
3. AI processes → Returns written text
4. You review → Edit if needed
5. You submit → Normal chat flow continues

---

## Technical Architecture

### Two Input Methods:

#### Method 1: Real-time Microphone Input
\`\`\`
Click 🎤 Button
    ↓
Microphone Activates (10 seconds listening)
    ↓
You Speak: "I can't login to my account"
    ↓
Audio Captured (binary data)
    ↓
Sent to Google Speech API
    ↓
Returns: "I can't login to my account"
    ↓
Displays in Input Box
    ↓
You Click Send → Normal Chat Flow
\`\`\`

#### Method 2: Upload Audio File
\`\`\`
Click 📁 Upload Audio
    ↓
Select .wav, .mp3, .m4a file
    ↓
File Uploaded to Streamlit
    ↓
Python Reads Audio File
    ↓
Sent to Google Speech API
    ↓
Returns Transcribed Text
    ↓
Displays in Input Box
    ↓
You Click Send → Normal Chat Flow
\`\`\`

---

## Component Breakdown

### 1. VoiceHandler Class

**Location:** `app23_both.py` lines 1060-1421

**What it does:**
- Handles all voice-related operations
- Captures microphone input
- Processes audio files
- Cleans text for speech output (TTS)

**Key Methods:**

\`\`\`python
class VoiceHandler:
    def __init__(self):
        # Initialize speech recognizer and microphone
        self.recognizer = sr.Recognizer()
        self.mic_available = True/False  # Checks if mic works
        
    def listen(self, timeout=10):
        # Captures live audio from microphone for 10 seconds
        # Returns transcribed text
        
    def transcribe_audio_file(self, audio_file):
        # Reads uploaded audio file
        # Returns transcribed text
        
    def speak(self, text):
        # Converts text to speech (optional feature)
        # Plays audio response
\`\`\`

---

### 2. SpeechRecognition Library

**What is it?**
- Python library that handles audio capture
- Works with different speech recognition APIs
- We use Google's free API

**Installation:**
\`\`\`bash
pip install SpeechRecognition
pip install pyaudio  # For microphone access
\`\`\`

**What it does:**
\`\`\`python
import speech_recognition as sr

recognizer = sr.Recognizer()

# For microphone input:
with sr.Microphone() as source:
    audio = recognizer.listen(source, timeout=10)
    text = recognizer.recognize_google(audio)
    # text = "I can't login to my account"
\`\`\`

---

### 3. Google Speech Recognition API

**What is it?**
- Google's cloud service that converts speech to text
- Uses advanced AI/ML models
- FREE for limited use (no API key needed!)

**How it works:**
1. Your audio is sent to Google's servers (encrypted HTTPS)
2. Google's AI analyzes the audio
3. Converts it to text using language models
4. Returns the text back to your app

**Privacy:**
- Audio is processed in the cloud (not stored locally)
- Google may use data to improve their models
- For production, consider alternatives like Whisper (local processing)


# When you call this:
text = recognizer.recognize_google(audio)

# The speech_recognition library does this automatically:
# 1. Converts your audio to FLAC format
# 2. Sends HTTP POST request to: 
#    https://www.google.com/speech-api/v2/recognize
# 3. Includes audio data in request body
# 4. Google processes it (no API key checked)
# 5. Returns JSON: {"results": [{"transcript": "your text"}]}
# 6. Library parses response and gives you the text

---

PortAudio = The engine that actually talks to your Mac's microphone
PyAudio = Python wrapper so you can control PortAudio from Python
SpeechRecognition = Easy-to-use library built on top of PyAudio
Your code = Uses SpeechRecognition, which uses PyAudio, which uses PortAudio, which uses macOS CoreAudio, which accesses your microphone 🎤

## The Complete Voice Input Flow

### Step-by-Step Process:

\`\`\`
┌──────────────────────────────────────────────────────────────┐
│  STEP 1: User Opens Streamlit App                            │
│  VoiceHandler initializes, checks if microphone available    │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 2: User Clicks "🎤 Voice Input" Button                 │
│  UI shows: "🎤 Listening... Speak now!"                      │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 3: Microphone Activates                                │
│  Adjusts for background noise (500ms calibration)            │
│  Starts listening for speech (max 10 seconds)                │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 4: User Speaks                                         │
│  User: "My computer won't start"                             │
│  Microphone captures audio waves → digital audio buffer      │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 5: Send to Google API                                  │
│  Audio buffer sent via HTTPS to Google servers               │
│  Request: [binary audio data]                                │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 6: Google Processes Audio                              │
│  AI analyzes speech patterns, language, accent               │
│  Converts audio → text using ML models                       │
│  Response: {"transcript": "my computer won't start"}         │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 7: Display Success Message                             │
│  UI shows: "✅ Heard: My computer won't start"               │
│  Text stored in session state                                │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 8: Pre-fill Input Box                                  │
│  Input box auto-fills with: "My computer won't start"        │
│  User can review, edit, or submit as-is                      │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 9: User Reviews & Clicks Send                          │
│  Session state cleared (last_voice_text = None)              │
│  Message enters normal chat processing                       │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 10: Normal Chat Flow                                   │
│  AI analyzes message → Routes to team → Creates issue        │
└──────────────────────────────────────────────────────────────┘
\`\`\`

---

## Code Deep Dive

### 1. How Microphone Input Works

**UI Button (app23_both.py):**
\`\`\`python
# Around line 3255-3365
if SPEECH_RECOGNITION_AVAILABLE and voice_handler and voice_handler.mic_available:
    voice_col1, voice_col2 = st.columns([1, 1])
    
    with voice_col1:
        if st.button("🎤 Voice Input", use_container_width=True):
            with st.spinner("🎤 Listening... Speak now!"):
                # Call the listen method
                transcribed_text = voice_handler.listen(timeout=10)
                
                if transcribed_text:
                    # Store in session state
                    st.session_state.last_voice_text = transcribed_text
                    st.success(f"✅ Heard: {transcribed_text}")
                    st.rerun()  # Refresh UI to show in input box
\`\`\`

**VoiceHandler.listen() Method:**
\`\`\`python
def listen(self, timeout=10, phrase_time_limit=None):
    """Listen for speech and convert to text."""
    if not self.recognizer or not self.mic_available:
        return None, "❌ Microphone not available"
    
    try:
        # Open microphone
        with sr.Microphone() as source:
            # Adjust for background noise
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            
            # Listen for audio (max timeout seconds)
            audio = self.recognizer.listen(
                source, 
                timeout=timeout,
                phrase_time_limit=phrase_time_limit
            )
            
            # Send to Google API
            text = self.recognizer.recognize_google(audio)
            
            return text.strip(), None
            
    except sr.WaitTimeoutError:
        return None, "⏱️ No speech detected within timeout"
    except sr.UnknownValueError:
        return None, "❓ Could not understand audio"
    except sr.RequestError as e:
        return None, f"🌐 API error: {str(e)}"
\`\`\`

---

### 2. How Audio File Upload Works

**UI Upload Widget:**
\`\`\`python
with voice_col2:
    uploaded_audio = st.file_uploader(
        "📁 Upload Audio",
        type=['wav', 'mp3', 'm4a', 'ogg', 'flac'],
        key="audio_uploader"
    )
    
    if uploaded_audio and uploaded_audio != st.session_state.last_audio_file:
        with st.spinner("🎧 Transcribing audio file..."):
            # Process the uploaded file
            transcribed_text = voice_handler.transcribe_audio_file(uploaded_audio)
            
            if transcribed_text:
                st.session_state.last_voice_text = transcribed_text
                st.session_state.last_audio_file = uploaded_audio
                st.success(f"✅ Transcribed: {transcribed_text}")
                st.rerun()
\`\`\`

**VoiceHandler.transcribe_audio_file() Method:**
\`\`\`python
def transcribe_audio_file(self, audio_file):
    """Transcribe an uploaded audio file to text."""
    if not self.recognizer:
        return None, "❌ Speech recognition not available"
    
    try:
        # Save uploaded file temporarily
        temp_path = f"temp_audio_{uuid.uuid4()}.wav"
        
        with open(temp_path, "wb") as f:
            f.write(audio_file.read())
        
        # Read audio file
        with sr.AudioFile(temp_path) as source:
            audio = self.recognizer.record(source)
        
        # Send to Google API
        text = self.recognizer.recognize_google(audio)
        
        # Clean up temp file
        os.remove(temp_path)
        
        return text.strip(), None
        
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return None, f"❌ Error: {str(e)}"
\`\`\`

---

### 3. How Pre-fill Works

**Session State Storage:**
\`\`\`python
# Session state initialization
if "last_voice_text" not in st.session_state:
    st.session_state.last_voice_text = None
\`\`\`

**Input Box Pre-fill:**
\`\`\`python
# Check if there's voice text to pre-fill
default_text = ""
if st.session_state.last_voice_text:
    default_text = st.session_state.last_voice_text

# Text input with pre-filled value
user_input = st.text_input(
    "",
    value=default_text,  # Pre-fill with voice text
    placeholder="Type your message or use voice input...",
    key="user_input"
)
\`\`\`

**Clear After Submit:**
\`\`\`python
if submitted and user_input.strip():
    # Clear the voice text so it doesn't re-appear
    if st.session_state.last_voice_text:
        st.session_state.last_voice_text = None
    
    # Process the message normally
    # ... rest of chat logic
\`\`\`

---

## Voice Response Feature (Optional TTS)

Your system also includes **Text-to-Speech (TTS)** - the agent can speak responses!

### ⚠️ IMPORTANT: TTS Uses DIFFERENT System Than Speech Recognition

**Speech-to-Text (STT)** and **Text-to-Speech (TTS)** are TWO COMPLETELY SEPARATE systems:

\`\`\`
┌─────────────────────────────────────────────────────────────┐
│  SPEECH RECOGNITION (STT) - Microphone → Text               │
├─────────────────────────────────────────────────────────────┤
│  Your Voice → Microphone → PortAudio → PyAudio              │
│       ↓                                                      │
│  SpeechRecognition library                                  │
│       ↓                                                      │
│  HTTPS → Google Web Speech API (Cloud) ✅ ALWAYS GOOGLE     │
│       ↓                                                      │
│  Returns: "I can't login to my account"                     │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  TEXT-TO-SPEECH (TTS) - Text → Audio                        │
├─────────────────────────────────────────────────────────────┤
│  Agent text: "I understand you're having login issues"      │
│       ↓                                                      │
│  VoiceHandler.speak()                                       │
│       ↓                                                      │
│  [OPTION 1] pyttsx3 → macOS NSSpeechSynthesizer             │
│             (100% LOCAL - No Google! 🎯 PREFERRED)          │
│       OR                                                     │
│  [OPTION 2] gTTS → HTTPS → Google TTS API (Cloud)           │
│       ↓                                                      │
│  Audio plays through speakers                               │
└─────────────────────────────────────────────────────────────┘
\`\`\`

### Comparison Table: STT vs TTS

| Feature | Speech Recognition (STT) | Text-to-Speech (TTS) |
|---------|-------------------------|----------------------|
| **Library** | `speech_recognition` | `pyttsx3` or `gTTS` |
| **Google API** | ✅ Web Speech API (always) | ❌ Local (pyttsx3) or ✅ TTS API (gTTS) |
| **Direction** | Audio → Text | Text → Audio |
| **Internet Required** | ✅ Yes (always) | ❌ No (pyttsx3) / ✅ Yes (gTTS) |
| **Privacy** | ⚠️ Audio sent to Google | ✅ 100% Local (pyttsx3) / ⚠️ Text sent to Google (gTTS) |
| **Voice Quality** | N/A | 🔊 Natural voices (pyttsx3 uses Siri on Mac) / 🤖 Robotic (gTTS) |
| **Speed** | 1-3 seconds | Instant (pyttsx3) / 1-2 seconds (gTTS) |
| **Cost** | FREE (rate-limited ~50/day) | FREE (both options) |
| **Offline Capable** | ❌ No | ✅ Yes (pyttsx3) / ❌ No (gTTS) |

---

### How Your System Chooses TTS Engine

**Code Location:** Lines 34-43 in your app

\`\`\`python
# System tries to load TTS engines in order of preference
TTS_ENGINE = None

try:
    import pyttsx3
    TTS_ENGINE = "pyttsx3"  # ✅ PREFERRED - Local, fast, natural voices
    print("✅ Using pyttsx3 - Offline TTS with system voices")
except ImportError:
    try:
        from gtts import gTTS
        TTS_ENGINE = "gtts"  # ⚠️ FALLBACK - Requires internet
        print("⚠️ Using gTTS - Online TTS via Google")
    except ImportError:
        TTS_ENGINE = None  # ❌ No TTS available
        print("❌ No TTS engine available")
\`\`\`

**What happens:**
1. **First choice:** Load `pyttsx3` (offline, uses your Mac's built-in voices)
2. **If pyttsx3 fails:** Try `gTTS` (online, uses Google TTS API)
3. **If both fail:** Disable voice responses

---

### Option 1: pyttsx3 (Offline, Local) - PREFERRED ✅

**What it is:**
- Python wrapper for operating system's native TTS engines
- On macOS: Uses **NSSpeechSynthesizer** (same voices as Siri!)
- On Windows: Uses **SAPI5** (Microsoft Speech API)
- On Linux: Uses **eSpeak** or **Festival**

**How it works:**
\`\`\`python
import pyttsx3

# Initialize engine
engine = pyttsx3.init()

# Configure voice properties
engine.setProperty('rate', 150)    # Speed (words per minute)
engine.setProperty('volume', 0.9)  # Volume (0.0 to 1.0)

# Speak text
engine.say("I understand you're having login issues")
engine.runAndWait()  # Blocks until speech finishes
\`\`\`

**Technical Flow:**
\`\`\`
Your code: engine.say("Hello")
    ↓
pyttsx3 library
    ↓
macOS: NSSpeechSynthesizer (Objective-C API)
    ↓
Core Audio framework
    ↓
Audio driver
    ↓
Speakers output audio
\`\`\`

**Advantages:**
- ✅ 100% offline - no internet required
- ✅ 100% private - nothing sent to cloud
- ✅ Natural voices (on Mac, uses same voices as Siri)
- ✅ Instant response - no network latency
- ✅ Free - no API costs
- ✅ Reliable - no rate limits

**Disadvantages:**
- ⚠️ Voice quality varies by OS
- ⚠️ Limited voice options
- ⚠️ Harder to install on some systems (requires system dependencies)

---

### Option 2: gTTS (Google Text-to-Speech) - FALLBACK ⚠️

**What it is:**
- Python library that uses Google Translate's TTS service
- Sends text to Google servers
- Returns MP3 audio file

**How it works:**
\`\`\`python
from gtts import gTTS
import os

# Create TTS object
tts = gTTS(text="I understand you're having login issues", lang='en', slow=False)

# Save to temporary file
tts.save("temp_response.mp3")

# Play the audio file
os.system("afplay temp_response.mp3")  # macOS
# or use playsound library for cross-platform

# Clean up
os.remove("temp_response.mp3")
\`\`\`

**Technical Flow:**
\`\`\`
Your code: gTTS(text="Hello")
    ↓
gTTS library
    ↓
HTTPS POST → translate.google.com/translate_tts
    ↓
Google TTS API processes text
    ↓
Returns MP3 audio file
    ↓
Save to temp file
    ↓
Play audio file through speakers
\`\`\`

**Advantages:**
- ✅ High-quality, natural-sounding voices
- ✅ Multiple languages supported (100+ languages)
- ✅ Easy to install (`pip install gtts`)
- ✅ Consistent quality across platforms
- ✅ Free (uses unofficial Google Translate TTS)

**Disadvantages:**
- ⚠️ Requires internet connection
- ⚠️ Text sent to Google servers (privacy concern)
- ⚠️ Slower (network latency + file I/O)
- ⚠️ Unofficial API - could break anytime
- ⚠️ May have rate limits
- ⚠️ Requires temp file storage

---

### How TTS Works in Your System

**Complete Flow:**

\`\`\`
┌──────────────────────────────────────────────────────────────┐
│  STEP 1: Agent Generates Response                            │
│  Gemini AI: "I understand you're having login issues. Let    │
│   me help! ✅ I've forwarded this to Technical Support..."   │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 2: Check if Voice Responses Enabled                    │
│  if st.session_state.voice_responses_enabled:                │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 3: Clean Text for Speech                               │
│  VoiceHandler.clean_text_for_speech()                        │
│  - Remove emojis (✅, 📧, 💬)                                 │
│  - Remove markdown (**bold**, *italic*)                      │
│  - Remove issue IDs (Issue: I001)                            │
│  - Remove technical details (#channel, timestamps)           │
│  - Remove URLs                                                │
│  Result: "I understand you're having login issues. Let me    │
│           help! I've forwarded this to Technical Support."   │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 4: Check TTS Engine                                    │
│  if TTS_ENGINE == "pyttsx3":                                 │
│      → Use local system voices (PREFERRED)                   │
│  elif TTS_ENGINE == "gtts":                                  │
│      → Use Google TTS (FALLBACK)                             │
└────────────────────────┬─────────────────────────────────────┘
                         ↓
┌──────────────────────────────────────────────────────────────┐
│  STEP 5A: pyttsx3 Path (Local)                               │
│  engine.say(clean_text)                                      │
│  engine.runAndWait()                                         │
│  → macOS NSSpeechSynthesizer speaks immediately              │
│  → User hears response through speakers                      │
└──────────────────────────────────────────────────────────────┘
                         OR
┌──────────────────────────────────────────────────────────────┐
│  STEP 5B: gTTS Path (Google)                                 │
│  1. Create gTTS object with clean text                       │
│  2. Save to temp MP3 file                                    │
│  3. Play MP3 file                                            │
│  4. Delete temp file                                         │
│  → User hears response through speakers                      │
└──────────────────────────────────────────────────────────────┘
\`\`\`

---

### VoiceHandler.speak() Method - Complete Code

\`\`\`python
def speak(self, text):
    """Convert text to speech (optional feature)."""
    if not text:
        return None
    
    try:
        # STEP 1: Clean text for natural speech
        clean_text = self.clean_text_for_speech(text)
        
        if not clean_text:
            return None
        
        # STEP 2: Choose TTS engine and generate speech
        
        if TTS_ENGINE == "pyttsx3" and self.tts_engine:
            # OPTION 1: Use pyttsx3 for offline TTS (PREFERRED)
            # This uses your Mac's built-in voices (same as Siri)
            self.tts_engine.say(clean_text)
            self.tts_engine.runAndWait()  # Blocks until speech finishes
            return True
            
        elif TTS_ENGINE == "gtts":
            # OPTION 2: Use Google TTS (requires internet)
            from gtts import gTTS
            import tempfile
            
            # Create TTS audio
            tts = gTTS(text=clean_text, lang='en', slow=False)
            
            # Save to temporary file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
            tts.save(temp_file.name)
            
            # Return file path for Streamlit st.audio() widget
            return temp_file.name
            
        else:
            # No TTS engine available
            return None
            
    except Exception as e:
        st.warning(f"⚠️ Text-to-speech failed: {str(e)}")
        return None
\`\`\`

---

### clean_text_for_speech() Method - Why It's Needed

**Problem:** Agent responses contain formatting that sounds terrible when spoken:

\`\`\`python
# Original response:
"I understand you're having login issues. Let me help! 😊

✅ I've forwarded this to Technical Support (Issue: I001). 
They'll get back to you soon!

📧 To keep you updated, could you please share your email address?"
\`\`\`

If you speak this directly, the TTS engine will try to pronounce:
- Emojis: "face with smiling eyes and smiling mouth"
- Checkmarks: "white heavy check mark"
- Issue IDs: "issue colon eye zero zero one"
- Email symbols: "envelope symbol"

**Solution:** Clean text before speaking:

\`\`\`python
def clean_text_for_speech(self, text):
    """Clean text for natural-sounding speech output."""
    
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Remove issue notifications (technical details)
    text = re.sub(r'I\'ve (?:notified|forwarded).*?Issue: I\d{3}[^.]*\.', '', text)
    
    # Remove interactive buttons references
    text = re.sub(r'They\'ll respond using.*?Cannot Solve\.', '', text)
    
    # Remove contact info requests (already shown in UI)
    text = re.sub(r'📧\s*To keep you updated.*?address\?', '', text)
    text = re.sub(r'💬\s*Want real-time updates.*?Slack ID!', '', text)
    
    # Remove ALL emojis
    emoji_pattern = re.compile("["
        u"\U0001F600-\U0001F64F"  # emoticons
        u"\U0001F300-\U0001F5FF"  # symbols & pictographs
        u"\U0001F680-\U0001F6FF"  # transport & map symbols
        "]+", flags=re.UNICODE)
    text = emoji_pattern.sub('', text)
    
    # Remove markdown formatting
    text = re.sub(r'\*+', '', text)  # Remove asterisks
    text = re.sub(r'_+', '', text)   # Remove underscores
    
    # Remove parenthetical content (technical details)
    text = re.sub(r'\([^)]*\)', '', text)
    
    # Remove hashtags and @mentions
    text = re.sub(r'#[\w-]+', '', text)
    text = re.sub(r'@[\w-]+', '', text)
    
    # Replace abbreviations with spoken words
    text = text.replace('e.g.', 'for example')
    text = text.replace('i.e.', 'that is')
    text = text.replace('ID', 'I D')
    
    # Clean up whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text
\`\`\`

**Result:**
\`\`\`
"I understand you're having login issues. Let me help!"
\`\`\`

Much better for speech! 🎯

---

### Testing TTS on Your System

**Check which TTS engine is active:**

\`\`\`python
# Add this to your app or run in Python console:
if TTS_ENGINE == "pyttsx3":
    print("✅ Using pyttsx3 - Offline TTS")
    print("Voice source: macOS NSSpeechSynthesizer (Siri voices)")
elif TTS_ENGINE == "gtts":
    print("⚠️ Using gTTS - Online TTS")
    print("Voice source: Google Translate TTS API")
else:
    print("❌ No TTS engine available")
\`\`\`

**Test voice output manually:**

\`\`\`python
# Test pyttsx3:
import pyttsx3
engine = pyttsx3.init()
engine.say("Hello, this is a test of offline text to speech")
engine.runAndWait()

# List available voices on your Mac:
voices = engine.getProperty('voices')
for voice in voices:
    print(f"Voice: {voice.name}")
    # You'll see: Alex, Samantha, Victoria, etc.

# Change voice:
engine.setProperty('voice', voices[0].id)  # Use first voice

# Test gTTS:
from gtts import gTTS
tts = gTTS(text="Hello, this is a test of Google text to speech", lang='en')
tts.save("test.mp3")
# Play test.mp3 to hear the result
\`\`\`

---

### Privacy Comparison

| What Google Knows | Speech Recognition (STT) | pyttsx3 (TTS) | gTTS (TTS) |
|-------------------|-------------------------|---------------|------------|
| **Your audio** | ✅ Yes (sent to cloud) | ❌ No (100% local) | ❌ No (only text) |
| **Your text** | ❌ No (audio only) | ❌ No (100% local) | ✅ Yes (text sent) |
| **Your IP address** | ✅ Yes | ❌ No | ✅ Yes |
| **Usage patterns** | ✅ Yes (may track) | ❌ No | ✅ Yes (may track) |
| **Voice profile** | ✅ Possible | ❌ No | ❌ No |

**For Maximum Privacy:**
- Use **pyttsx3** for TTS (100% local)
- Consider **Whisper** for STT (local processing)

---

### Performance Comparison

| Metric | pyttsx3 (Local) | gTTS (Google) |
|--------|----------------|---------------|
| **Response time** | <100ms (instant) | 1-2 seconds (network) |
| **Voice quality** | Natural (Siri voices) | Very natural (Google) |
| **Reliability** | 100% (offline) | 95% (network dependent) |
| **Internet required** | ❌ No | ✅ Yes |
| **File I/O** | ❌ No temp files | ✅ Creates temp MP3 |
| **Memory usage** | Low | Medium (file caching) |

---

### Installation & Setup

**Install pyttsx3 (recommended):**
\`\`\`bash
# macOS (usually works out of the box):
pip install pyttsx3

# If you get errors, install dependencies:
brew install espeak  # Optional, for better voices

# Linux:
sudo apt-get install espeak ffmpeg libespeak1
pip install pyttsx3

# Windows:
pip install pyttsx3
# (Uses built-in SAPI5, no extra dependencies)
\`\`\`

**Install gTTS (fallback):**
\`\`\`bash
pip install gtts

# Also need audio player:
pip install playsound  # Cross-platform audio playback
# or use system player (afplay on Mac, mpg123 on Linux)
\`\`\`

---

### Switching Between TTS Engines

**Force specific engine:**

\`\`\`python
# In your app, before VoiceHandler initialization:

# Force pyttsx3:
import pyttsx3
TTS_ENGINE = "pyttsx3"

# Force gTTS:
from gtts import gTTS
TTS_ENGINE = "gtts"

# Disable TTS:
TTS_ENGINE = None
\`\`\`

**Dynamic switching:**

\`\`\`python
class VoiceHandler:
    def speak(self, text, prefer_offline=True):
        """Speak with engine preference."""
        
        if prefer_offline and TTS_ENGINE == "pyttsx3":
            # Use offline first
            self._speak_pyttsx3(text)
        elif TTS_ENGINE == "gtts":
            # Fall back to online
            self._speak_gtts(text)
        else:
            # No TTS available
            pass
\`\`\`

---

### Summary: STT vs TTS

**Remember:**

1. **Speech-to-Text (STT)**:
   - ALWAYS uses Google Web Speech API
   - ALWAYS requires internet
   - Audio → Text conversion
   - Used for microphone input

2. **Text-to-Speech (TTS)**:
   - Two options: pyttsx3 (local) OR gTTS (Google)
   - pyttsx3 works OFFLINE (preferred)
   - Text → Audio conversion
   - Used for voice responses

3. **They are COMPLETELY SEPARATE systems!**
   - Different libraries
   - Different APIs
   - Different purposes
   - Different privacy implications

---

## Data Flow Diagram

\`\`\`
Physical Sound Wave
    ↓ (Microphone hardware)
Sound → Electrical Signal
    ↓ (Audio driver)
Electrical → Digital Audio
    ↓ (Python: sr.Microphone())
Digital Audio Buffer (bytes)
    ↓ (Network: HTTPS)
Google API Server
    ↓ (AI/ML Processing)
Speech → Text Conversion
    ↓ (Network: HTTPS response)
JSON Response: {"transcript": "text"}
    ↓ (Python: parse response)
Text String: "I can't login"
    ↓ (Streamlit session state)
st.session_state.last_voice_text = "I can't login"
    ↓ (UI: st.text_input value parameter)
Input Box Pre-filled
    ↓ (User clicks Send)
Normal Chat Processing
    ↓
AI analyzes → Routes to team → Creates issue
\`\`\`

---

## Error Handling

### Common Errors and Solutions:

#### 1. "Microphone not available"
**Cause:** No microphone detected or permission denied

**Solution:**
\`\`\`python
# Check in code:
if not voice_handler.mic_available:
    st.warning("🎤 No microphone detected")
\`\`\`

**User fix:**
- Check microphone is connected
- Grant browser microphone permissions
- Check system audio settings

---

#### 2. "No speech detected within timeout"
**Cause:** No audio detected in 10 seconds

**Solution:**
- User needs to speak louder
- Check microphone volume settings
- Reduce background noise

---

#### 3. "Could not understand audio"
**Cause:** Google API couldn't transcribe the audio

**Solution:**
- Speak more clearly
- Reduce background noise
- Check microphone quality
- Try again with shorter sentences

---

#### 4. "API error: [Errno -9997] Invalid sample rate"
**Cause:** Audio format not supported

**Solution:**
\`\`\`python
# Code handles this by using default sample rate
recognizer = sr.Recognizer()
recognizer.energy_threshold = 4000  # Adjust sensitivity
\`\`\`

---

## Performance Metrics

| Action | Time | Notes |
|--------|------|-------|
| Click button | <100ms | Instant |
| Noise adjustment | ~500ms | Auto-calibrate |
| Listen (typical) | 2-5s | Depends on speech length |
| API processing | 1-3s | Network dependent |
| Display result | <100ms | Instant |
| **Total (typical)** | **3-8s** | For 3-10 word phrase |

---

## Privacy & Security

### What Google Knows:

1. ✅ **Your audio** - Sent to Google for processing
2. ✅ **Your IP address** - Standard web request
3. ❌ **Who you are** - No authentication, anonymous
4. ❌ **Your chat history** - Only the audio clip, not context

### Data Storage:

- **Your computer:** Audio NOT stored (temp files deleted)
- **Google servers:** Audio processed in real-time, may be used to improve models
- **Streamlit session:** Only text stored, cleared on browser close

### For Production:

Consider using **Whisper** (OpenAI) for local processing:
\`\`\`python
# Whisper runs locally, no data sent to cloud
import whisper

model = whisper.load_model("base")
result = model.transcribe("audio.mp3")
text = result["text"]
\`\`\`

---

## Browser Compatibility

### Microphone Input:
- ✅ Chrome (macOS, Windows, Linux) - Best support
- ✅ Firefox (macOS, Windows, Linux)
- ✅ Safari (macOS) - May need permissions
- ✅ Edge (Windows)
- ❌ Mobile browsers - Limited support

### Audio Upload:
- ✅ All modern browsers
- ✅ All operating systems
- ✅ Mobile browsers (iOS, Android)

---

## Testing the Voice System

### Quick Test:

1. **Open Streamlit app**
2. **Click "🎤 Voice Input"**
3. **Speak clearly:** "Test message"
4. **Watch for:** "✅ Heard: Test message"
5. **Check input box:** Should show "Test message"
6. **Click Send:** Message should be processed normally

### Troubleshooting Tests:

**Test 1: Microphone Detection**
\`\`\`python
# Run in Python:
import speech_recognition as sr
print(sr.Microphone.list_microphone_names())
# Should show list of available microphones
\`\`\`

**Test 2: Audio Capture**
\`\`\`python
# Run test_voice.py
python3 test_voice.py
# Follow prompts to test mic
\`\`\`

**Test 3: File Upload**
- Create a voice memo on your phone
- Export as .m4a or .mp3
- Upload in Streamlit
- Should transcribe successfully

---

## Advanced Features

### 1. Multi-language Support

Currently English only, but can support other languages:

\`\`\`python
# Spanish
text = recognizer.recognize_google(audio, language='es-ES')

# French
text = recognizer.recognize_google(audio, language='fr-FR')

# Japanese
text = recognizer.recognize_google(audio, language='ja-JP')
\`\`\`

### 2. Custom Timeout

\`\`\`python
# Shorter timeout (5 seconds)
text = voice_handler.listen(timeout=5)

# Longer timeout (30 seconds)
text = voice_handler.listen(timeout=30)
\`\`\`

### 3. Phrase Time Limit

\`\`\`python
# Limit individual phrase to 5 seconds
text = voice_handler.listen(timeout=30, phrase_time_limit=5)
\`\`\`

---

## Files in Your System

\`\`\`
merged/
├── app23_both.py                # Main app with voice features
│   ├── Lines 27-43             # Voice imports
│   ├── Lines 1060-1421         # VoiceHandler class
│   ├── Lines 3098-3109         # Session state
│   └── Lines 3255-3365         # UI components
│
├── test_voice.py               # Test script for voice
├── ARCHITECTURE.md             # Voice system architecture
├── HOW_VOICE_INTEGRATION_WORKS.md  # This file
└── requirements.txt            # Dependencies

Required packages:
- SpeechRecognition
- pyaudio (for microphone)
- gtts (for text-to-speech)
- playsound (for playing audio)
\`\`\`

---

## Summary - Key Concepts

### What You Need to Remember:

1. **Voice input = Microphone → Google API → Text**
2. **Two methods:** Live mic or upload audio file
3. **Pre-fill feature:** Text appears in input box for review
4. **Session state:** Temporarily stores transcribed text
5. **Privacy:** Audio sent to Google (consider Whisper for local)

### Quick Command Reference:

\`\`\`bash
# Install dependencies
pip install SpeechRecognition pyaudio gtts

# Test microphone
python3 test_voice.py

# Run Streamlit app
streamlit run app23_both.py
\`\`\`

### User Flow:

\`\`\`
User clicks 🎤 → Speaks → AI transcribes → Review text → Send → Normal chat
\`\`\`

### That's it! Voice input makes your chatbot more accessible and user-friendly! 🎤✨

---

**Version:** 1.0.0  
**Last Updated:** February 9, 2026  
**Status:** Production Ready


########################################################################################
For Production Use:
If you need reliability, switch to a proper API:

**Option 1: Google Cloud Speech-to-Text (Paid)**

from google.cloud import speech

client = speech.SpeechClient()
# Requires API key and billing

**Option 2: Whisper (Local, Free, Private)**

import whisper

model = whisper.load_model("base")
result = model.transcribe("audio.mp3")
# Runs on your computer, no internet needed!

**Option 3: AssemblyAI (Paid, simple)**

import assemblyai as aai

aai.settings.api_key = "your-key"
transcriber = aai.Transcriber()
# Easy to use, good accuracy
```

# md files\janashakthi_gap_analysis.md

```md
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

\`\`\`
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
\`\`\`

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

\`\`\`python
problem_keywords = [
    # existing generic ones...
    'claim', 'policy', 'premium', 'maturity', 'coverage', 'benefit',
    'surrender', 'loan', 'nominee', 'death benefit', 'lapsed',
    'renewal', 'receipt', 'certificate', 'document', 'hospital',
    'accident', 'critical illness', 'policy number', 'how much'
]
\`\`\`

---

## 🔴 What Needs to Be Built (New Features)

### New Feature 1 — Premium & Benefit Calculator
**ROI:** Very High | **Effort:** Medium (2–3 days)

This is the most impactful new feature. Build it as a **Streamlit sidebar widget** or **inline chat trigger**.

**How to implement:**

\`\`\`python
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
\`\`\`

**UI:** Add a "💰 Calculator" tab in the sidebar. Trigger it in chat when user asks "how much will I get" or "what is the premium."

**Gemini Integration:** When the AI detects a calculator intent, it responds with a structured prompt that the app intercepts and routes to the calculator widget — similar to how JSON routing currently works.

---

### New Feature 2 — Policy Information Assistant (FAQ + Dynamic)
**ROI:** Very High | **Effort:** Low (already 80% done via RAG)

The RAG system + Gemini already handles this. The key steps:

1. **Populate `instructions.txt`** with full product knowledge (policy names, benefits, premiums, riders, exclusions, claim limits). The richer this file, the better.
2. **Add policy lookup by Policy ID:** A simple text pattern match:

\`\`\`python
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
\`\`\`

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

\`\`\`python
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
\`\`\`

**Trigger detection in `get_gemini_response()`:** When user says "I want to claim" or "my father passed away" or "I was hospitalized," the AI outputs a special JSON flag:

\`\`\`json
{"intent": "claim_guidance", "claim_type": "death_claim"}
\`\`\`

The app intercepts this and starts the guided flow.

---

### New Feature 4 — Policy Status Checker
**ROI:** High | **Effort:** Medium (depends on backend access)

**For demo / MVP (mock data):**

\`\`\`python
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
\`\`\`

**For production:** Connect to Janashakthi's existing policy management system (if they expose an API or database). The Supabase layer already provides the connection pattern.

**Chat trigger:** When user provides a policy number (detected by regex), automatically call `check_policy_status()` and display results in chat — no AI routing needed for this.

---

## 🗺️ Complete Implementation Roadmap

\`\`\`mermaid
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
\`\`\`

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

\`\`\`mermaid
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
\`\`\`

---

*Generated: 2026-05-03 | Based on analysis of `app34_slack_and_email_with_voice.py` (2595 lines), `instructions.txt`, `ui_components.py`, `voice_handler.py`, `requirements.txt`*

```

# README.md

```md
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

\`\`\`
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
\`\`\`

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- A Gmail account with [App Password](https://myaccount.google.com/apppasswords) enabled
- A [Slack App](https://api.slack.com/apps) with `chat:write`, `im:write`, `users:read` scopes
- A [Supabase](https://supabase.com) project
- A [Google AI Studio](https://aistudio.google.com/app/apikey) API key

### 1. Clone the Repository
\`\`\`bash
git clone https://github.com/your-username/AI-agent.git
cd "AI agent"
\`\`\`

### 2. Create & Activate a Virtual Environment

\`\`\`bash
# Create the virtual environment
python -m venv venv
\`\`\`

**Activate it:**

\`\`\`powershell
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
\`\`\`

\`\`\`bash
# Windows (Command Prompt)
venv\Scripts\activate.bat

# macOS / Linux
source venv/bin/activate
\`\`\`

> ✅ You'll see `(venv)` at the start of your terminal prompt when it's active.
> 
> ⚠️ **Windows PowerShell tip:** If you get an execution policy error, run:
> \`\`\`powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> \`\`\`

### 3. Install Dependencies
\`\`\`bash
pip install -r main/requirements.txt
\`\`\`

> **Note on PyAudio (Windows):** If `pip install PyAudio` fails, download the matching `.whl` from [Christoph Gohlke's site](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio) and install manually.

### 4. Configure Environment Variables
\`\`\`bash
cp main/.env.example main/.env
\`\`\`

Edit `main/.env` and fill in your credentials:
\`\`\`env
GEMINI_API_KEY=your_gemini_api_key_here
SYSTEM_PASSWORD=your_gmail_app_password_here
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token-here
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your_supabase_anon_key_here
\`\`\`

### 5. Set Up Supabase Tables
Create the following tables in your Supabase project:

\`\`\`sql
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
\`\`\`

### 6. Run the Application

Make sure your virtual environment is active (you should see `(venv)` in the terminal), then run:

\`\`\`powershell
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
streamlit run main/app34_slack_and_email_with_voice.py
\`\`\`

\`\`\`bash
# macOS / Linux
source venv/bin/activate
streamlit run main/app34_slack_and_email_with_voice.py
\`\`\`

Open your browser at: **http://localhost:8501**

> 🌐 Also accessible on your local network at: **http://\<your-ip\>:8501**

---

### ⚡ Quick Start (returning users)

Once the project is already set up, just run these 3 commands:

\`\`\`powershell
# 1. Go to project folder
cd "path\to\AI-agent"

# 2. Activate venv
.\venv\Scripts\Activate.ps1

# 3. Run the app
streamlit run main/app34_slack_and_email_with_voice.py
\`\`\`

> 🛑 To stop the app, press **Ctrl + C** in the terminal.

---

## 🧪 Testing the Chatbot

### Sample Customer Queries

#### Policy Helpdesk (Level 1)
\`\`\`
"What is an endowment plan?"
"How much is the premium for a 20-year life insurance policy?"
"My policy lapsed 2 weeks ago. Can I reinstate it?"
"I want to update my nominee details."
\`\`\`

#### Claims Team (Level 2) — triggers guided flow
\`\`\`
"My mother passed away and she had a policy with Janashakthi."
"I was hospitalized for 5 days last month and want to claim."
"My policy is maturing next month. How do I get my payout?"
"I was just diagnosed with cancer. Does my policy cover this?"
\`\`\`

#### Senior Support (Level 3)
\`\`\`
"My claim was rejected and I want to appeal."
"I have a complaint about my insurance agent."
"Janashakthi has not paid my claim for 3 months. I need to escalate this."
\`\`\`

#### Policy Status Checker (automatic)
\`\`\`
"My policy number is LF123456. Can you check the status?"
"What is the status of policy LF789012?"
\`\`\`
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

```

# SHAKTHI_DEMO_GUIDE.md

```md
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
\`\`\`text
Hello
\`\`\`
or
\`\`\`text
Hey Shakthi, good morning!
\`\`\`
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
\`\`\`text
What happens to a children's savings plan if the parent passes away?
\`\`\`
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
   \`\`\`text
   Can you check policy LF123456?
   \`\`\`
2. **Expected Response:** Shakthi outputs a card containing:
   * Policyholder Name & Number
   * Status Tag: `✅ Active` (green)
   * Sum Assured, Monthly Premium, Next Due Date, and Nominee details.
3. Type:
   \`\`\`text
   Check status for LF345678
   \`\`\`
4. **Expected Response:** Shakthi displays the card with status `⚠️ Lapsed` (red) and adds:
   * *"This policy is lapsed. I can guide you on reinstatement options."*

---

## 6. Interactive Claim Guidance (Claim Flows)

### What it does
If the user indicates they want to make a claim (Death, Hospitalization, Maturity, or Critical Illness), Shakthi initiates an **interactive step-by-step guidance flow**. Instead of dumping all instructions at once, she leads the user through the process, prompting them at each stage.

### How to Demo
1. **Trigger the flow**:
   \`\`\`text
   My father passed away last week. He had a policy and I need to file a claim.
   \`\`\`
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

\`\`\`
┌────────────────────────────────────────────────────────┐
│               SUPPORT LEVEL PIPELINE                   │
├────────────────────────────────────────────────────────┤
│  LEVEL 1: Policy Helpdesk (General plans, premiums)   │
│  LEVEL 2: Claims Team (Death, Hospitalization claims)  │
│  LEVEL 3: Senior Support (Disputes, Appeals, Complaints)│
└────────────────────────────────────────────────────────┘
\`\`\`

### How to Demo
* **Level 1 Route**:
  \`\`\`text
  How do I change the nominee on my plan?
  \`\`\`
  → *Routes to Policy Helpdesk (#policy-helpdesk / helpdesk@janashakthi.lk)*
* **Level 2 Route**:
  \`\`\`text
  I want to submit bills for my hospitalization.
  \`\`\`
  → *Routes to Claims Team (#claims-team / claims@janashakthi.lk)*
* **Level 3 Route**:
  \`\`\`text
  My claim was rejected and I want to appeal the decision.
  \`\`\`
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

## 9. Insurance Calculator

### What it does
When a user asks about returns, payouts, or calculates premiums, a **live interactive calculator widget** automatically slides open in the sidebar, allowing quick premium and maturity estimations.

### How to Demo
1. Ask in chat:
   \`\`\`text
   How much will I get when my endowment plan matures?
   \`\`\`
2. **Expected Behavior**: The sidebar's **"🧮 Insurance Calculator"** panel automatically expands.
3. In the sidebar calculator, input:
   * **Sum Assured**: `1,000,000` (Rs. 1 Million)
   * **Annual Premium**: `48,000`
   * **Policy Term (Years)**: `20`
   * **Estimated Annual Bonus Rate**: `4.5` (%)
4. Click **Calculate**.
5. **Expected Output**: A breakdown showing:
   * Total Premiums Paid: `Rs. 960,000`
   * Accumulated Bonuses: `Rs. 900,000`
   * Estimated Maturity Payout: `Rs. 1,900,000`

---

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
   \`\`\`text
   critical illness conditions
   \`\`\`
4. Click **Search**.
5. Observe the top-scoring chunks retrieved, their cosine similarity values (e.g., `0.78`), and the file source (`faq_riders_premiums_benefits.txt`).

---

## 12. Context-Aware Follow-Up

### What it does
Shakthi keeps track of the active policy number and the last 3 turns of conversation, allowing seamless conversational follow-ups.

### How to Demo
1. Ask about a policy:
   \`\`\`text
   Check status for LF123456
   \`\`\`
2. Shakthi displays the card for the 20-year Endowment plan.
3. Follow up with:
   \`\`\`text
   Can I get a loan against this?
   \`\`\`
   *Shakthi remembers the plan type is an Endowment policy and answers based on endowment loan eligibility rules.*
4. Follow up with:
   \`\`\`text
   What riders can I attach to it?
   \`\`\`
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
\`\`\`text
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
\`\`\`

```

