# 🏗️ Proposed Project Architecture for Savi Chatbot

## 📊 Current State Analysis

**Problem:** All 3,831 lines of code are in a single file `app26_slack_and_email_with_voice.py`

**Issues:**
- ❌ Hard to maintain and debug
- ❌ Difficult to test individual components
- ❌ Poor code reusability
- ❌ Challenging for multiple developers to work simultaneously
- ❌ Tight coupling between components
- ❌ No clear separation of concerns

---

## 🎯 Proposed Architecture

### **Clean Architecture Layers**

```
📁 savi_chatbot/
├── 📁 app/                          # Main application package
│   ├── __init__.py
│   ├── main.py                      # Streamlit entry point (100-150 lines)
│   │
│   ├── 📁 config/                   # Configuration management
│   │   ├── __init__.py
│   │   ├── settings.py              # Environment variables, constants
│   │   └── prompts.py               # AI prompts and templates
│   │
│   ├── 📁 core/                     # Core business logic
│   │   ├── __init__.py
│   │   ├── issue_manager.py         # Issue creation, tracking, status updates
│   │   ├── team_router.py           # Team matching and routing logic
│   │   └── reply_processor.py       # Process and forward team replies
│   │
│   ├── 📁 services/                 # External service integrations
│   │   ├── __init__.py
│   │   ├── email_service.py         # Email sending and checking
│   │   ├── slack_service.py         # Slack API interactions
│   │   ├── ai_service.py            # Gemini AI integration
│   │   ├── voice_service.py         # Speech recognition & TTS
│   │   └── google_docs_service.py   # Google Docs API
│   │
│   ├── 📁 database/                 # Data access layer
│   │   ├── __init__.py
│   │   ├── supabase_client.py       # Supabase connection
│   │   ├── repositories/            # Repository pattern
│   │   │   ├── __init__.py
│   │   │   ├── session_repo.py      # Session CRUD operations
│   │   │   ├── issue_repo.py        # Issue CRUD operations
│   │   │   ├── team_repo.py         # Team CRUD operations
│   │   │   ├── chat_repo.py         # Chat history operations
│   │   │   └── reply_repo.py        # Team replies operations
│   │   └── models.py                # Data models (Pydantic/dataclasses)
│   │
│   ├── 📁 ai/                       # AI and RAG system
│   │   ├── __init__.py
│   │   ├── rag_system.py            # RAG implementation
│   │   ├── embeddings.py            # Embedding generation
│   │   └── response_generator.py    # AI response logic
│   │
│   ├── 📁 ui/                       # User interface components
│   │   ├── __init__.py
│   │   ├── components/              # Reusable UI components
│   │   │   ├── __init__.py
│   │   │   ├── header.py            # Header component
│   │   │   ├── agent_status.py      # Agent status display
│   │   │   ├── message_bubble.py    # Message rendering
│   │   │   ├── sidebar.py           # Sidebar components
│   │   │   └── platform_tabs.py     # Platform switcher
│   │   ├── styles.py                # CSS styling
│   │   └── pages/                   # Multi-page support (future)
│   │       ├── __init__.py
│   │       ├── chat.py
│   │       └── analytics.py
│   │
│   ├── 📁 utils/                    # Utility functions
│   │   ├── __init__.py
│   │   ├── text_processing.py       # Text cleaning, formatting
│   │   ├── validators.py            # Input validation
│   │   └── session_manager.py       # Session state management
│   │
│   └── 📁 tests/                    # Unit and integration tests
│       ├── __init__.py
│       ├── test_email_service.py
│       ├── test_slack_service.py
│       ├── test_issue_manager.py
│       ├── test_ai_service.py
│       └── fixtures/                # Test data and mocks
│           └── __init__.py
│
├── 📁 docs/                         # Documentation
│   ├── GOOGLE_CREDENTIALS_EXPLAINED.md
│   ├── WHAT_IS_STREAMLIT.md
│   ├── PROPOSED_PROJECT_ARCHITECTURE.md
│   ├── API_DOCUMENTATION.md
│   └── DEPLOYMENT_GUIDE.md
│
├── 📁 scripts/                      # Utility scripts
│   ├── setup_database.py            # Initialize Supabase tables
│   ├── migrate_data.py              # Data migration scripts
│   └── test_integrations.py        # Test external APIs
│
├── .env                             # Environment variables (gitignored)
├── .env.example                     # Template for environment variables
├── .gitignore
├── credentials.json                 # Google service account (gitignored)
├── requirements.txt                 # Python dependencies
├── README.md                        # Project overview
└── pyproject.toml                   # Project metadata (optional)
```

