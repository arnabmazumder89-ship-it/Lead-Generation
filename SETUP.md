# 🚀 Complete Setup & Quick Start Guide

## Table of Contents
1. [Quick Start](#quick-start)
2. [AI Integration Setup](#ai-integration-setup)
3. [Multi-Tenant Setup](#multi-tenant-setup)
4. [Lead Import System](#lead-import-system)
5. [Telegram Bot Setup](#telegram-bot-setup)
6. [Troubleshooting](#troubleshooting)

---

# Quick Start

## Option 1: Automated Startup (Windows)

Simply double-click:
```
start-all.bat
```

This will automatically:
- Create Python virtual environment
- Install all Python dependencies  
- Install all Node.js dependencies
- Start backend on port 8000
- Start frontend on port 5173

## Option 2: Manual Startup

### Start Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Start Frontend (new terminal)
```bash
cd frontend
npm install
npm run dev
```

## Access the Application

- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs

## Login Credentials

- **Admin:** admin@example.com / admin123
- **Sales:** sales@example.com / sales123

## First Steps

1. ✅ Login with admin credentials
2. ✅ Navigate to "Leads" page
3. ✅ Click "Create Lead" 
4. ✅ Fill the form and submit
5. ✅ View the dashboard for statistics
6. ✅ Check analytics for charts

---

# AI Integration Setup

## 🚀 Get Started in 3 Steps

### Step 1: Get Your Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy your new API key

### Step 2: Configure the Application

1. Open `backend/.env` file
2. Add your API key:
   ```
   GEMINI_API_KEY=AIzaSy...your-key-here
   ```
3. Save the file

### Step 3: Restart Backend Server

```bash
# Stop the current server (Ctrl+C if running)
cd backend
uvicorn app.main:app --reload
```

## ✅ Verify AI Installation

1. **Check AI Status:**
   - Open browser to: http://localhost:8000/ai/status
   - Should show: `{"enabled": true, "message": "AI features are enabled"}`

2. **Test in UI:**
   - Login to application
   - Go to Leads page
   - Click "View" on any lead
   - See "AI Insights" section at bottom

## 🎯 Available AI Features

### 1. Analyze Lead Quality
- Get AI-powered quality assessment
- See priority levels (High/Medium/Low)
- Get recommended engagement approach
- View estimated close probability

### 2. Generate Personalized Emails
- Welcome emails for new leads
- Follow-up emails
- Demo confirmation emails
- Copy to clipboard with one click

### 3. Get Smart Recommendations
- Optimal next actions
- Best timing for contact
- Talking points for calls
- Success probability estimates

### 4. Analyze Pain Points
- Categorize customer problems
- Assess urgency levels
- Get solution suggestions
- Understand complexity

### 5. AI-Powered Search
- Search leads with natural language
- Examples: "high-value enterprise leads", "new website leads"
- Instant filtering and explanations
- Smart matching based on multiple criteria

### 6. Web Lead Discovery
- **Find NEW customers for your products**
- Describe your product/service
- Get ideal customer profiles
- Receive target company suggestions
- LinkedIn/Google search strategies
- Industry-specific value propositions

### 7. Google Custom Search Integration ✅
- Search websites and companies via Google Custom Search API
- Extract company information from search results
- Auto-import leads with deduplication
- Configurable search filters (site, file type)

### 8. Yelp Fusion Business Search ✅
- **Local business discovery via RapidAPI**
- Search businesses by term, location, and categories
- Get business ratings, reviews, and contact info
- Location-based radius search
- Filter by rating, review count, or best match

---

# Multi-Tenant Setup

## ✅ What's Implemented

### Backend (Completed)
- ✅ Tenant model with subscription plans (Free, Pro, Enterprise)
- ✅ User-tenant relationships with role-based access (Owner, Admin, Member, Viewer)
- ✅ AI conversation history tracking
- ✅ AI usage logs and quota management
- ✅ Tenant middleware for automatic data isolation
- ✅ Tenant management APIs (create, update, invite, upgrade)
- ✅ 9 Advanced AI features (enrichment, content gen, sentiment, objections, etc.)
- ✅ Database migration file

### Frontend (Completed)
- ✅ Tenant service (API client)
- ✅ Advanced AI service (API client)
- ✅ Tenant Dashboard component (usage visualization)
- ✅ AI Features Panel component (all 9 AI features)

## 🏁 Getting Started with Multi-Tenant

### Step 1: Run Database Migration

```bash
cd backend

# If using SQLite (no migration needed, tables auto-created)
# Just restart the backend

# If using Alembic migrations:
alembic upgrade head
```

### Step 2: Create Your First Tenant

**Option A: Via API**
```bash
curl -X POST http://localhost:8000/api/tenants/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "company_name": "My Company",
    "slug": "my-company",
    "billing_email": "billing@mycompany.com",
    "subscription_plan": "free"
  }'
```

**Option B: Via Frontend**
```tsx
import { tenantService } from './services/tenantService';

const createTenant = async () => {
  const tenant = await tenantService.createTenant({
    company_name: "My Company",
    slug: "my-company",
    billing_email: "billing@mycompany.com",
    subscription_plan: "free"
  });
  console.log("Tenant created:", tenant);
};
```

### Step 3: Test Advanced AI Features

```bash
# Enrich a lead
curl -X POST http://localhost:8000/api/ai/advanced/enrich-lead \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"lead_id": 1}'

# Generate content
curl -X POST http://localhost:8000/api/ai/advanced/generate-content \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "content_type": "email",
    "topic": "Introduction to our platform",
    "tone": "professional"
  }'

# Analyze sentiment
curl -X POST http://localhost:8000/api/ai/advanced/analyze-sentiment \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"text": "I love your product! When can we start?"}'
```

---

# Lead Import System

## What Was Implemented

✅ **Backend Changes:**
- Extended Lead model with `source_id`, `import_batch_id`, `metadata` fields
- Added deduplication logic by email and source_id
- Created bulk import service with batch tracking
- New API endpoints: `/api/leads/import/bulk` and `/api/leads/import/status`
- Enhanced lead scoring for Apollo (+40), LinkedIn (+40), Upwork (+40)
- Platform integration helpers for direct API calls

✅ **Frontend Components:**
- `LeadImportPanel.tsx` - Full-featured import UI
- CSV upload with drag-and-drop
- Template downloads for each platform
- Import history and statistics

✅ **n8n Workflows:**
- `apollo_lead_import.json` - Apollo.io automation (every 6 hours)
- `linkedin_lead_import.json` - LinkedIn CSV import (daily)
- `upwork_lead_import.json` - Upwork RSS parsing (every 4 hours)

## Setup Steps

### 1. Run Database Migration

```bash
cd backend/migrations
python add_lead_import_tracking.py
```

This adds the new columns and indexes to your existing database.

### 2. Install New Dependencies

```bash
cd backend
pip install -r requirements.txt
```

New packages: `feedparser`, `requests`, `python-dotenv`

### 3. Configure Environment Variables

Add to your `.env` file:

```env
# Apollo.io Integration
APOLLO_API_KEY=your_apollo_api_key_here

# LinkedIn Export Path (for n8n workflow)
LINKEDIN_EXPORT_PATH=/path/to/exports/linkedin_leads.csv

# API Configuration (for n8n)
API_BASE_URL=http://localhost:8000
API_TOKEN=your_jwt_token_here

# Google Custom Search API (for website/company search)
# Get from: https://console.cloud.google.com/apis/credentials
GOOGLE_API_KEY=your_google_api_key_here
# Get from: https://programmablesearchengine.google.com/
GOOGLE_SEARCH_ENGINE_ID=your_search_engine_cx_id

# RapidAPI (for Yelp Fusion business search)
# Get from: https://rapidapi.com/hub
RAPIDAPI_KEY=your_rapidapi_key_here
```


### 4. Import n8n Workflows

**Option A: Via n8n UI**
1. Open n8n at `http://localhost:5678`
2. Click "Import workflow"
3. Upload each JSON file from `automation/workflows/`:
   - `apollo_lead_import.json`
   - `linkedin_lead_import.json`
   - `upwork_lead_import.json`
4. Configure credentials and activate

**Option B: Via CLI**
```bash
# Copy workflow files to n8n
cp automation/workflows/*.json ~/.n8n/workflows/
```

## Platform-Specific Notes

### Apollo.io
- **API Key:** Get from https://apollo.io/settings/api
- **Rate Limits:** 100 requests/hour on free plan
- **Best Fields:** Email, phone, title, company, LinkedIn URL
- **Note:** Requires paid Apollo account for phone numbers

### LinkedIn Sales Navigator
- **No API Access:** Must use CSV export
- **Export Limits:** 2,500 leads per export
- **Schedule:** Export weekly and place in configured path
- **Fields:** Name, email, phone, company, title, location

### Upwork
- **RSS Feed:** Public, no authentication needed
- **Limitations:** No client email addresses exposed
- **Use Case:** Identify high-budget projects and research clients
- **Note:** Best for B2B SaaS targeting Upwork clients

---

# Telegram Bot Setup

## Why Telegram Instead of WhatsApp?

✅ **100% Free** - No Twilio costs, no WhatsApp Business API fees  
✅ **Easy Setup** - Create bot in 5 minutes  
✅ **Instant Notifications** - Real-time push to mobile & desktop  
✅ **No Phone Number Required** - Works with email only  
✅ **Developer Friendly** - Simple HTTP API, perfect for n8n  

## Step 1: Create Your Telegram Bot

### 1.1 Find BotFather
1. Open Telegram app (mobile or desktop)
2. Search for **@BotFather** (official Telegram bot creator)
3. Start a chat with BotFather

### 1.2 Create New Bot
Send this command:
```
/newbot
```

BotFather will ask for:
1. **Bot name** (display name, can have spaces)
   - Example: `Lead Reply Notifier`
   
2. **Bot username** (unique, must end with 'bot')
   - Example: `my_lead_reply_bot`

### 1.3 Save Your Bot Token
BotFather will give you a token like:
```
6234567890:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw
```

**⚠️ IMPORTANT:** Save this token securely! You'll need it for n8n.

## Step 2: Get Your Chat ID

### Method 1 - Easy
1. Search for **@userinfobot** in Telegram
2. Start chat and it will instantly show your Chat ID
3. Save this number (e.g., `123456789`)

### Method 2 - Manual
Visit this URL in browser (replace `YOUR_BOT_TOKEN`):
```
https://api.telegram.org/botYOUR_BOT_TOKEN/getUpdates
```

Look for `"chat":{"id":123456789}` in the response.

## Step 3: Configure n8n Workflow

### 3.1 Install n8n (if not already)
```bash
# Option 1: Run with npx
npx n8n

# Option 2: Docker
docker run -it --rm --name n8n -p 5678:5678 n8nio/n8n

# Option 3: Install globally
npm install -g n8n
n8n
```

Access n8n at: **http://localhost:5678**

### 3.2 Set Up Email Reply Notifications

1. **Import workflow** from `automation/workflows/`
2. **Configure IMAP** for Gmail:
   - Host: imap.gmail.com
   - Port: 993
   - User: your-email@gmail.com
   - Password: Your Gmail app password
   - SSL/TLS: true

**To create Gmail App Password:**
1. Go to Google Account → Security
2. Enable 2-Factor Authentication
3. Search "App passwords"
4. Create app password for "Mail"
5. Use that password in n8n

3. **Configure Telegram node:**
   - Bot Token: From BotFather
   - Chat ID: Your chat ID

### 3.3 Test Telegram Notifications

```bash
# Send test message via curl
curl -X POST \
  https://api.telegram.org/botYOUR_TOKEN/sendMessage \
  -H 'Content-Type: application/json' \
  -d '{
    "chat_id": "YOUR_CHAT_ID",
    "text": "🧪 Test message from n8n!"
  }'
```

## Advanced: Group Notifications

### Send to Telegram Group (Team Notifications)

1. **Create Telegram Group:**
   - Create new group in Telegram
   - Add your bot to the group
   - Make bot an admin

2. **Get Group Chat ID:**
   - Send a message in the group
   - Visit: `https://api.telegram.org/botYOUR_TOKEN/getUpdates`
   - Look for `"chat":{"id":-123456789}` (negative number)
   - Use this negative number as chat_id

## Cost Comparison

### Telegram (FREE)
- ✅ Unlimited messages
- ✅ Unlimited bots
- ✅ Group notifications
- ✅ File sharing
- ✅ No monthly fees
- **Total: $0/month**

### Twilio WhatsApp
- ❌ $0.005 per message
- ❌ 1000 messages = $5
- ❌ Requires business verification
- **Total: ~$5-50/month**

**Winner: Telegram** 🏆

---

# Troubleshooting

## Backend Issues

**Backend won't start:**
- Check Python version (3.10+)
- Verify virtual environment is activated
- Check `.env` file exists

**Database errors:**
- Delete `app.db` file and restart backend
- Database will be recreated with default users

## Frontend Issues

**Frontend won't start:**
- Check Node version (18+)
- Delete `node_modules` and run `npm install` again
- Check port 5173 is not in use

**Can't login:**
- Verify backend is running on port 8000
- Check browser console for errors
- Verify `.env` has JWT_SECRET set

## AI Issues

**"AI features are not enabled" message:**
- Check `.env` file has `GEMINI_API_KEY=...`
- Restart backend server
- Verify API key is valid

**No AI insights appearing:**
- Ensure lead has sufficient data (name, email, notes)
- Check browser console for errors
- Verify you're logged in

**API errors:**
- Check Gemini API quotas
- Verify internet connection
- Review backend logs

## Telegram Issues

**Emails Not Sending:**
- Check Gmail credentials in n8n
- Verify Gmail "Less secure apps" or use App Password
- Check n8n execution logs

**Telegram Not Receiving Messages:**
- Verify bot token is correct
- Make sure you clicked START on bot
- Check Chat ID is correct (use @userinfobot)
- Test bot manually: Send message to bot first

**Reply Detection Not Working:**
- Verify IMAP credentials
- Check "Allow less secure apps" in Gmail
- Use Gmail App Password instead of regular password
- Check IMAP is enabled in Gmail settings
- Verify email trigger is activated in n8n

## Multi-Tenant Issues

**"Tenant not found":**
Ensure user is assigned to a tenant:
```sql
UPDATE users SET tenant_id = 1 WHERE id = YOUR_USER_ID;
```

**"AI quota exceeded":**
Upgrade plan or wait for monthly reset:
```tsx
const stats = await tenantService.getUsageStats();
console.log("Resets at:", stats.ai_requests_reset_at);
```

## Lead Import Issues

**Apollo API Returns 401:**
Check `APOLLO_API_KEY` in `.env` file

**LinkedIn Import Not Working:**
1. Verify CSV path in `LINKEDIN_EXPORT_PATH`
2. Check CSV format matches expected columns
3. Ensure UTF-8 encoding

**Upwork Feed Empty:**
1. Adjust search query in workflow
2. Lower min_budget filter
3. Check RSS feed URL is accessible

**Duplicates Still Imported:**
1. Ensure `source_id` is being set
2. Check `skip_duplicates: true` in request
3. Verify tenant_id isolation

---

# What's Next?

## Immediate Next Steps

1. ✅ **Test all features** in development
2. ✅ **Configure API Keys** (Gemini, Apollo, Telegram)
3. ✅ **Set up n8n workflows**
4. ✅ **Add UI components** to your pages
5. ✅ **Test imports** from various platforms

## Production Deployment

1. ✅ **Configure plans** and pricing
2. ✅ **Add payment integration** (Stripe/PayPal)
3. ✅ **Switch to PostgreSQL/MySQL** by updating DATABASE_URL
4. ✅ **Deploy to production**
5. ✅ **Set up monitoring and analytics**

## Customization

1. ✅ **Customize the UI** in `frontend/src/`
2. ✅ **Add business logic** in `backend/app/services/`
3. ✅ **Adjust lead scoring rules**
4. ✅ **Modify search criteria in workflows**
5. ✅ **Add custom metadata fields**
6. ✅ **Create source-specific filters in UI**

---

# 🎉 You're All Set!

Your platform now has:
- ✅ Complete lead management system
- ✅ AI-powered insights and automation
- ✅ Enterprise multi-tenancy
- ✅ 9 advanced AI features
- ✅ Lead import from multiple sources
- ✅ Telegram notifications
- ✅ Usage tracking & quotas
- ✅ Role-based access control
- ✅ Subscription management
- ✅ Complete data isolation

**Happy building!** 🚀

---

Need help? Check the main [README.md](README.md) for detailed documentation.
