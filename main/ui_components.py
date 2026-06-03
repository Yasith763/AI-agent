"""
UI Components Module
Handles all frontend/UI rendering for the Shakthi — Janashakthi Life Insurance Assistant.
"""

import os
import streamlit as st
from datetime import datetime

try:
    from calculator import render_calculator_sidebar
    _CALCULATOR_AVAILABLE = True
except ImportError:
    _CALCULATOR_AVAILABLE = False

# ────────────────────────────────────────────────
# CSS Styling
# ────────────────────────────────────────────────
def load_custom_css():
    """Load custom CSS from external file (resolved relative to this module)."""
    # Use __file__ so the path is always correct regardless of CWD
    _dir = os.path.dirname(os.path.abspath(__file__))
    css_file = os.path.join(_dir, "styles.css")

    # Fallback: also check project root (one level up)
    if not os.path.exists(css_file):
        css_file = os.path.join(os.path.dirname(_dir), "styles.css")

    if os.path.exists(css_file):
        with open(css_file, 'r', encoding='utf-8') as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    else:
        st.warning("⚠️ styles.css file not found. Using default styling.")


# ────────────────────────────────────────────────
# Header Components
# ────────────────────────────────────────────────
def render_header():
    """Render the main header with platform info."""
    platform = st.session_state.current_platform
    platform_name = "Slack" if platform == "slack" else "Email"
    platform_badge = "slack-badge" if platform == "slack" else "email-badge"
    header_class = "header-container" if platform == "slack" else "header-container email-header"
    
    st.markdown(f"""
    <div class="{header_class}">
        <h1 class="header-title">🏛️ Shakthi — Janashakthi Life Insurance Assistant</h1>
        <p class="header-subtitle">
            Platform: <span class="platform-badge {platform_badge}">{platform_name}</span> | 
            Session: {st.session_state.session_id} | 
            Active Issues: {len(st.session_state.active_issues)} | 
            Status: <span class="status-badge">{st.session_state.current_state.title()}</span>
        </p>
    </div>
    """, unsafe_allow_html=True)


def render_agent_status():
    """Render agent status indicator — modern glassmorphism card."""
    platform = st.session_state.current_platform
    agent_class = "agent-status-container" if platform == "slack" else "agent-status-container email-agent-status"
    avatar_class = "agent-avatar" if platform == "slack" else "agent-avatar email-avatar"

    # Contact status pill — build outside f-string to avoid nested brace issues
    if platform == 'email':
        if st.session_state.user_email:
            contact_status = "<span style='color:#00d9a6'>&#10003; Email set</span>"
        else:
            contact_status = "<span style='color:#C8A84B'>&#9679; Email needed</span>"
    else:
        if st.session_state.user_slack_id:
            contact_status = "<span style='color:#00d9a6'>&#10003; Slack ID set</span>"
        else:
            contact_status = "<span style='color:#C8A84B'>&#9679; Slack ID needed</span>"

    # Issue count badge — build fully outside f-string
    issue_count = len(st.session_state.active_issues)
    if issue_count > 0:
        label = "issue" if issue_count == 1 else "issues"
        issue_sep = (
            f"&nbsp;&bull;&nbsp;"
            f"<span style='background:rgba(200,168,75,0.15);color:#C8A84B;"
            f"padding:0.08rem 0.5rem;border-radius:999px;"
            f"font-size:0.68rem;font-weight:700;"
            f"border:1px solid rgba(200,168,75,0.3);'>"
            f"{issue_count} {label}</span>"
        )
    else:
        issue_sep = ""

    html_content = f"""<div class="{agent_class}">
    <div class="{avatar_class}">S</div>
    <div class="agent-info">
        <h3>Shakthi &mdash; Janashakthi Insurance Assistant</h3>
        <p class="agent-status"><span style="color:#00d9a6;font-weight:600;">&#11044; Online</span>&nbsp;&bull;&nbsp;{contact_status}{issue_sep}</p>
    </div>
</div>"""
    st.markdown(html_content, unsafe_allow_html=True)