---

## 📄 Detailed File Breakdown

### **1. app/main.py** (Entry Point - ~150 lines)

```python
"""
Main Streamlit application entry point.
Orchestrates UI, handles user input, coordinates services.
"""
import streamlit as st
from app.config.settings import Settings
from app.ui.components.header import render_header
from app.ui.components.agent_status import render_agent_status
from app.ui.components.sidebar import render_sidebar
from app.ui.styles import load_custom_css
from app.core.issue_manager import IssueManager
from app.utils.session_manager import initialize_session_state

def main():
    st.set_page_config(
        page_title="Savi - Unified Support Portal",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Load settings
    settings = Settings()
    
    # Initialize session state
    initialize_session_state()
    
    # Load CSS
    load_custom_css()
    
    # Render UI components
    render_header()
    render_agent_status()
    render_sidebar()
    
    # Main chat logic
    # ... (orchestrate services, handle user input)

if __name__ == "__main__":
    main()
```

---

### **2. app/config/settings.py** (~100 lines)

```python
"""
Configuration management using environment variables.
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseSettings, validator

# Load environment variables
load_dotenv()

class Settings(BaseSettings):
    """Application settings from environment variables."""
    
    # Gemini AI
    GEMINI_API_KEY: str
    
    # Email Configuration
    SYSTEM_EMAIL: str = "prageethtestuser@gmail.com"
    SYSTEM_PASSWORD: str
    
    # Slack Configuration
    SLACK_BOT_TOKEN: str = ""
    
    # Supabase Configuration
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    
    # Google APIs
    GOOGLE_DOCS_ID: str = "1FpJgTCfE2l6Rj2VcixmY_c8H_JY7wkzRwYhTOfm8vCk"
    GOOGLE_API_KEY: str = ""
    
    # Application Settings
    DEFAULT_PLATFORM: str = "email"
    AUTO_CHECK_INTERVAL: int = 30  # seconds
    MAX_ISSUES_PER_SESSION: int = 10
    
    # File Paths
    BASE_DIR: Path = Path(__file__).parent.parent.parent
    CREDENTIALS_PATH: Path = BASE_DIR / "credentials.json"
    INSTRUCTIONS_PATH: Path = BASE_DIR / "instructions.txt"
    
    @validator('GEMINI_API_KEY')
    def validate_gemini_key(cls, v):
        if not v:
            raise ValueError("GEMINI_API_KEY is required")
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Singleton instance
settings = Settings()
```

---

### **3. app/database/models.py** (~200 lines)

```python
"""
Data models for the application.
Using Pydantic for validation and type safety.
"""
from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

class Platform(str, Enum):
    EMAIL = "email"
    SLACK = "slack"
    BOTH = "both"

class IssueStatus(str, Enum):
    ONGOING = "ongoing"
    ACKNOWLEDGED = "acknowledged"
    IN_PROGRESS = "in_progress"
    SOLVED = "solved"
    NOT_SOLVED = "not_solved"

class Team(BaseModel):
    """Team configuration model."""
    id: str
    team_name: str
    platform: Platform
    email: Optional[str] = None
    slack_channel: Optional[str] = None
    webhook_url: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)
    is_active: bool = True
    created_at: Optional[datetime] = None

class Issue(BaseModel):
    """Issue tracking model."""
    id: str
    session_id: str
    description: str
    team_id: str
    team_name: str
    platform: Platform
    status: IssueStatus = IssueStatus.ONGOING
    user_email: Optional[str] = None
    user_slack_id: Optional[str] = None
    slack_thread_ts: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    last_updated: datetime = Field(default_factory=datetime.now)
    
    @validator('id')
    def validate_issue_id(cls, v):
        if not v.startswith('I'):
            raise ValueError("Issue ID must start with 'I'")
        return v

class ChatMessage(BaseModel):
    """Chat message model."""
    id: Optional[str] = None
    session_id: str
    issue_id: Optional[str] = None
    role: str  # 'user', 'agent', 'system'
    message: str
    platform: Platform
    timestamp: datetime = Field(default_factory=datetime.now)

class TeamReply(BaseModel):
    """Team reply model."""
    id: Optional[str] = None
    session_id: str
    issue_id: str
    platform: Platform
    team_message: str
    status: IssueStatus
    email_id: Optional[str] = None
    slack_ts: Optional[str] = None
    full_text: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
```

