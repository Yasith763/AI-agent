# 🔐 Google Service Account Credentials Explained

## What is credentials.json?

The `credentials.json` file is a **Google Cloud Service Account key** that allows your Savi chatbot to authenticate and interact with Google APIs programmatically without requiring user login.

---

## 📋 File Structure Breakdown

```json
{
  "type": "service_account",                    // ← Account type
  "project_id": "chatbot-sheets-access-485111", // ← Your Google Cloud project
  "private_key_id": "64fec...",                 // ← Key identifier
  "private_key": "-----BEGIN PRIVATE KEY-----...", // ← RSA private key (authentication)
  "client_email": "chatbot-service-account@...", // ← Service account email
  "client_id": "103068602623187652287",         // ← Unique client ID
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/...",
  "universe_domain": "googleapis.com"           // ← Google API domain
}
```

---

## 🔑 Key Components Explained

### 1. **Service Account** (`type`)
- **What:** A special type of Google account used by applications (not humans)
- **Purpose:** Allows your chatbot to act as a "robot user" with its own identity
- **Analogy:** Like giving your app its own Google account that never needs to log in manually

### 2. **Project ID** (`project_id`)
- **Value:** `chatbot-sheets-access-485111`
- **Purpose:** Links this service account to your specific Google Cloud project
- **Location:** Created in [Google Cloud Console](https://console.cloud.google.com)

### 3. **Private Key** (`private_key`)
- **What:** A 2048-bit RSA private key (encrypted credentials)
- **Purpose:** Used to cryptographically sign authentication tokens
- **Security:** 🔒 **NEVER share this publicly** - anyone with this key can impersonate your bot
- **Format:** PEM format (Privacy-Enhanced Mail)

### 4. **Client Email** (`client_email`)
- **Value:** `chatbot-service-account@chatbot-sheets-access-485111.iam.gserviceaccount.com`
- **Purpose:** The "email address" of your service account
- **Usage:** You share Google Sheets/Docs with this email to grant access

### 5. **Authentication URIs**
- **`auth_uri`:** Where to request authorization tokens
- **`token_uri`:** Where to exchange credentials for access tokens
- **`auth_provider_x509_cert_url`:** Google's public certificates for verification

---

## 🛠️ How It's Used in Savi Chatbot

### Current Implementation (app26)

```python
# Google credentials (for backup sheets only)
SCOPE = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]
```

**Note:** In your current version (`app26_slack_and_email_with_voice.py`), credentials.json is **defined but NOT actively used** because:
- Primary storage is **Supabase** (PostgreSQL database)
- Google Sheets functionality exists as **backup/fallback**
- The `SCOPE` variable is defined but credentials are not loaded

### Historical Usage (Older Versions)

In earlier versions like `app.py`, `app10_with_rag.py`:

```python
from google.oauth2.service_account import Credentials

CREDS = Credentials.from_service_account_file(
    "credentials.json", 
    scopes=SCOPE
)

# Then used with gspread library
import gspread
client = gspread.authorize(CREDS)
spreadsheet = client.open_by_key("your-sheet-id")
```

---

## 📊 What APIs Does It Access?

### 1. **Google Sheets API** (`spreadsheets.google.com/feeds`)
- **Purpose:** Read/write data to Google Sheets
- **Use Case:** Store chat history, team replies, issue tracking (backup method)
- **Example:** Logging all user conversations to a shared spreadsheet

### 2. **Google Drive API** (`auth/drive`)
- **Purpose:** Access files in Google Drive (including Sheets and Docs)
- **Use Case:** Read instructions from Google Docs, upload backup data
- **Example:** Fetching chatbot instructions from a shared Google Doc

---

## 🔐 Security Best Practices

### ✅ DO:
1. **Keep it private** - Add `credentials.json` to `.gitignore`
2. **Restrict permissions** - Only grant necessary API scopes
3. **Rotate keys** - Periodically create new keys in Google Cloud Console
4. **Use environment variables** - For extra security, store key contents in `.env`
5. **Monitor usage** - Check Google Cloud Console for unexpected API calls

### ❌ DON'T:
1. **Never commit to GitHub** - It's in your `.gitignore`, keep it there!
2. **Don't share publicly** - Anyone with this file controls your Google APIs
3. **Don't email it** - Use secure sharing methods (encrypted files)
4. **Don't use in public repos** - Even in "private" branches

---

## 📂 File Location in Your Project

```
AI agent/
├── credentials.json              ← Root directory
├── merged/
│   ├── credentials.json          ← Merged version directory
│   └── main/
│       └── credentials.json      ← Main working directory
└── new/
    └── credentials.json          ← New features directory
```

**Multiple copies exist** - Ensure they're all identical or remove duplicates to avoid confusion.

---

## 🔄 How Authentication Works

```
┌──────────────┐
│ Savi Chatbot │
└──────┬───────┘
       │ 1. Read credentials.json
       ▼
┌─────────────────────────────┐
│ google.oauth2.Credentials   │ ← Parse private key
└──────────┬──────────────────┘
           │ 2. Sign JWT token with private key
           ▼
┌─────────────────────────────┐
│ Google Token Server         │ ← Exchange JWT for access token
│ (oauth2.googleapis.com)     │
└──────────┬──────────────────┘
           │ 3. Return access token (valid for 1 hour)
           ▼
┌─────────────────────────────┐
│ Google Sheets/Drive API     │ ← Make API requests with token
└─────────────────────────────┘
```

1. **Local:** App reads `credentials.json` and creates a JWT (JSON Web Token)
2. **Sign:** JWT is signed with the private key (proves identity)
3. **Exchange:** Send JWT to Google → Get back an access token
4. **Authenticate:** Use access token in API headers: `Authorization: Bearer <token>`
5. **Expire & Refresh:** Token expires after 1 hour, library auto-refreshes

---

## 🛠️ How to Create Your Own (If Needed)

### Step 1: Create Google Cloud Project
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create new project: `chatbot-sheets-access-485111`
3. Note the project ID

### Step 2: Enable APIs
1. Navigate to "APIs & Services" → "Library"
2. Enable:
   - Google Sheets API
   - Google Drive API

### Step 3: Create Service Account
1. Go to "IAM & Admin" → "Service Accounts"
2. Click "Create Service Account"
3. Name: `chatbot-service-account`
4. Grant role: "Editor" (or custom permissions)

### Step 4: Generate Key
1. Click on the service account
2. Go to "Keys" tab
3. Click "Add Key" → "Create new key"
4. Choose format: **JSON**
5. Download → Save as `credentials.json`

### Step 5: Share Access
1. Open your Google Sheet/Doc
2. Click "Share"
3. Add email: `chatbot-service-account@chatbot-sheets-access-485111.iam.gserviceaccount.com`
4. Grant "Editor" permissions

---

## 🚨 Troubleshooting

### Error: "File not found: credentials.json"
**Solution:** Make sure `credentials.json` is in the same directory as your Python script or use absolute path:
```python
CREDS = Credentials.from_service_account_file(
    "/absolute/path/to/credentials.json"
)
```

### Error: "Permission denied"
**Solution:** Service account email needs to be invited to the Google Sheet/Doc with Editor access.

### Error: "Invalid grant"
**Solution:** System clock might be wrong. JWT tokens are time-sensitive (check computer time).

### Error: "API not enabled"
**Solution:** Enable Google Sheets API and Drive API in Google Cloud Console.

---

## 🔄 Migration Path: Sheets → Supabase

Your project has **evolved** from Google Sheets to Supabase:

| Aspect | Google Sheets (Old) | Supabase (Current) |
|--------|---------------------|-------------------|
| **Storage** | Spreadsheets | PostgreSQL Database |
| **Authentication** | credentials.json | SUPABASE_KEY in .env |
| **Speed** | Slow (API calls) | Fast (direct SQL) |
| **Structure** | Rows/Columns | Tables/Relations |
| **Scalability** | Limited | High |
| **Cost** | Free (quota limits) | Free tier + paid plans |
| **Use in app26** | Backup only | Primary storage |

---

## 📝 Current Status in Your App

**In `app26_slack_and_email_with_voice.py`:**

```python
# Google credentials (for backup sheets only)
SCOPE = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]
```

**Status:** 🟡 **Defined but NOT used**

**Why?** Your app now uses:
- ✅ **Supabase** for database operations
- ✅ **Google Docs API** (via GOOGLE_API_KEY in .env) for instructions
- ⏸️ **Sheets functionality** exists in older versions as fallback

**Recommendation:** 
- Keep `credentials.json` if you plan to add Google Sheets backup
- Otherwise, it's safe to ignore (no harm in keeping it)

---

## 🔒 Security Checklist

- [x] credentials.json in `.gitignore`
- [x] Not committed to version control
- [x] Only shared with authorized team members
- [x] Service account has minimal permissions (only Sheets + Drive)
- [ ] Consider rotating keys every 90 days
- [ ] Monitor Google Cloud Console for unexpected usage

---

## 📚 Related Files in Your Project

1. **`.env`** - Contains other credentials:
   - `GEMINI_API_KEY` - Google AI API key
   - `SLACK_BOT_TOKEN` - Slack bot authentication
   - `SUPABASE_URL` - Supabase database URL
   - `SUPABASE_KEY` - Supabase API key
   - `GOOGLE_API_KEY` - Google Docs/API key (different from service account)

2. **`.gitignore`** - Should include:
   ```
   credentials.json
   .env
   *.key
   ```

---

## 🎯 Summary

**credentials.json is:**
- ✅ A Google Cloud service account key
- ✅ Used for authenticating to Google APIs (Sheets, Drive)
- ✅ Required in older versions of your app
- ⏸️ Currently defined but not actively used (Supabase is primary)
- 🔒 Must be kept secret (like a password)
- 🔐 Contains a private key that proves identity

**In your current app:**
- Primary: **Supabase** (database)
- Secondary: **Google Docs API** (instructions via GOOGLE_API_KEY)
- Backup: **Google Sheets** (credentials.json) - *not implemented in app26*

**Security:** Never share, commit, or expose this file publicly!
