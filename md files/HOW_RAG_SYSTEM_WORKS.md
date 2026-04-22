# How RAG System Works - Complete Explanation

---

## What is RAG?

**RAG = Retrieval-Augmented Generation**

Think of it as giving your AI a **smart memory** and a **reference library**.

### The Problem RAG Solves:

**Without RAG:**
```
User: "How do I report a login issue?"
AI: *Generates response based on general knowledge*
AI: "You can try resetting your password or contacting support"
```
❌ Generic answer, might not follow your company's specific procedures

**With RAG:**
```
User: "How do I report a login issue?"
AI: *Searches your instructions document*
AI: *Finds: "Login issues → route to Technical Support team"*
AI: "I'll route your login issue to the Technical Support team. They specialize in authentication problems and will help you within 24 hours."
```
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

```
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
```

---

## How RAG Works in Your System

### Architecture Overview:

```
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
```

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

```python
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
```

---

### 2. LocalInstructionsService

**Location:** `app32_slack_and_email_with_voice.py` lines 103-167

**What is it?**
- Service class that manages the instructions.txt file
- Loads instructions from local file system
- Provides update capability
- Validates file existence and content

**Key Methods:**

```python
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
```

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

```python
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
```

---

### 3. Text Chunking

**Why chunk?**
- Full document is too long for AI context window
- Smaller pieces = more precise retrieval
- Balance: too small = missing context, too large = irrelevant info

**Chunking Strategy:**

```python
def chunk_text(self, text, chunk_size=300, overlap=50):
    """Split text into overlapping chunks."""
    words = text.split()
    chunks = []
    
    # Slide through text with 300-word windows
    for i in range(0, len(words), chunk_size - overlap):
        chunk = ' '.join(words[i:i + chunk_size])
        chunks.append(chunk)
    
    return chunks
```

**Example:**

```
Original document (900 words):
"Step 1: Greet the user... Step 2: Listen to problem... Step 3: Route to team..."

After chunking (300 words each, 50 word overlap):

Chunk 1 (words 0-300):
"Step 1: Greet the user warmly. Ask what issue they're facing..."

Chunk 2 (words 250-550):  ← 50 word overlap with Chunk 1
"...Ask what issue they're facing. Step 2: Listen carefully..."

Chunk 3 (words 500-800):  ← 50 word overlap with Chunk 2
"...Listen carefully. Step 3: Route to appropriate team..."
```

**Why overlap?**
- Prevents cutting sentences in half
- Maintains context across chunks
- If answer spans chunk boundary, overlap captures it

---

## The RAG Process - Step by Step

### Phase 1: Building the Knowledge Base (One-time setup)

```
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
```

---

### Phase 2: Retrieving Relevant Context (Every user query)

```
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
```

---

### Phase 3: AI Generation with Context (Gemini)

```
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
```

---

## Code Deep Dive

### 1. Building the Knowledge Base

```python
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
```

---

### 2. Searching for Relevant Context

```python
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
```

---

### 3. Integration with Gemini

```python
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
```

---

## Cosine Similarity Explained

**What is it?**
- Measures how similar two vectors are
- Returns number between -1 and 1
  - 1.0 = Identical
  - 0.0 = No relationship
  - -1.0 = Completely opposite

**Visual Example:**

```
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
```

**Mathematical Formula:**

```
cosine_similarity(A, B) = (A · B) / (||A|| × ||B||)

Where:
• A · B = Dot product of vectors
• ||A|| = Length (magnitude) of vector A
• ||B|| = Length of vector B
```

**In Code:**

```python
from sklearn.metrics.pairwise import cosine_similarity

vector_a = [0.8, 0.6, 0.3, ...]  # 384 dimensions
vector_b = [0.9, 0.4, 0.2, ...]  # 384 dimensions

similarity = cosine_similarity([vector_a], [vector_b])[0][0]
# Result: 0.91 (very similar!)
```

---

## Data Flow Diagram

```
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
```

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