---

### **4. app/database/repositories/issue_repo.py** (~150 lines)

```python
"""
Repository for Issue data access.
Implements the Repository Pattern for clean separation.
"""
from typing import List, Optional
from app.database.supabase_client import SupabaseClient
from app.database.models import Issue, IssueStatus
from datetime import datetime

class IssueRepository:
    """Handle all database operations for Issues."""
    
    def __init__(self, client: SupabaseClient):
        self.client = client
        self.table = 'issues'
    
    def create(self, issue: Issue) -> Optional[Issue]:
        """Create a new issue in the database."""
        try:
            data = issue.dict(exclude={'id'}, exclude_none=True)
            response = self.client.table(self.table).insert(data).execute()
            
            if response.data:
                return Issue(**response.data[0])
            return None
        except Exception as e:
            print(f"Error creating issue: {e}")
            return None
    
    def get_by_id(self, issue_id: str) -> Optional[Issue]:
        """Retrieve an issue by ID."""
        try:
            response = self.client.table(self.table) \
                .select('*') \
                .eq('id', issue_id) \
                .limit(1) \
                .execute()
            
            if response.data:
                return Issue(**response.data[0])
            return None
        except Exception as e:
            print(f"Error getting issue: {e}")
            return None
    
    def get_active_by_session(self, session_id: str) -> List[Issue]:
        """Get all active issues for a session."""
        try:
            response = self.client.table(self.table) \
                .select('*') \
                .eq('session_id', session_id) \
                .in_('status', ['ongoing', 'acknowledged', 'in_progress']) \
                .order('created_at', desc=True) \
                .execute()
            
            return [Issue(**item) for item in response.data]
        except Exception as e:
            print(f"Error getting active issues: {e}")
            return []
    
    def update_status(self, issue_id: str, status: IssueStatus, 
                     message: str = "") -> bool:
        """Update issue status."""
        try:
            self.client.table(self.table) \
                .update({
                    'status': status.value,
                    'last_updated': datetime.now().isoformat()
                }) \
                .eq('id', issue_id) \
                .execute()
            
            return True
        except Exception as e:
            print(f"Error updating issue status: {e}")
            return False
    
    def delete(self, issue_id: str) -> bool:
        """Delete an issue (soft delete recommended)."""
        try:
            self.client.table(self.table) \
                .update({'is_active': False}) \
                .eq('id', issue_id) \
                .execute()
            return True
        except Exception as e:
            print(f"Error deleting issue: {e}")
            return False
```

---

### **5. app/services/slack_service.py** (~300 lines)

```python
"""
Slack service for all Slack API interactions.
Clean interface with error handling and logging.
"""
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from typing import Optional, List, Dict, Any
import streamlit as st
from app.config.settings import settings
from app.database.models import Issue

class SlackService:
    """Handle all Slack-related operations."""
    
    def __init__(self):
        self.client = None
        if settings.SLACK_BOT_TOKEN:
            self.client = WebClient(token=settings.SLACK_BOT_TOKEN)
    
    def send_issue_to_channel(
        self, 
        channel: str, 
        issue: Issue, 
        message: str
    ) -> Optional[str]:
        """
        Send an issue to a Slack channel.
        Returns thread_ts if successful.
        """
        if not self.client:
            st.error("Slack client not initialized")
            return None
        
        try:
            blocks = self._create_issue_blocks(issue, message)
            
            response = self.client.chat_postMessage(
                channel=channel,
                text=f"New Issue: {issue.id}",
                blocks=blocks
            )
            
            return response['ts']
            
        except SlackApiError as e:
            st.error(f"Slack error: {e.response['error']}")
            return None
    
    def check_thread_replies(
        self, 
        channel: str, 
        thread_ts: str,
        issue_creator_id: str
    ) -> List[Dict[str, Any]]:
        """
        Check for new replies in a thread.
        Returns list of new replies.
        """
        # Implementation here
        pass
    
    def send_dm(self, user_id: str, message: str) -> bool:
        """Send a direct message to a user."""
        # Implementation here
        pass
    
    def _create_issue_blocks(self, issue: Issue, message: str) -> List[Dict]:
        """Create Slack blocks for issue notification."""
        # Implementation here
        pass
    
    def _resolve_channel_id(self, channel_name: str) -> Optional[str]:
        """Convert channel name to channel ID."""
        # Implementation here
        pass
```

