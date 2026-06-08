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

/* Hide Streamlit chrome while keeping the sidebar toggle reachable */
#MainMenu, footer { visibility: hidden; }
header { visibility: visible !important; }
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

/* ── Policy Status Card (rich agent attachment) ── */
.vault-policy-card {
  background: linear-gradient(150deg, #0F1A30 0%, #131D38 100%);
  border: 1px solid rgba(212,175,106,0.28);
  border-radius: var(--radius-md);
  padding: 0.95rem 1.05rem;
  margin: 0.55rem 0 0.35rem;
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.03), 0 4px 18px rgba(0,0,0,0.28);
  animation: fadeIn 0.35s ease both;
}
.vpc-head {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  margin-bottom: 0.85rem;
}
.vpc-icon {
  width: 38px; height: 38px;
  flex-shrink: 0;
  border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
  background: var(--gold-dim);
  border: 1px solid rgba(212,175,106,0.3);
  color: var(--gold);
}
.vpc-id { display: flex; align-items: center; gap: 0.7rem; min-width: 0; flex: 1; }
.vpc-name {
  font-size: 0.92rem; font-weight: 700; color: var(--text-primary);
  line-height: 1.2; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.vpc-no {
  font-size: 0.7rem; color: var(--gold);
  letter-spacing: 0.03em; margin-top: 0.12rem;
}
.vpc-status {
  margin-left: auto;
  display: inline-flex; align-items: center; gap: 0.38rem;
  padding: 0.28rem 0.72rem;
  border-radius: 999px;
  font-size: 0.72rem; font-weight: 700;
  letter-spacing: 0.02em;
  white-space: nowrap;
  flex-shrink: 0;
}
.vpc-status .vpc-dot {
  width: 7px; height: 7px; border-radius: 50%;
  background: currentColor;
  box-shadow: 0 0 7px currentColor;
}
.vpc-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.5rem 0.6rem;
}
.vpc-cell {
  display: flex; flex-direction: column; gap: 0.18rem;
  padding: 0.5rem 0.65rem;
  background: rgba(255,255,255,0.025);
  border: 1px solid rgba(255,255,255,0.05);
  border-radius: var(--radius-sm);
}
.vpc-cell.vpc-span { grid-column: 1 / -1; }
.vpc-k {
  font-size: 0.62rem; font-weight: 700;
  letter-spacing: 0.06em; text-transform: uppercase;
  color: var(--text-muted);
}
.vpc-v {
  font-size: 0.83rem; font-weight: 500;
  color: var(--text-primary); line-height: 1.35;
  word-break: break-word;
}
@media (max-width: 640px) {
  .vpc-grid { grid-template-columns: 1fr; }
}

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
# Raw HTML blocks (e.g. the policy status card) are wrapped in these sentinels
# so they bypass the markdown→HTML mangling below — otherwise the per-line
# "\n → <br>" conversion stretches their layout apart.
_HTML_BLOCK_RE = _re.compile(r'<!--VAULTCARD-->(.*?)<!--/VAULTCARD-->', _re.S)


def _format_inline(text: str) -> str:
    """Apply lightweight markdown→HTML formatting to a plain-text segment."""
    formatted = text
    # Force newlines before inline list items or bold/italic titles
    formatted = _re.sub(r'(?<!\n)\s+(?=[\*\-]\s*\*?[A-Z])', r'<br><br>', formatted)
    formatted = _re.sub(r'(?<!\n)\s+(?=\*\*[A-Z])', r'<br><br>', formatted)
    formatted = _re.sub(r'(?<!\n)\s+(?=\*[A-Z].*?:)', r'<br><br>', formatted)

    # Bold
    formatted = _re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', formatted)

    # Convert newlines to line breaks
    formatted = formatted.replace('\n', '<br>')

    # Convert list markers to bullets
    formatted = _re.sub(r'(?m)^[\*\-]\s+', '• ', formatted)
    formatted = formatted.replace('<br>* ', '<br>• ')
    formatted = formatted.replace('<br>- ', '<br>• ')
    formatted = formatted.replace('<br><br>* ', '<br><br>• ')
    formatted = formatted.replace('<br><br>- ', '<br><br>• ')

    # Italics
    formatted = _re.sub(r'(?<![\*\w])\*(?!\s)(.*?)(?<!\s)\*(?![\*\w])', r'<em>\1</em>', formatted)
    return formatted


