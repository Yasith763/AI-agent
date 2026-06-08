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
    from calculator import render_calculator_sidebar, calculate_endowment, calculate_term
    CALCULATOR_AVAILABLE = True
except ImportError:
    CALCULATOR_AVAILABLE = False
    def calculate_endowment(*a, **kw): return {}
    def calculate_term(*a, **kw): return {}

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
    render_invite_widget,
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
# Inline Calculator Functions
# ────────────────────────────────────────────────

_CALC_PARAMS_KEY = "_calc_pending_params"

def _get_pending_calc_params() -> dict:
    """Return or initialize the dict that accumulates calculator params across turns."""
    if _CALC_PARAMS_KEY not in st.session_state:
        st.session_state[_CALC_PARAMS_KEY] = {}
    return st.session_state[_CALC_PARAMS_KEY]


def _merge_extracted_into_pending(extracted: dict):
    """Merge freshly-extracted values into the pending params dict."""
    pending = _get_pending_calc_params()
    if "age"        in extracted: pending["age"]        = extracted["age"]
    if "sum"        in extracted: pending["sum"]        = extracted["sum"]
    if "term"       in extracted: pending["term"]       = extracted["term"]
    if "plan"       in extracted: pending["plan"]       = extracted["plan"]
    if "frequency"  in extracted: pending["frequency"]  = extracted["frequency"]
    if "bonus_rate" in extracted: pending["bonus_rate"] = extracted["bonus_rate"]


def detect_missing_calc_params(pending: dict) -> list:
    """Return a list of parameter names that are still missing."""
    missing = []
    if "age" not in pending:  missing.append("age")
    if "sum" not in pending:  missing.append("sum_assured")
    if "term" not in pending: missing.append("policy_term")
    # plan defaults to Endowment if not specified — not required
    return missing


import re as _bare_re

def _try_parse_bare_followup(user_text: str, last_asked: list) -> dict:
    """
    When the user replies with a bare value (e.g. just '20', '30', '500000',
    'endowment', 'term plan') in response to a specific missing-param question,
    try to parse it contextually.

    `last_asked` is a list like ['policy_term'], ['age'], ['sum_assured'],
    or a combination.  Returns a dict of newly parsed values.
    """
    raw = user_text.strip()
    result = {}

    # ── Plan type from bare word ─────────────────────────────────
    lower = raw.lower()
    if any(k in lower for k in ["endowment", "savings", "maturity"]):
        result["plan"] = "Endowment Plan"
    elif any(k in lower for k in ["term", "protection", "pure"]):
        result["plan"] = "Term Life Plan"

    # ── Bare number interpretation ────────────────────────────────
    num_match = _bare_re.fullmatch(r"[\d,\.]+", raw.replace(" ", ""))
    if num_match:
        try:
            num = float(num_match.group().replace(",", ""))
        except ValueError:
            num = None

        if num is not None:
            # Priority: match against what was last asked
            if "policy_term" in last_asked and 5 <= num <= 30:
                term_val = int(round(num / 5) * 5)
                result["term"] = max(5, term_val)
            elif "age" in last_asked and 18 <= num <= 75:
                result["age"] = int(num)
            elif "sum_assured" in last_asked and num >= 50_000:
                result["sum"] = int(num)
            else:
                # Guess by magnitude if no context
                if 18 <= num <= 75:
                    result["age"] = int(num)
                elif 5 <= num <= 30:
                    term_val = int(round(num / 5) * 5)
                    result["term"] = max(5, term_val)
                elif num >= 50_000:
                    result["sum"] = int(num)

    return result