---

### **6. app/core/issue_manager.py** (~250 lines)

```python
"""
Core business logic for issue management.
Coordinates between repositories and services.
"""
from typing import Optional, List
from app.database.repositories.issue_repo import IssueRepository
from app.database.repositories.team_repo import TeamRepository
from app.database.models import Issue, Team, IssueStatus, Platform
from app.services.email_service import EmailService
from app.services.slack_service import SlackService
import streamlit as st

class IssueManager:
    """Orchestrates issue creation, routing, and tracking."""
    
    def __init__(
        self,
        issue_repo: IssueRepository,
        team_repo: TeamRepository,
        email_service: EmailService,
        slack_service: SlackService
    ):
        self.issue_repo = issue_repo
        self.team_repo = team_repo
        self.email_service = email_service
        self.slack_service = slack_service
        self._issue_counter = 0
    
    def create_and_route_issue(
        self,
        description: str,
        team_name: str,
        session_id: str,
        platform: Platform,
        user_email: Optional[str] = None,
        user_slack_id: Optional[str] = None
    ) -> Optional[Issue]:
        """
        Create a new issue and route it to the appropriate team.
        Returns the created Issue or None if failed.
        """
        # 1. Find team
        team = self.team_repo.get_by_name(team_name, platform)
        if not team:
            st.error(f"Team '{team_name}' not found")
            return None
        
        # 2. Generate issue ID
        issue_id = self._generate_issue_id()
        
        # 3. Create issue object
        issue = Issue(
            id=issue_id,
            session_id=session_id,
            description=description,
            team_id=team.id,
            team_name=team.team_name,
            platform=platform,
            user_email=user_email,
            user_slack_id=user_slack_id
        )
        
        # 4. Save to database
        created_issue = self.issue_repo.create(issue)
        if not created_issue:
            st.error("Failed to save issue to database")
            return None
        
        # 5. Route to appropriate channel
        success = self._route_to_team(created_issue, team, description)
        
        if success:
            st.success(f"✅ Issue {issue_id} created and routed to {team_name}")
            return created_issue
        else:
            st.error(f"Failed to route issue to {team_name}")
            return None
    
    def _route_to_team(
        self, 
        issue: Issue, 
        team: Team, 
        message: str
    ) -> bool:
        """Route issue to team via email or Slack."""
        if issue.platform == Platform.EMAIL:
            return self._route_via_email(issue, team, message)
        else:
            return self._route_via_slack(issue, team, message)
    
    def _route_via_email(
        self, 
        issue: Issue, 
        team: Team, 
        message: str
    ) -> bool:
        """Send issue to team via email."""
        # Implementation here
        pass
    
    def _route_via_slack(
        self, 
        issue: Issue, 
        team: Team, 
        message: str
    ) -> bool:
        """Send issue to team via Slack."""
        # Implementation here
        pass
    
    def _generate_issue_id(self) -> str:
        """Generate unique issue ID."""
        self._issue_counter += 1
        return f"I{self._issue_counter:03d}"
    
    def get_active_issues(self, session_id: str) -> List[Issue]:
        """Get all active issues for a session."""
        return self.issue_repo.get_active_by_session(session_id)
    
    def update_issue_status(
        self, 
        issue_id: str, 
        status: IssueStatus,
        message: str = ""
    ) -> bool:
        """Update the status of an issue."""
        return self.issue_repo.update_status(issue_id, status, message)
```

---

### **7. app/ui/components/header.py** (~50 lines)

