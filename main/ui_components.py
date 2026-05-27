"""
UI Components Module
Handles all frontend/UI rendering for the Jaya — Janashakthi Life Insurance Assistant.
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
        <h1 class="header-title">🏛️ Jaya — Janashakthi Life Insurance Assistant</h1>
        <p class="header-subtitle">
            Platform: <span class="platform-badge {platform_badge}">{platform_name}</span> | 
            Session: {st.session_state.session_id} | 
            Active Issues: {len(st.session_state.active_issues)} | 
            Status: <span class="status-badge">{st.session_state.current_state.title()}</span>
        </p>
    </div>
    """, unsafe_allow_html=True)


def render_agent_status():
    """Render agent status indicator."""
    platform = st.session_state.current_platform
    agent_class = "agent-status-container" if platform == "slack" else "agent-status-container email-agent-status"
    avatar_class = "agent-avatar" if platform == "slack" else "agent-avatar email-avatar"
    
    if platform == 'email':
        contact_status = "✅ Email provided" if st.session_state.user_email else "📧 Email needed"
    else:
        contact_status = "✅ Slack ID provided" if st.session_state.user_slack_id else "💬 Slack ID needed"
    
    # Instructions file status
    instructions_status = "✅ Local" if os.path.exists("instructions.txt") else "📄 Default"
    
    st.markdown(f"""
    <div class="{agent_class}">
        <div class="{avatar_class}">J</div>
        <div class="agent-info">
            <h3>Jaya — Janashakthi Insurance Assistant</h3>
            <p class="agent-status">🟢 Live Support | {contact_status} | Instructions: {instructions_status} | Active Issues: {len(st.session_state.active_issues)}</p>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ────────────────────────────────────────────────
# Message Rendering
# ────────────────────────────────────────────────
def render_message(role, message, timestamp):
    """Render a chat message bubble."""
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



def render_calculator_widget():
    """Render the Janashakthi Premium & Benefit Calculator in the sidebar."""
    if _CALCULATOR_AVAILABLE:
        render_calculator_sidebar()
    else:
        st.divider()
        st.subheader("💰 Premium Calculator")
        st.info("Calculator module not loaded. Ensure calculator.py is in the main/ directory.")


def render_rag_debug(rag_system):

    """Render RAG system debug section."""
    st.divider()
    st.subheader("🔍 RAG System Debug")
    
    if st.button("🔄 Refresh Knowledge Base", use_container_width=True):
        if rag_system:
            rag_system.refresh_knowledge_base(st.session_state.current_platform)
            st.success("✅ Knowledge base refreshed!")
    
    # Debug query box
    debug_query = st.text_input("Test RAG query:", placeholder="Enter a query to test RAG...", key="rag_debug")
    if debug_query:
        if rag_system:
            relevant_chunks = rag_system.search_relevant_context(debug_query, top_k=3)
            if relevant_chunks:
                st.write("**Relevant Context:**")
                for i, chunk in enumerate(relevant_chunks, 1):
                    st.text_area(f"Chunk {i}", chunk, height=100)
            else:
                st.warning("No relevant context found")