```
sentence-transformers model: ~80MB RAM
8 chunk embeddings (384 × 8): ~24KB
Knowledge base text: ~12KB
──────────────────────────────
Total: ~80MB RAM (mostly model)
```

### Optimization Tips:

1. **Model caching:** Model loads once, stays in memory
2. **Pre-build knowledge base:** Build on startup, not per query
3. **Limit chunks:** More chunks = slower search (current: 8 chunks is fast)
4. **Smaller model:** `all-MiniLM-L6-v2` is already optimized (only 80MB)

---

## When RAG is Used vs. Skipped

### RAG is Used For:

✅ **Problem descriptions:**
```python
User: "My computer won't start"
# RAG searches for: computer, hardware, technical issues
# Finds relevant team routing instructions
```

✅ **Complex questions:**
```python
User: "How do I report a billing error?"
# RAG searches for: billing, payment, finance
# Finds specific procedures
```

### RAG is Skipped For:

❌ **Simple greetings:**
```python
User: "Hi"
# No RAG search (waste of time)
# Direct response: "Hello! How can I help?"
```

❌ **First message:**
```python
# App just started
# No RAG yet, just initial greeting
```

**Code Logic:**

```python
if not is_start and st.session_state.rag_initialized:
    if is_greeting:
        rag_context = ""  # Skip RAG for greetings
    else:
        # Use RAG for actual problems
        relevant_chunks = rag_system.search_relevant_context(user_message)
```

---

## RAG vs. Without RAG - Comparison

### Example 1: Login Issue

**Without RAG (Generic AI):**
```
User: "I can't login"
AI: "Try resetting your password or clearing cookies"
```
❌ Generic, might not match company procedures

**With RAG:**
```
User: "I can't login"
RAG finds: "Login issues → Technical Support team"
AI: "I'll route this to Technical Support. They specialize in 
     authentication issues. Issue ID: I001"
```
✅ Specific, follows company procedures

---

### Example 2: Billing Question

**Without RAG:**
```
User: "I was charged twice"
AI: "Contact billing department"
```
❌ Vague, no actionable info

**With RAG:**
```
User: "I was charged twice"
RAG finds: "Billing errors → Finance team (finance@company.com)"
AI: "I'll forward this to our Finance team who handle billing 
     discrepancies. They'll review and respond within 24 hours. 
     Issue ID: I002"
```
✅ Specific team, contact info, timeframe

---

## Session State & Initialization

### When RAG is Built:

```python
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
```

### Platform Switching:

```python
def switch_platform(platform):
    """Switch between email and slack platforms."""
    st.session_state.current_platform = platform
    
    # Reset RAG - different platform needs different instructions!
    st.session_state.rag_initialized = False
    
    st.rerun()

# Next run will rebuild RAG for new platform
```

---

## Troubleshooting

### Common Issues:

#### 1. "RAG: Model not loaded"
**Cause:** sentence-transformers failed to load

**Solution:**
```bash
pip install sentence-transformers
pip install torch  # Required dependency
```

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

```python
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
```

---

### 2. Custom Chunk Sizes

```python
# Smaller chunks (more precise but might lose context)
chunks = rag_system.chunk_text(text, chunk_size=200, overlap=30)

# Larger chunks (more context but less precise)
chunks = rag_system.chunk_text(text, chunk_size=500, overlap=100)
```

---

### 3. Different Embedding Models

```python
# Faster, smaller model
model = SentenceTransformer('paraphrase-MiniLM-L3-v2')  # 60MB

# More accurate, larger model
model = SentenceTransformer('all-mpnet-base-v2')  # 420MB

# Multilingual support
model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
```

---

## Files in Your System

```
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
```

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

```bash
# Install dependencies
pip install sentence-transformers

# Run app (RAG initializes automatically)
streamlit run app32_slack_and_email_with_voice.py

# Update instructions (edit the file directly)
nano instructions.txt  # or use any text editor
```

### User Flow:

```
User asks question → RAG searches instructions → Finds relevant info → 
AI reads context → Generates accurate answer ✅
```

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
