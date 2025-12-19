# Client Acquisition Platform

A complete full-stack system for capturing leads, managing CRM pipeline, automating follow-ups, and analyzing conversions. Features intelligent lead scoring, specialized landing pages, automated high-intent lead workflows, and **AI-powered insights with Google Gemini**.

## ✨ Key Features

### 🤖 AI-Powered Intelligence (NEW!)
- **Smart Lead Analysis**: AI quality assessment with priority scoring and close probability
- **Pain Point Analysis**: Automatic categorization and urgency detection
- **Email Generation**: Context-aware personalized emails (welcome, follow-up, demo)
- **Next Action Recommendations**: AI-suggested actions with timing and talking points
- **Powered by Google Gemini**: Advanced language model for intelligent insights

### Lead Management
- **Smart Lead Scoring**: Automatic 0-100 score based on source quality and company size
- **High-Intent Detection**: Leads scoring 60+ trigger priority workflows
- **7-Stage Pipeline**: NEW → CONTACTED → QUALIFIED → DEMO_BOOKED → PILOT → CONVERTED/LOST
- **Company Size Tracking**: Capture and score based on company employee count

### Specialized Landing Pages
- **Sales Follow-ups Landing**: Target sales teams struggling with manual follow-ups
- **CRM Cleanup Landing**: Target companies with messy, unorganized CRM data
- **Demo Booking Page**: Dedicated demo scheduling with status tracking

### Advanced Analytics
- **Conversion by Source**: Track which marketing channels convert best
- **Lead Score Distribution**: Visualize lead quality and conversion by score range
- **Time to Conversion**: Average and median sales cycle length
- **Status Funnel**: Complete visibility into pipeline progression

### Automation Integration
- **n8n Webhooks**: Trigger automations on lead creation and high-intent detection
- **Priority Alerts**: Sales director notified for very high-scoring leads (80+)
- **Welcome Sequences**: Automated emails based on lead score
- **CRM Tagging**: Auto-tag high-intent leads for filtering

## 🏗️ Architecture

- **Frontend:** React + Vite + TypeScript + Tailwind CSS
- **Backend:** FastAPI + SQLAlchemy + JWT Auth
- **AI:** Google Gemini API for intelligent insights
- **Automation:** n8n (webhook-based)
- **Database:** SQLite (swappable via DATABASE_URL)
- **Charts:** Recharts for analytics visualization

## 📁 Project Structure

```
client-acquisition-platform/
├── backend/
│   ├── app/
│   │   ├── api/           # API route handlers
│   │   ├── core/          # Config, security, dependencies
│   │   ├── database/      # DB session and initialization
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Business logic
│   │   └── integrations/  # n8n webhook integration
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/    # Reusable UI components
│   │   ├── pages/         # Page components
│   │   ├── services/      # API client services
│   │   ├── hooks/         # React hooks
│   │   └── types/         # TypeScript types
│   ├── package.json
│   └── vite.config.ts
└── automation/
    └── workflows/         # n8n workflow templates
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- n8n instance (optional for automation)

### Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # macOS/Linux
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create environment file:**
   ```bash
   copy .env.example .env  # Windows
   # cp .env.example .env  # macOS/Linux
   ```

5. **Edit `.env` and set required values:**
   ```
   DATABASE_URL=sqlite:///./app.db
   JWT_SECRET=your-secret-key-here-change-in-production
   N8N_WEBHOOK_URL=https://your-n8n-instance/webhook/lead
   GEMINI_API_KEY=your-gemini-api-key-here  # Get from https://makersuite.google.com/app/apikey
   ```

6. **Run the backend:**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

Backend will be available at `http://localhost:8000`

### Quick Start: AI Features

To enable AI-powered insights:

1. **Get Gemini API Key:** Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
2. **Add to `.env`:** `GEMINI_API_KEY=your-key-here`
3. **Restart backend**
4. **See full guide:** Check `QUICKSTART_AI.md` for detailed setup

### Frontend Setup

1. **Navigate to frontend directory:**
   ```bash
   cd frontend
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Run the development server:**
   ```bash
   npm run dev
   ```

Frontend will be available at `http://localhost:5173`

### n8n Setup (Optional)

1. **Install and run n8n:**
   ```bash
   npx n8n
   ```

2. **Import workflows:**
   - Go to n8n UI (usually `http://localhost:5678`)
   - Navigate to Workflows → Import from File
   - Import workflows from `automation/workflows/`
   - Activate each workflow

3. **Update webhook URL:**
   - Copy the webhook URL from n8n
   - Update `N8N_WEBHOOK_URL` in `backend/.env`

## 📋 Execution Order

Follow these steps to start the system:

1. ✅ **Start Backend** - Run FastAPI server
2. ✅ **Initialize Database** - Automatic on first run
3. ⚙️ **Import n8n Workflows** - Import and activate workflows
4. ✅ **Start Frontend** - Run Vite dev server
5. 🧪 **Create Test Lead** - Test the system
6. ✅ **Verify Automation** - Check n8n logs

## 🔑 Default Credentials

The system creates two default users on first run:

- **Admin:** `admin@example.com` / `admin123`
- **Sales:** `sales@example.com` / `sales123`

## 📡 API Endpoints

### Authentication
- `POST /auth/login` - Login with email/password

### Leads
- `POST /leads` - Create new lead (triggers n8n webhook)
- `GET /leads` - Get all leads
- `GET /leads/{id}` - Get specific lead
- `PUT /leads/{id}` - Update lead status/assignment
- `DELETE /leads/{id}` - Delete lead