# ────────────────────────────────────────────────
# Message Rendering
# ────────────────────────────────────────────────
def render_message(role, message, timestamp):
    """Render a chat message bubble — modern glassmorphism style."""
    if role == "system":
        st.markdown(f"""
        <div class="message-bubble system-message">
            <div class="message-content system-bubble">
                {message}
            </div>
            <div class="message-time">{timestamp}</div>
        </div>
        """, unsafe_allow_html=True)

    elif role == "agent":
        st.markdown(f"""
        <div class="message-bubble agent-message">
            <div style="display:flex;align-items:flex-end;gap:0.5rem;">
                <div style="
                    width:30px;height:30px;border-radius:50%;
                    background:linear-gradient(135deg,#003B8E,#C8A84B);
                    display:flex;align-items:center;justify-content:center;
                    font-size:0.75rem;font-weight:800;color:#fff;
                    flex-shrink:0;margin-bottom:0.3rem;
                    box-shadow:0 2px 8px rgba(200,168,75,0.35);
                ">S</div>
                <div style="flex:1;">
                    <div style="font-size:0.68rem;color:#4a5a7a;margin-bottom:0.22rem;font-weight:600;letter-spacing:0.03em;">SHAKTHI</div>
                    <div class="message-content agent-bubble">{message}</div>
                </div>
            </div>
            <div class="message-time" style="padding-left:2.4rem;">
                <span style="color:#2d6ef5;font-size:0.62rem;">&#9679;</span> {timestamp}
            </div>
        </div>
        """, unsafe_allow_html=True)

    else:
        bubble_class = "user-bubble" if st.session_state.current_platform == "slack" else "user-bubble email-user-bubble"
        st.markdown(f"""
        <div class="message-bubble user-message">
            <div style="display:flex;align-items:flex-end;gap:0.5rem;justify-content:flex-end;">
                <div style="flex:1;">
                    <div style="font-size:0.68rem;color:#4a5a7a;margin-bottom:0.22rem;font-weight:600;letter-spacing:0.03em;text-align:right;">YOU</div>
                    <div class="message-content {bubble_class}">{message}</div>
                </div>
                <div style="
                    width:30px;height:30px;border-radius:50%;
                    background:linear-gradient(135deg,#6b7280,#374151);
                    display:flex;align-items:center;justify-content:center;
                    font-size:0.75rem;font-weight:800;color:#fff;
                    flex-shrink:0;margin-bottom:0.3rem;
                    box-shadow:0 2px 8px rgba(0,0,0,0.3);
                ">U</div>
            </div>
            <div class="message-time" style="padding-right:2.4rem;justify-content:flex-end;">
                {timestamp} <span style="color:#C8A84B;font-size:0.62rem;">&#10003;&#10003;</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


# ────────────────────────────────────────────────
# Sidebar Components
# ────────────────────────────────────────────────
def render_platform_selector(switch_platform_callback):
    """Render platform selection tabs."""
    st.markdown("## 🎯 Platform Selection")
    st.markdown('<div class="sidebar-tabs">', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button(
            "📧 Email",
            key="email_btn",
            disabled=(st.session_state.current_platform == "email"),
            use_container_width=True
        ):
            switch_platform_callback("email")
    
    with col2:
        if st.button(
            "💬 Slack",
            key="slack_btn",
            disabled=(st.session_state.current_platform == "slack"),
            use_container_width=True
        ):
            switch_platform_callback("slack")
    
    st.markdown('</div>', unsafe_allow_html=True)


def render_instructions_management(instructions_service):
    """Render instructions management section."""
    st.divider()
    st.subheader("📖 Instructions Management")
    
    # Show current instructions source
    import os as os_module
    if os_module.path.exists("instructions.txt"):
        source_info = "✅ Local File (instructions.txt)"
    else:
        source_info = "📄 Default Instructions"
    
    st.markdown(f"""
    <div style="background: #f8f9fa; padding: 0.8rem; border-radius: 10px; border-left: 4px solid #4285f4; margin: 0.5rem 0;">
        <strong>Current Source:</strong> {source_info}<br>
        <small>Platform: <strong>{st.session_state.current_platform.title()}</strong></small>
    </div>
    """, unsafe_allow_html=True)
    
    # Instruction controls
    col1, col2 = st.columns(2)
    # with col1:
    #     if st.button("📖 View Instructions", use_container_width=True):
    #         instructions = instructions_service.fetch_instructions()
    #         summary = instructions_service.get_instruction_summary()
    #         st.info(f"**Instruction Preview:**\n\n{summary}")
    
    with col1:
        if st.button("🔄 Refresh RAG", use_container_width=True):
            if st.session_state.rag_system:
                st.session_state.rag_system.refresh_knowledge_base(st.session_state.current_platform)
                st.success("✅ RAG knowledge base refreshed!")
    
    # Edit Instructions Section
    st.divider()
    st.subheader("✏️ Edit Instructions")
    
    # Load current instructions for editing
    current_instructions = instructions_service.fetch_instructions()
    
    with st.expander("Edit Instructions (click to expand)"):
        edited_instructions = st.text_area(
            "Instructions Content:",
            value=current_instructions,
            height=300,
            key="instructions_editor"
        )
        
        if st.button("💾 Save Instructions", type="primary"):
            if instructions_service.update_local_instructions(edited_instructions):
                st.success("✅ Instructions updated successfully!")
                st.session_state.rag_initialized = False
                st.rerun()


def render_session_info(supabase_service):
    """Render session information section."""
    st.divider()
    st.subheader("📋 Session Info")
    st.info(f"**Platform:** {st.session_state.current_platform.title()}")
    st.info(f"**Session ID:** `{st.session_state.session_id}`")
    
    # Database status
    if supabase_service.use_supabase:
        st.success("✅ Database: Connected")
    else:
        st.warning("⚠️ Database: Not connected")
    
    # Database Connection Test
    if supabase_service.use_supabase:
        if st.button("🔌 Test Database Connection", use_container_width=True):
            if supabase_service.test_connection():
                st.success("✅ Database connection successful!")


def render_session_management(reset_session_callback):
    """Render session management controls."""
    st.divider()
    st.subheader("🔄 Session Management")
    
    if st.button("🔄 Start New Session", use_container_width=True, type="secondary"):
        reset_session_callback()
        st.rerun()


def render_user_info():
    """Render user contact information section."""
    st.divider()
    st.subheader("👤 Your Contact Info")
    
    if st.session_state.current_platform == 'email':
        current_email = st.session_state.user_email or ""
        
        with st.form(key="email_form", clear_on_submit=False):
            user_email_input = st.text_input(
                "Your Email Address",
                value=current_email,
                placeholder="your.email@example.com",
                help="Required for receiving updates"
            )
            
            if st.form_submit_button("💾 Save Email", use_container_width=True):
                if user_email_input and '@' in user_email_input:
                    st.session_state.user_email = user_email_input
                    st.success(f"✅ Email saved: {user_email_input}")
                    st.rerun()
                else:
                    st.error("❌ Please enter a valid email address")
        
        if st.session_state.user_email:
            st.success(f"📧 Current: {st.session_state.user_email}")
        else:
            st.warning("⚠️ No email provided yet")
    
    else:  # Slack platform
        current_slack_id = st.session_state.user_slack_id or ""
        
        with st.form(key="slack_id_form", clear_on_submit=False):
            user_slack_id_input = st.text_input(
                "Your Slack ID",
                value=current_slack_id,
                placeholder="U0ADCS72E82",
                help="Required for receiving DMs. Format: U followed by alphanumeric"
            )
            
            if st.form_submit_button("💾 Save Slack ID", use_container_width=True):
                if user_slack_id_input and user_slack_id_input.startswith('U'):
                    st.session_state.user_slack_id = user_slack_id_input
                    st.success(f"✅ Slack ID saved: {user_slack_id_input}")
                    st.rerun()
                else:
                    st.error("❌ Please enter a valid Slack ID (starts with 'U')")
        
        if st.session_state.user_slack_id:
            st.success(f"💬 Current: {st.session_state.user_slack_id}")
        else:
            st.warning("⚠️ No Slack ID provided yet")


def render_active_issues():
    """Render active issues section."""
    platform_issues = {
        issue_id: issue for issue_id, issue in st.session_state.active_issues.items()
        if issue['platform'] == st.session_state.current_platform
    }
    
    if platform_issues:
        st.divider()
        st.subheader(f"📌 Active Issues ({len(platform_issues)})")
        
        for issue_id, issue in platform_issues.items():
            status_emoji = {
                "ongoing": "🔄",
                "solved": "✅",
                "not_solved": "⚠️",
                "acknowledged": "📋"
            }.get(issue['status'], "🔄")
            
            priority_emoji = {
                1: "🔴",
                2: "🟡",
                3: "🟢"
            }.get(issue.get('priority', 2), "⚪")
            
            with st.expander(f"{status_emoji} {priority_emoji} {issue_id} - {issue['team_name']}", expanded=False):
                st.write(f"**Description:** {issue['description']}")
                st.write(f"**Status:** {issue['status'].title()}")
                st.write(f"**Priority:** {issue.get('priority', 2)}")
                st.write(f"**Created:** {issue['created_at'][:19]}")
                
                if issue['team_replies']:
                    st.write(f"**Team Replies:** {len(issue['team_replies'])}")
                    for reply in issue['team_replies'][-3:]:
                        st.caption(f"↳ {reply['message'][:100]}... ({reply['timestamp'][:19]})")


def render_teams_configuration(supabase_service):
    """Render teams configuration section."""
    st.divider()
    st.subheader("👥 Teams Configuration")
    
    teams = supabase_service.get_teams_from_supabase(st.session_state.current_platform)
    
    if teams:
        st.success(f"✅ {len(teams)} team(s) configured for {st.session_state.current_platform}")
        
        for team in teams:
            with st.expander(f"👥 {team['team_name']}", expanded=False):
                if st.session_state.current_platform == 'email':
                    st.write(f"**Email:** {team.get('email', 'Not configured')}")
                else:
                    st.write(f"**Slack Channel:** {team.get('slack_channel', 'Not configured')}")
                    st.write(f"**Webhook:** {'✅ Configured' if team.get('webhook_url') else '❌ Not configured'}")
                
                if team.get('keywords'):
                    st.write(f"**Keywords:** {', '.join(team['keywords'][:5])}")
    else:
        st.warning(f"⚠️ No teams configured for {st.session_state.current_platform}")


def render_testing_tools(email_manager, slack_manager):
    """Render testing tools section."""
    st.divider()
    st.subheader("🧪 Testing Tools")
    
    # Test email sending
    if st.session_state.current_platform == 'email':
        if st.button("📧 Test Email Send", use_container_width=True):
            if st.session_state.user_email:
                success = email_manager.send_email(
                    st.session_state.user_email,
                    "Test Email from Savi",
                    "This is a test email to verify the email system is working correctly."
                )
                if success:
                    st.success("✅ Test email sent!")
            else:
                st.warning("⚠️ Please set your email first")
    
    # Test Slack connection
    if st.session_state.current_platform == 'slack':
        if st.button("💬 Test Slack DM", use_container_width=True):
            if st.session_state.user_slack_id:
                success = slack_manager.send_direct_message(
                    st.session_state.user_slack_id,
                    "🤖 *Test Message from Savi*\n\nThis is a test direct message to verify the Slack integration is working correctly."
                )
                if success:
                    st.success("✅ Test DM sent!")
            else:
                st.warning("⚠️ Please set your Slack ID first")


def render_voice_features():
    """Render voice features section."""
    from voice_handler import SPEECH_RECOGNITION_AVAILABLE, TTS_ENGINE
    
    st.divider()
    st.subheader("🎤 Voice Features")
    
    if SPEECH_RECOGNITION_AVAILABLE:
        st.success("✅ Speech Recognition: Available")
        if TTS_ENGINE:
            st.success(f"✅ Text-to-Speech: {TTS_ENGINE}")
        else:
            st.warning("⚠️ Text-to-Speech: Not available")
    else:
        st.error("❌ Speech Recognition: Not installed")
        st.info("💡 Install with: `pip install SpeechRecognition pyaudio`")



def render_faq_panel():
    """Render a quick-access FAQ panel in the sidebar.
    
    Shows clickable buttons for common insurance questions.
    When clicked, the question is pre-filled into the chat input
    via st.session_state so it gets submitted on the next rerun.
    """
    st.divider()
    st.subheader("📋 Quick Questions")
    st.caption("Click a question to ask Shakthi instantly:")

    faq_items = [
        ("🏦", "What is an Endowment Plan?"),
        ("🔍", "Check my policy status"),
        ("📝", "How do I make a claim?"),
        ("💰", "What is surrender value?"),
        ("📅", "How to reinstate a lapsed policy?"),
        ("🏥", "What documents do I need for a hospital claim?"),
        ("👶", "Tell me about Children's Plans"),
        ("💎", "What is a Unit-Linked Plan?"),
    ]

    for icon, question in faq_items:
        btn_key = f"faq_{question[:20].replace(' ', '_')}"
        if st.button(f"{icon} {question}", key=btn_key, use_container_width=True):
            st.session_state.faq_prefill = question
            st.rerun()


# ────────────────────────────────────────────────
# Calculator Intent Detection
# ────────────────────────────────────────────────
_CALCULATOR_INTENT_KEYWORDS = [
    # How-much payout / claim questions
    "how much will i get", "how much do i get", "how much would i get",
    "how much can i get", "how much am i entitled", "how much will i receive",
    "how much do i receive", "how much would i receive", "how much is the payout",
    "how much is the claim", "how much is my claim", "how much is my payout",
    "how much will i be paid", "how much payout", "how much benefit",
    "what will i get", "what will i receive", "what is the payout",
    "what is my payout", "what is the benefit", "what is my benefit",
    "maturity value", "maturity payout", "maturity amount",
    "claim amount", "claim value", "benefit amount", "payout amount",
    "how much money will i get", "how much money do i get",
    "calculate my claim", "calculate payout", "calculate benefit",
    "estimate payout", "estimate claim", "estimate benefit",
    "sum assured", "expected payout", "policy payout",
]


def detect_calculator_intent(user_message: str) -> bool:
    """
    Returns True if the user's message is asking about payout/claim amounts,
    which should trigger the calculator widget to auto-expand.
    """
    msg_lower = user_message.lower()
    return any(kw in msg_lower for kw in _CALCULATOR_INTENT_KEYWORDS)


def render_calculator_widget():
    """Render the Janashakthi Premium & Benefit Calculator in the sidebar.
    Auto-expands with a highlight banner when triggered by a payout/claim question.
    """
    if not _CALCULATOR_AVAILABLE:
        st.divider()
        st.subheader("💰 Premium Calculator")
        st.info("Calculator module not loaded. Ensure calculator.py is in the main/ directory.")
        return

    # Check if calculator was triggered by a payout/claim question
    triggered = st.session_state.get("show_calculator", False)

    if triggered:
        st.divider()
        st.markdown(
            """
            <div style="
              background: linear-gradient(135deg, #1a2a0a, #1e3010);
              border: 1.5px solid #C8A84B;
              border-radius: 12px;
              padding: 0.75rem 1rem;
              margin-bottom: 0.5rem;
            ">
              <span style="color:#C8A84B; font-weight:700; font-size:0.9rem;">💡 Calculator Tip</span><br>
              <span style="color:#c8d8e8; font-size:0.82rem;">
                Based on your question, use the calculator below to estimate
                your <strong style="color:#C8A84B;">payout or maturity value</strong>.
              </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        # Clear the flag so it doesn't persist across reruns unnecessarily
        st.session_state.show_calculator = False

    render_calculator_sidebar()


def render_rag_debug(rag_system):
    """Render RAG system debug section — visual similarity inspector."""
    st.divider()

    # Header row
    kb_size = len(getattr(rag_system, "knowledge_base", []))
    source_labels = getattr(rag_system, "source_labels", [])
    unique_files = sorted(set(source_labels)) if source_labels else []

    st.markdown(
        f"<p style='font-size:0.7rem;color:#4a5a7a;font-weight:700;"
        f"letter-spacing:0.06em;margin-bottom:0.3rem;'>🔍 RAG INSPECTOR</p>",
        unsafe_allow_html=True,
    )

    # Stats row
    col_a, col_b = st.columns(2)
    col_a.metric("Chunks", kb_size)
    col_b.metric("Files", len(unique_files))

    # File list
    if unique_files:
        with st.expander("📂 Loaded files", expanded=False):
            for f in unique_files:
                count = source_labels.count(f)
                st.markdown(
                    f"<div style='font-size:0.75rem;padding:0.2rem 0;"
                    f"color:#c8d8e8;'>"
                    f"<span style='color:#C8A84B;'>■</span> "
                    f"<code style='font-size:0.72rem;'>{f}</code> "
                    f"<span style='color:#4a5a7a;'>({count} chunks)</span></div>",
                    unsafe_allow_html=True,
                )

    # Refresh button
    if st.button("🔄 Rebuild Knowledge Base", use_container_width=True):
        if rag_system:
            rag_system.refresh_knowledge_base(st.session_state.current_platform)

    st.divider()

    # ── Live Query Tester ──────────────────────────────────────
    st.markdown(
        "<p style='font-size:0.72rem;color:#C8A84B;font-weight:700;"
        "letter-spacing:0.05em;'>🧪 LIVE QUERY TEST</p>",
        unsafe_allow_html=True,
    )
    st.caption("Type any query to see which knowledge base chunks Shakthi would use to answer.")

    debug_query = st.text_input(
        "Test query",
        placeholder="e.g. what is an endowment plan?",
        key="rag_debug",
        label_visibility="collapsed",
    )

    if debug_query and rag_system:
        results = rag_system.search_with_debug(debug_query, top_k=3)

        if not results:
            st.warning("No results found — is the knowledge base initialized?")
        else:
            for i, res in enumerate(results, 1):
                score = res.get("score")
                source = res.get("source", "unknown")
                chunk = res.get("chunk", "")

                # Score color
                if score is None:
                    score_color = "#4a5a7a"
                    score_label = "N/A"
                    bar_w = 50
                elif score >= 0.75:
                    score_color = "#00d9a6"
                    score_label = f"{score:.2%} ✓ HIGH"
                    bar_w = int(score * 100)
                elif score >= 0.50:
                    score_color = "#C8A84B"
                    score_label = f"{score:.2%} ~ MED"
                    bar_w = int(score * 100)
                else:
                    score_color = "#e05c5c"
                    score_label = f"{score:.2%} ✗ LOW"
                    bar_w = max(int(score * 100), 5)

                st.markdown(
                    f"""
                    <div style="
                        background:rgba(255,255,255,0.03);
                        border:1px solid rgba(255,255,255,0.07);
                        border-left:3px solid {score_color};
                        border-radius:8px;
                        padding:0.6rem 0.75rem;
                        margin-bottom:0.5rem;
                    ">
                        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.3rem;">
                            <span style="font-size:0.7rem;font-weight:700;color:{score_color};">
                                #{i} · {score_label}
                            </span>
                            <code style="font-size:0.65rem;color:#C8A84B;background:rgba(200,168,75,0.1);
                                         padding:0.1rem 0.35rem;border-radius:4px;">
                                {source}
                            </code>
                        </div>
                        <div style="background:rgba(255,255,255,0.05);border-radius:4px;height:4px;margin-bottom:0.5rem;">
                            <div style="width:{bar_w}%;height:4px;background:{score_color};border-radius:4px;
                                         transition:width 0.4s ease;"></div>
                        </div>
                        <div style="font-size:0.73rem;color:#8899a8;line-height:1.45;
                                     max-height:80px;overflow:hidden;">
                            {chunk[:280]}{"…" if len(chunk) > 280 else ""}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