```python
"""
Header UI component.
"""
import streamlit as st
from app.database.models import Platform

def render_header():
    """Render the application header."""
    platform = st.session_state.current_platform
    platform_name = "Slack" if platform == Platform.SLACK else "Email"
    platform_badge = "slack-badge" if platform == Platform.SLACK else "email-badge"
    header_class = "header-container" if platform == Platform.SLACK else "header-container email-header"
    
    active_issues_count = len(st.session_state.get('active_issues', {}))
    
    st.markdown(f"""
    <div class="{header_class}">
        <h1 class="header-title">🤖 Savi - {platform_name} Support Portal</h1>
        <p class="header-subtitle">
            Platform: <span class="platform-badge {platform_badge}">{platform_name}</span> | 
            Session: {st.session_state.session_id} | 
            Active Issues: {active_issues_count} | 
            Status: <span class="status-badge">{st.session_state.current_state.title()}</span>
        </p>
    </div>
    """, unsafe_allow_html=True)
```

---

### **8. app/utils/session_manager.py** (~100 lines)

```python
"""
Session state management utilities.
"""
import streamlit as st
import uuid
from app.database.models import Platform

def initialize_session_state():
    """Initialize all session state variables."""
    
    # Basic session info
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())[:8]
    
    if "current_platform" not in st.session_state:
        st.session_state.current_platform = Platform.EMAIL
    
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    
    # User info
    if "user_email" not in st.session_state:
        st.session_state.user_email = None
    
    if "user_slack_id" not in st.session_state:
        st.session_state.user_slack_id = None
    
    # Issue tracking
    if "active_issues" not in st.session_state:
        st.session_state.active_issues = {}
    
    if "issue_counter" not in st.session_state:
        st.session_state.issue_counter = 0
    
    # Voice settings
    if "voice_responses_enabled" not in st.session_state:
        st.session_state.voice_responses_enabled = False
    
    # RAG system
    if "rag_initialized" not in st.session_state:
        st.session_state.rag_initialized = False

def reset_session():
    """Reset the session while keeping user info."""
    user_email = st.session_state.get('user_email')
    user_slack_id = st.session_state.get('user_slack_id')
    
    st.session_state.chat_history = []
    st.session_state.active_issues = {}
    st.session_state.issue_counter = 0
    
    # Restore user info
    st.session_state.user_email = user_email
    st.session_state.user_slack_id = user_slack_id
    
    st.success("✅ New session started!")
```

---

## 🔄 Migration Strategy

### **Phase 1: Setup Structure (1-2 hours)**
1. Create folder structure
2. Set up `__init__.py` files
3. Create `settings.py` with all configuration
4. Set up `models.py` with data classes

### **Phase 2: Extract Services (3-4 hours)**
1. Move `SlackManager` → `slack_service.py`
2. Move `EmailManager` → `email_service.py`
3. Move `VoiceHandler` → `voice_service.py`
4. Move `GoogleDocsService` → `google_docs_service.py`
5. Move `RAGSystem` → `ai/rag_system.py`

### **Phase 3: Extract Repositories (2-3 hours)**
1. Create `SupabaseClient` wrapper
2. Extract `SupabaseService` methods into repositories
3. Implement repository pattern for each table

### **Phase 4: Extract Core Logic (2-3 hours)**
1. Create `IssueManager` from issue functions
2. Create `TeamRouter` from team matching functions
3. Create `ReplyProcessor` from reply checking functions

### **Phase 5: Extract UI Components (2-3 hours)**
1. Move CSS → `styles.py`
2. Extract header → `components/header.py`
3. Extract agent status → `components/agent_status.py`
4. Extract sidebar → `components/sidebar.py`

### **Phase 6: Refactor Main (1-2 hours)**
1. Simplify `main.py` to orchestration only
2. Wire up all dependencies
3. Test integration

### **Phase 7: Testing & Documentation (2-3 hours)**
1. Write unit tests for critical components
2. Update README with new structure
3. Add docstrings and type hints

**Total Estimated Time: 15-20 hours**

---

## 📋 Benefits of New Architecture

### **Maintainability**
- ✅ Each file has a single, clear responsibility
- ✅ Easy to locate and fix bugs
- ✅ Changes in one area don't break others

### **Testability**
- ✅ Can test each component independently
- ✅ Easy to mock dependencies
- ✅ Better code coverage