def run_inline_calculation(pending: dict) -> str:
    """
    Run the appropriate calculator using accumulated params and return
    a pre-formatted HTML string ready to be shown in the chat bubble.
    """
    age         = pending.get("age", 30)
    sum_assured = pending.get("sum", 500_000)
    term        = pending.get("term", 20)
    plan        = pending.get("plan", "Endowment Plan")
    frequency   = pending.get("frequency", "Monthly")
    bonus_rate  = pending.get("bonus_rate", 4.5)

    if plan == "Term Life Plan":
        result = calculate_term(age, sum_assured, term, frequency)
    else:
        result = calculate_endowment(age, sum_assured, term, frequency, bonus_rate)

    age_note  = f" <span style='font-size:0.75em;color:#6A8AB0;'>(nearest table: {result['age_used']})</span>"  if result['age_used']  != age  else ""
    term_note = f" <span style='font-size:0.75em;color:#6A8AB0;'>(nearest table: {result['term_used']} yrs)</span>" if result['term_used'] != term else ""

    # ── Section builder helpers ───────────────────────────────────
    def row(label, value, highlight=False):
        val_style = "color:#C8A84B;font-weight:700;" if highlight else "color:#E8EDF8;"
        return (
            f"<div style='display:flex;justify-content:space-between;"
            f"padding:0.28rem 0;border-bottom:1px solid rgba(255,255,255,0.04);'>"
            f"<span style='font-size:0.82rem;color:#8FA3C8;'>{label}</span>"
            f"<span style='font-size:0.88rem;{val_style}'>{value}</span>"
            f"</div>"
        )

    def section_header(emoji, title):
        return (
            f"<div style='font-size:0.78rem;font-weight:700;color:#C8A84B;"
            f"letter-spacing:0.05em;margin:0.8rem 0 0.35rem;text-transform:uppercase;'>"
            f"{emoji}&nbsp;{title}</div>"
        )

    # ── Build HTML ────────────────────────────────────────────────
    html_parts = []

    # Intro line
    html_parts.append(
        f"<div style='margin-bottom:0.6rem;font-size:0.9rem;'>"
        f"Here&rsquo;s your <strong>{plan}</strong> estimate! &#128522;"
        f"</div>"
    )

    # Card wrapper
    html_parts.append(
        "<div style='background:linear-gradient(135deg,#141c34,#101e3a);"
        "border:1px solid rgba(200,168,75,0.35);border-radius:12px;"
        "padding:1rem 1.1rem;margin-top:0.2rem;'>"
    )

    # — Policy details
    html_parts.append(section_header("&#128203;", "Policy Details"))
    html_parts.append(row(f"Age{age_note}",           f"{age} yrs"))
    html_parts.append(row("Sum Assured",               f"Rs.&nbsp;{sum_assured:,.0f}"))
    html_parts.append(row(f"Policy Term{term_note}",   f"{result['term_used']} yrs"))
    html_parts.append(row("Payment Frequency",         frequency))

    # — Premium
    html_parts.append(section_header("&#128176;", "Premium Estimate"))
    html_parts.append(row(f"{frequency} Premium",                    f"Rs.&nbsp;{result['premium_per_period']:,.0f}", highlight=True))
    html_parts.append(row("Annual Premium",                           f"Rs.&nbsp;{result['annual_premium']:,.0f}"))
    html_parts.append(row(f"Total Paid over {result['term_used']} yrs", f"Rs.&nbsp;{result['total_premiums']:,.0f}"))

    if plan == "Endowment Plan":
        # — Maturity
        html_parts.append(section_header("&#127919;", "Maturity Benefits"))
        html_parts.append(row(f"Accumulated Bonus ({bonus_rate}% p.a.)", f"Rs.&nbsp;{result['accumulated_bonus']:,.0f}"))
        html_parts.append(
            f"<div style='display:flex;justify-content:space-between;"
            f"padding:0.45rem 0;margin-top:0.4rem;"
            f"border-top:1px solid rgba(200,168,75,0.3);'>"
            f"<span style='font-size:0.88rem;font-weight:700;color:#E8EDF8;'>&#127942;&nbsp;Estimated Maturity Payout</span>"
            f"<span style='font-size:1.05rem;font-weight:800;color:#C8A84B;'>Rs.&nbsp;{result['maturity_value']:,.0f}</span>"
            f"</div>"
        )
    else:
        html_parts.append(section_header("&#8505;&#65039;", "Term Life Plan Note"))
        html_parts.append(
            f"<div style='font-size:0.82rem;color:#8FA3C8;padding:0.3rem 0;'>"
            f"Pure protection plan &mdash; no maturity payout. Your nominee receives "
            f"<strong style='color:#E8EDF8;'>Rs.&nbsp;{sum_assured:,.0f}</strong> as a death benefit."
            f"</div>"
        )

    # Close card
    html_parts.append(
        "<div style='font-size:0.7rem;color:#4A5A7A;margin-top:0.75rem;line-height:1.4;'>"
        "* Estimates based on standard actuarial rates. Actual values depend on underwriting "
        "&amp; declared bonuses. Call <strong style='color:#6A8AB0;'>011&nbsp;2&nbsp;348&nbsp;348</strong> for a personalised quote."
        "</div>"
    )
    html_parts.append("</div>")

    # Closing prompt
    html_parts.append(
        "<div style='margin-top:0.65rem;font-size:0.85rem;'>"
        "Would you like to adjust the frequency, plan type, or any other detail? &#128522;"
        "</div>"
    )

    return "".join(html_parts)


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
# Invite New Members (outreach feature)
# ────────────────────────────────────────────────
APP_BASE_URL = (os.getenv("APP_BASE_URL") or "http://localhost:8501").rstrip("/")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def build_invite_overview():
    """Build a friendly plain-text overview of our insurance plans from the RAG
    knowledge base. Result is cached on session_state so a batch of invites only
    computes it once. Falls back to the raw retrieved chunks if Gemini polish fails."""
    cached = st.session_state.get("_invite_overview_cache")
    if cached:
        return cached

    chunks = []
    try:
        if st.session_state.get("rag_initialized") and st.session_state.get("rag_system"):
            chunks = st.session_state.rag_system.search_relevant_context(
                "overview of all insurance plans and benefits we offer", top_k=5
            )
    except Exception:
        chunks = []

    raw_context = "\n".join(chunks).strip()

    # Default fallback if the knowledge base returned nothing.
    overview = (
        "At Janashakthi we offer a range of insurance plans to suit every need:\n"
        "  • Endowment Plans — protection plus guaranteed savings\n"
        "  • Term Insurance — affordable pure life protection\n"
        "  • Unit-Linked Plans (ULIP) — market-linked growth\n"
        "  • Children's Plans — secure your child's education & future\n"
        "  • Savings Plans — disciplined savings with attractive returns"
    )
    if raw_context:
        overview = raw_context

    # Optional Gemini polish into a warm, short marketing summary.
    try:
        prompt = (
            "Write a warm, friendly invitation summary (under 120 words, plain text, "
            "no markdown headings) for a prospective customer describing the insurance "
            "plans below. Use simple bullet points where helpful.\n\n"
            f"PLAN INFORMATION:\n{overview}"
        )
        polished = get_gemini_response(
            user_message=prompt, is_start=False, history="", is_greeting=False
        )
        if polished and polished.strip():
            overview = polished.strip()
    except Exception:
        pass  # keep the unpolished overview

    st.session_state._invite_overview_cache = overview
    return overview