def _format_message(message) -> str:
    """Format a message for display, preserving raw HTML card blocks.

    Text segments get the markdown→HTML treatment; anything wrapped in the
    VAULTCARD sentinel is emitted verbatim so its layout is not mangled by the
    newline-to-<br> conversion.
    """
    if not isinstance(message, str):
        return message

    if '<!--VAULTCARD-->' not in message:
        return _format_inline(message)

    out = []
    last = 0
    for m in _HTML_BLOCK_RE.finditer(message):
        before = message[last:m.start()].strip()
        if before:
            out.append(_format_inline(before))
        out.append(m.group(1).strip())  # raw HTML card — emitted as-is
        last = m.end()
    after = message[last:].strip()
    if after:
        out.append(_format_inline(after))
    return ''.join(out)


def render_message(role: str, message: str, timestamp: str):
    """Render a chat message — Vault bubble layout."""

    # Format text, keeping any raw HTML card blocks intact.
    formatted = _format_message(message)

    if role == "system":
        st.markdown(f"""
        <div class="vault-msg system" style="margin:0.25rem auto;">
          <div class="vault-bubble system-bubble">{formatted}</div>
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
            <div class="vault-bubble agent-bubble">{formatted}</div>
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
            <div class="vault-bubble user-bubble">{formatted}</div>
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


def render_invite_widget(send_invites_callback):
    """Render the 'Invite New Members' outreach section.

    Lets a staff user paste a set of prospect email addresses and email each of
    them an invitation describing our insurance plans with an Accept link.
    """
    st.divider()
    _section("Invite New Members", "email")
    st.markdown(
        '<p style="font-size:0.71rem;color:#6A8AB0;margin:0 0 0.5rem;">'
        'Paste prospect emails (comma or newline separated)</p>',
        unsafe_allow_html=True,
    )
    emails = st.text_area(
        "Emails",
        key="invite_emails",
        placeholder="alice@example.com, bob@example.com",
        label_visibility="collapsed",
    )
    if st.button("Send Invites", use_container_width=True, type="primary"):
        if emails and emails.strip():
            with st.spinner("Sending invitations..."):
                result = send_invites_callback(emails)
            if result["sent"]:
                st.success(f"Sent {len(result['sent'])} invite(s).")
            if result["invalid"]:
                st.warning(f"Skipped invalid: {', '.join(result['invalid'])}")
            if result["failed"]:
                st.error(f"Failed: {', '.join(result['failed'])}")
            if not result["sent"] and not result["failed"] and not result["invalid"]:
                st.warning("No valid email addresses found.")
        else:
            st.warning("Enter at least one email address.")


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
        ("💰", "Quote for Rs. 500k Endowment (30 yrs)"),
        ("🛡️", "What is an Endowment Plan?"),
        ("🔍", "Check my policy status"),
        ("📋", "How do I make a claim?"),
        ("📈", "What is surrender value?"),
        ("🔄", "How to reinstate a lapsed policy?"),
        ("🏥", "Documents needed for a hospital claim?"),
        ("👶", "Tell me about Children's Plans"),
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
    "quote for", "premium for", "cost for",
    "calculate my insurance",
    # cost/price questions
    "how much would", "how much does", "how much is a",
    "how much would a", "how much does a", "policy cost", "plan cost",
    "cost of a policy", "cost of the policy", "insurance cost",
    "how much to pay", "what would i pay", "what do i pay",
    "what will i pay", "how much should i pay",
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