### **Scalability**
- ✅ Easy to add new features (new services, repositories)
- ✅ Can parallelize development (different developers, different files)
- ✅ Clear extension points

### **Reusability**
- ✅ Services can be used in other projects
- ✅ UI components can be reused across pages
- ✅ Repositories provide clean data access

### **Developer Experience**
- ✅ Faster navigation with organized structure
- ✅ Clear imports and dependencies
- ✅ Better IDE support (auto-complete, go-to-definition)

---

## 🎯 Best Practices Applied

### **1. Separation of Concerns**
- **Presentation Layer** (UI) - Streamlit components
- **Business Logic Layer** (Core) - Issue management, routing
- **Data Access Layer** (Repositories) - Database operations
- **Service Layer** (Services) - External API integrations

### **2. Dependency Injection**
```python
# Instead of creating dependencies inside classes:
class IssueManager:
    def __init__(self):
        self.slack = SlackService()  # ❌ Tight coupling

# Use dependency injection:
class IssueManager:
    def __init__(self, slack_service: SlackService):  # ✅ Loose coupling
        self.slack = slack_service
```

### **3. Repository Pattern**
- Abstracts database access
- Easy to switch databases (Supabase → PostgreSQL → MongoDB)
- Simplifies testing with mock repositories

### **4. Configuration Management**
- All config in one place (`settings.py`)
- Environment-based configuration
- Type validation with Pydantic

### **5. Type Hints & Validation**
```python
# Use Pydantic models for validation
def create_issue(issue: Issue) -> Optional[Issue]:
    # Type safety and validation
    pass
```

---

## 🔧 Additional Recommendations

### **1. Add Logging**
```python
# app/utils/logger.py
import logging

def setup_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    return logger
```

### **2. Add Error Handling Middleware**
```python
# app/utils/error_handler.py
from functools import wraps
import streamlit as st

def handle_errors(func):
    """Decorator to handle common errors."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            st.error(f"An error occurred: {str(e)}")
            logger.error(f"Error in {func.__name__}: {str(e)}", exc_info=True)
            return None
    return wrapper
```

### **3. Add Caching**
```python
# Use Streamlit's caching for expensive operations
@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_teams_from_database(platform: Platform) -> List[Team]:
    # Expensive database call
    pass
```

### **4. Environment-based Configuration**
```python
# .env.development
DEBUG=True
LOG_LEVEL=DEBUG

# .env.production
DEBUG=False
LOG_LEVEL=WARNING
```

---

## 📊 File Size Comparison

### **Before:**
```
app26_slack_and_email_with_voice.py - 3,831 lines ❌
```

### **After:**
```
main.py                    - 150 lines ✅
config/settings.py         - 100 lines ✅
services/slack_service.py  - 300 lines ✅
services/email_service.py  - 250 lines ✅
core/issue_manager.py      - 250 lines ✅
database/repositories/*    - 600 lines ✅
ui/components/*            - 400 lines ✅
... (+ 20 more focused files)
```

**Average file size: ~150-300 lines** (much more manageable!)

---

## 🚀 Quick Start After Refactoring

```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your credentials

# Run the application
streamlit run app/main.py

# Run tests
pytest app/tests/

# Check code quality
pylint app/
mypy app/
```

---

## 📚 Recommended Tools

1. **Code Formatting:** `black`, `isort`
2. **Linting:** `pylint`, `flake8`
3. **Type Checking:** `mypy`
4. **Testing:** `pytest`, `pytest-cov`
5. **Documentation:** `mkdocs`, `sphinx`
6. **Dependency Management:** `poetry` or `pip-tools`

---

## ✅ Summary

**Current Issues:**
- 3,831 lines in one file
- Hard to maintain, test, and extend
- Tight coupling between components

**Proposed Solution:**
- Modular architecture with 30+ focused files
- Clear separation of concerns
- Repository pattern for data access
- Service layer for external integrations
- Reusable UI components
- Comprehensive testing strategy

**Effort:** ~15-20 hours
**Impact:** **High** - Much easier to maintain and extend

**Recommendation:** Start with Phase 1-2 (setup + services extraction) to see immediate benefits, then gradually migrate the rest.