### Analytics
- `GET /analytics/overview` - Get conversion metrics and charts

### Users
- `GET /users/me` - Get current user
- `GET /users` - Get all users (admin only)
- `POST /users` - Create user (admin only)

### AI Features
- `GET /ai/status` - Check if AI features are enabled
- `POST /ai/analyze-lead` - Analyze lead quality with AI
- `POST /ai/analyze-pain-point` - Categorize and analyze pain points
- `POST /ai/generate-email` - Generate personalized emails
- `POST /ai/suggest-action` - Get next action recommendations

**See `AI_FEATURES.md` for complete AI API documentation**

## 🗄️ Database Schema

### User
- `id` - Primary key
- `name` - User full name
- `email` - Unique email address
- `password_hash` - Hashed password
- `role` - admin or sales
- `created_at` - Timestamp

### Lead
- `id` - Primary key
- `name` - Lead name
- `email` - Unique email
- `phone` - Contact number
- `source` - Lead source (website, referral, etc.)
- `status` - NEW|CONTACTED|QUALIFIED|CONVERTED|LOST
- `assigned_to` - Foreign key to User
- `created_at` - Timestamp

### Activity
- `id` - Primary key
- `lead_id` - Foreign key to Lead
- `action` - Activity description
- `performed_by` - Foreign key to User
- `timestamp` - When action occurred

## 🤖 Automation Events

### lead_created
**Triggered:** When POST /leads creates a new lead

**Payload:**
```json
{
  "event": "lead_created",
  "lead_id": 1,
  "name": "John Doe",
  "email": "john@example.com",
  "phone": "+1234567890",
  "source": "website"
}
```

**Expected Actions:**
- Send welcome email to lead
- Notify sales team
- Schedule 24-hour follow-up

## 🔄 Database Migration

The system uses SQLite by default but supports any database via `DATABASE_URL`:

**PostgreSQL:**
```
DATABASE_URL=postgresql://user:password@localhost/dbname
```

**MySQL:**
```
DATABASE_URL=mysql://user:password@localhost/dbname
```

Just update `DATABASE_URL` in `.env` - no code changes needed!

## 🧪 Testing

### Create a Test Lead

1. Open frontend at `http://localhost:5173`
2. Login with admin credentials
3. Navigate to "Leads" page
4. Click "Create Lead"
5. Fill in the form and submit
6. Check n8n logs to verify webhook triggered

### Verify API

```bash
# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"admin123"}'

# Create Lead
curl -X POST http://localhost:8000/leads \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "name": "Test Lead",
    "email": "test@example.com",
    "phone": "1234567890",
    "source": "website"
  }'
```

## 📊 Features

### Frontend
- ✅ Landing page with feature showcase
- ✅ Login with JWT authentication
- ✅ Dashboard with lead statistics
- ✅ Lead management (CRUD operations)
- ✅ Analytics with charts (conversion rate, time series)
- ✅ Responsive design with Tailwind CSS
- ✅ Protected routes

### Backend
- ✅ FastAPI with async support
- ✅ JWT authentication
- ✅ SQLAlchemy ORM
- ✅ Pydantic validation
- ✅ Database-agnostic (swappable via DATABASE_URL)
- ✅ n8n webhook integration
- ✅ CORS configuration
- ✅ Auto database initialization

### Automation
- ✅ Welcome email on lead creation
- ✅ Sales team notifications
- ✅ Automatic follow-up scheduling
- ✅ Lead conversion workflows

## 🛠️ Development

### Backend Development
```bash
cd backend
uvicorn app.main:app --reload
```

### Frontend Development
```bash
cd frontend
npm run dev
```

### Build for Production

**Backend:**
```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Frontend:**
```bash
npm run build
npm run preview
```

## 📝 API Contracts

All API endpoints match the specification exactly:

- **POST /auth/login** - Input: `email, password` → Output: `access_token, refresh_token`
- **POST /leads** - Input: `name, email, phone, source` → Side Effect: trigger n8n webhook
- **GET /leads** - Output: `list_of_leads`
- **PUT /leads/{id}** - Input: `status, assigned_to, notes`
- **GET /analytics/overview** - Output: `conversion_rate, lead_counts, time_series`

## 🔐 Security

- JWT token-based authentication
- Password hashing with bcrypt
- Protected API routes
- CORS configuration
- Role-based access (admin/sales)

## 📦 Dependencies

### Backend
- fastapi - Web framework
- uvicorn - ASGI server
- sqlalchemy - ORM
- pydantic - Data validation
- python-jose - JWT handling
- passlib - Password hashing
- httpx - Async HTTP client
- google-generativeai - Gemini AI SDK

### Frontend
- react - UI framework
- react-router-dom - Routing
- axios - HTTP client
- recharts - Charts/analytics
- tailwindcss - Styling

## 📚 Documentation

- **[Quick Start AI Guide](QUICKSTART_AI.md)** - Get AI features running in 3 steps
- **[AI Features Documentation](AI_FEATURES.md)** - Complete AI API reference
- **Test AI Integration:** Run `python test_ai.py` to verify setup

## 🤝 Contributing

This is a production-ready template. Customize as needed:

1. Update branding and styling
2. Add email service integration (SendGrid, etc.)
3. Configure n8n workflows with real services
4. Add more analytics features
5. Implement advanced CRM features

## 📄 License

MIT License - Feel free to use for your projects!

## 🆘 Support

For issues or questions:
1. Check the execution order
2. Verify environment variables
3. Check backend/frontend logs
4. Verify n8n webhook URL is correct

---

**Built with ❤️ following the JSON specification exactly**