def send_invites(raw_emails):
    """Parse, validate and email an invitation to each prospect.
    Returns {"sent": [...], "failed": [...], "invalid": [...]}."""
    import urllib.parse

    # Split on commas, semicolons, whitespace and newlines.
    candidates = [tok.strip() for tok in re.split(r"[\s,;]+", raw_emails or "") if tok.strip()]

    seen = set()
    valid, invalid = [], []
    for addr in candidates:
        low = addr.lower()
        if low in seen:
            continue
        seen.add(low)
        (valid if _EMAIL_RE.match(addr) else invalid).append(addr)

    result = {"sent": [], "failed": [], "invalid": invalid}
    if not valid:
        return result

    overview = build_invite_overview()
    subject = "You're invited to explore Janashakthi insurance plans"

    for addr in valid:
        accept_url = f"{APP_BASE_URL}/?invite=accept&email={urllib.parse.quote(addr)}"
        body = (
            "Hello!\n\n"
            "We'd love to introduce you to Shakthi, our Janashakthi insurance assistant.\n\n"
            f"{overview}\n\n"
            "If you'd like to learn more, just accept the invitation below and start "
            "chatting with Shakthi — ask for a quote, compare plans, or check a policy:\n\n"
            f"👉 Accept & start chatting with Shakthi:\n{accept_url}\n\n"
            "Talk soon,\nThe Janashakthi Team"
        )
        try:
            ok = email_manager.send_email(addr, subject, body)
            (result["sent"] if ok else result["failed"]).append(addr)
        except Exception:
            result["failed"].append(addr)

    return result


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

    # ────────────────────────────────────────────────
    # Handle invite Accept link: http://localhost:8501/?invite=accept&email=...
    # ────────────────────────────────────────────────
    if st.query_params.get("invite") == "accept" and not st.session_state.get("_invite_handled"):
        st.session_state._invite_handled = True
        invited_email = st.query_params.get("email")
        if invited_email and not st.session_state.user_email:
            st.session_state.user_email = invited_email  # prefill so contact form is ready
        st.session_state.show_invite_welcome = True
        st.query_params.clear()  # prevent re-trigger on rerun/refresh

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
        render_invite_widget(send_invites)
    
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

        if st.session_state.pop("show_invite_welcome", False):
            # Personalized welcome for someone arriving via an invitation Accept link.
            validated_greeting = (
                "👋 Welcome! Thanks for accepting our invitation. I'm Shakthi, your "
                "Janashakthi insurance assistant. I can walk you through our Endowment, "
                "Term, ULIP, Children's and Savings plans, give you a premium quote, or "
                "check a policy — what would you like to explore first?"
            )
        else:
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
        
        # ── Calculator intent: perform inline calculation or ask for missing params ──
        calc_intercepted = False
        if detect_calculator_intent(user_input):
            st.session_state.show_calculator = True  # still open sidebar widget

            # Extract whatever the user just provided
            freshly_extracted = extract_calculator_values(user_input)

            # Also check if this is a follow-up that answers a missing-param question
            # e.g. user just said "I'm 30" or "500,000" in response to our prompt
            _pending_before = _get_pending_calc_params()
            _merge_extracted_into_pending(freshly_extracted)
            pending = _get_pending_calc_params()

            missing = detect_missing_calc_params(pending)

            if missing:
                # Ask for the missing parameters in a friendly, natural way
                _questions = {
                    "age":          "your **age**",
                    "sum_assured":  "the **sum assured** (e.g., Rs. 500,000)",
                    "policy_term":  "the **policy term** in years (e.g., 20 years)",
                }
                missing_labels = [_questions[m] for m in missing]
                if len(missing_labels) == 1:
                    ask_str = missing_labels[0]
                elif len(missing_labels) == 2:
                    ask_str = f"{missing_labels[0]} and {missing_labels[1]}"
                else:
                    ask_str = ", ".join(missing_labels[:-1]) + f", and {missing_labels[-1]}"

                _plan_note = ""
                if "plan" not in pending:
                    _plan_note = "\n\nAlso, are you looking at an **Endowment Plan** (savings + life cover, with maturity payout) or a **Term Life Plan** (pure protection, no maturity benefit)? I'll default to Endowment if you're unsure."

                calc_reply = (
                    f"I'd be happy to calculate your premium and maturity value! 😊\n\n"
                    f"To give you an accurate estimate, could you please tell me {ask_str}?"
                    f"{_plan_note}"
                )
                # Record what we just asked so bare-number replies can be interpreted
                st.session_state["_calc_last_asked"] = missing
                st.session_state.chat_history.append({
                    "role": "agent",
                    "message": calc_reply,
                    "timestamp": now_str,
                })
                if supabase_service.use_supabase:
                    supabase_service.save_chat_message(
                        role="agent", message=calc_reply,
                        platform=st.session_state.current_platform
                    )
                calc_intercepted = True

            else:
                # All required params present — run the calculation!
                calc_response = run_inline_calculation(pending)
                # Clear pending params after a successful calculation
                st.session_state[_CALC_PARAMS_KEY] = {}
                st.session_state.chat_history.append({
                    "role": "agent",
                    "message": calc_response,
                    "timestamp": now_str,
                })
                if supabase_service.use_supabase:
                    supabase_service.save_chat_message(
                        role="agent", message=calc_response,
                        platform=st.session_state.current_platform
                    )
                calc_intercepted = True

        # ── Handle follow-up answers to missing-param questions ──────────────
        # If there are pending calc params and no explicit calculator intent
        # detected, check if the user is answering our question about age/sum/term.
        elif _CALC_PARAMS_KEY in st.session_state and st.session_state[_CALC_PARAMS_KEY]:
            freshly_extracted = extract_calculator_values(user_input)

            # If the structured extractor found nothing, try context-aware bare parsing
            if not freshly_extracted:
                last_asked = st.session_state.get("_calc_last_asked", [])
                freshly_extracted = _try_parse_bare_followup(user_input, last_asked)

            if freshly_extracted:  # user provided at least one new value
                _merge_extracted_into_pending(freshly_extracted)
                pending = _get_pending_calc_params()
                missing = detect_missing_calc_params(pending)
                if not missing:
                    calc_response = run_inline_calculation(pending)
                    st.session_state[_CALC_PARAMS_KEY] = {}
                    st.session_state.pop("_calc_last_asked", None)
                    st.session_state.chat_history.append({
                        "role": "agent",
                        "message": calc_response,
                        "timestamp": now_str,
                    })
                    if supabase_service.use_supabase:
                        supabase_service.save_chat_message(
                            role="agent", message=calc_response,
                            platform=st.session_state.current_platform
                        )
                    calc_intercepted = True
                else:
                    _questions = {
                        "age":          "your **age**",
                        "sum_assured":  "the **sum assured** (e.g., Rs. 500,000)",
                        "policy_term":  "the **policy term** in years (e.g., 20 years)",
                    }
                    missing_labels = [_questions[m] for m in missing]
                    if len(missing_labels) == 1:
                        ask_str = missing_labels[0]
                    elif len(missing_labels) == 2:
                        ask_str = f"{missing_labels[0]} and {missing_labels[1]}"
                    else:
                        ask_str = ", ".join(missing_labels[:-1]) + f", and {missing_labels[-1]}"
                    calc_reply = f"Thanks! Just one more thing — could you share {ask_str}? 😊"
                    # Update what we just asked
                    st.session_state["_calc_last_asked"] = missing
                    st.session_state.chat_history.append({
                        "role": "agent",
                        "message": calc_reply,
                        "timestamp": now_str,
                    })
                    if supabase_service.use_supabase:
                        supabase_service.save_chat_message(
                            role="agent", message=calc_reply,
                            platform=st.session_state.current_platform
                        )
                    calc_intercepted = True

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
                        'Lapsed': "⚠️ This policy is currently lapsed — I can walk you through the reinstatement options whenever you're ready.",
                        'Matured': "🎉 This policy has matured — I can connect you with our team to start the payout process.",
                        'Active': "✅ Your policy is active and in good standing.",
                    }.get(status, "")

                    lookup_msg = (
                        f"I found your policy — here are the latest details:\n\n"
                        f"{card_html}\n\n"
                        f"{followup_hint}\n\n"
                        f"Is there anything else I can help you with — claims, premium payments, or questions about your plan?"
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
                        f"I couldn't find a policy matching {detected_pid} in our system. "
                        f"This might be a typo, or the policy may not be in our demo database. "
                        f"Please double-check the number on your policy document — or I can connect you "
                        f"with our Policy Helpdesk team, who can look it up directly. 😊\n\n"
                        f"Demo policies you can try: LF123456, LF789012, LF345678, LF901234, LF111111, LF222222."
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
        if not policy_intercepted and not claim_intercepted and not calc_intercepted:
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
        if not policy_intercepted and not claim_intercepted and not calc_intercepted:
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