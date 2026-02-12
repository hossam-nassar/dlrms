# DLRMS - Document Lifecycle & Renewal Management System

A comprehensive enterprise document tracking application designed for Qatar corporate compliance with renewal and expiry management.

## 🎯 Overview

DLRMS helps organizations track, manage, and stay compliant with corporate documents such as Commercial Registrations, Trade Licenses, Lease Agreements, Establishment Cards, and more. The system provides proactive notifications, audit trails, and analytics to ensure no document expires without notice.

## ✨ Features

### Document Management
- **Generic Document Model**: Support for unlimited document types with custom field definitions
- **Dynamic Fields**: Define text, number, date, boolean, and select fields per document type
- **Version History**: Track document renewals with full version history
- **Attachments**: Upload and manage document files and supporting materials

### Date Event Tracking
- **Multiple Events**: Track multiple dates per document (expiry, renewal, review, etc.)
- **Independent Notifications**: Each date event has its own notification schedule
- **Status Engine**: Automatic status calculation based on proximity to dates
  - Active: >60 days
  - Upcoming: 31-60 days
  - Warning: 8-30 days
  - Critical: 1-7 days
  - Expired: ≤0 days

### Notifications
- **Email Notifications**: Automated email alerts before document events
- **In-App Notifications**: Real-time notification panel in the application
- **Escalation**: Critical documents escalate to managers
- **Customizable Schedule**: Configure notification days per event type

### Analytics & Reporting
- **Dashboard**: Visual overview of document status distribution
- **Charts**: Document counts by type and status
- **Upcoming Events**: Calendar view of near-term expirations
- **Export**: Export filtered documents to Excel or CSV

### Security
- **Role-Based Access Control**: Admin, Manager, Staff, Viewer roles
- **JWT Authentication**: Secure token-based authentication
- **Audit Trail**: Complete log of all document changes
- **Permission System**: Fine-grained permissions per operation

## 🏗 Architecture

### Tech Stack

**Backend:**
- Python 3.11
- FastAPI (REST API)
- SQLAlchemy 2.0 (ORM)
- PostgreSQL 15 (Database)
- Alembic (Migrations)
- APScheduler (Background Jobs)
- JWT + bcrypt (Authentication)

**Frontend:**
- React 18 with TypeScript
- Vite (Build Tool)
- Tailwind CSS (Styling)
- Zustand (State Management)
- React Router v6 (Routing)
- React Hook Form (Forms)
- Recharts (Charts)
- Headless UI (Components)

**Deployment:**
- Docker & Docker Compose

### Project Structure

```
dlrms/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── endpoints/      # API route handlers
│   │   ├── core/               # Config, security, database
│   │   ├── models/             # SQLAlchemy models
│   │   ├── schemas/            # Pydantic schemas
│   │   ├── services/           # Business logic
│   │   └── scripts/            # Utilities (seed data)
│   ├── alembic/                # Database migrations
│   ├── uploads/                # File storage
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/         # React components
│   │   │   ├── auth/
│   │   │   ├── dashboard/
│   │   │   ├── documents/
│   │   │   ├── layout/
│   │   │   └── notifications/
│   │   ├── services/           # API client
│   │   ├── stores/             # Zustand stores
│   │   └── types/              # TypeScript types
│   ├── Dockerfile
│   └── package.json
└── docker-compose.yml
```

## 🚀 Getting Started

### Prerequisites

- Docker & Docker Compose
- Node.js 20+ (for local frontend development)
- Python 3.11+ (for local backend development)

### Quick Start with Docker

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd dlrms
   ```

2. **Start the application:**
   ```bash
   docker-compose up --build
   ```

3. **Access the application:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

4. **Default admin credentials:**
   - Email: admin@fba.qa
   - Password: admin123

### Local Development

**Backend:**
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL="postgresql://dlrms:dlrms123@localhost:5432/dlrms"
export SECRET_KEY="your-secret-key"

# Run migrations
alembic upgrade head

# Seed data
python -m app.scripts.seed_data

# Start server
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

## 📖 API Documentation

### Authentication

```http
POST /api/auth/login
Content-Type: application/x-www-form-urlencoded

username=admin@fba.qa&password=admin123
```

Response:
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

### Documents

```http
GET /api/documents
Authorization: Bearer <token>

# Query Parameters:
# - search: Search in reference number, entity name
# - document_type_id: Filter by type
# - status: Filter by status (active, upcoming, warning, critical, expired)
# - page: Page number
# - per_page: Items per page
```

### Full API Reference

Visit http://localhost:8000/docs for interactive Swagger documentation.

## 🗃 Database Schema

### Core Tables

| Table | Description |
|-------|-------------|
| users | System users with role assignments |
| roles | Role definitions with permissions |
| document_types | Document type configurations |
| field_definitions | Custom field schemas per type |
| date_event_templates | Default date events per type |
| documents | Document records |
| field_values | Custom field data |
| date_events | Document date events |
| attachments | File attachments |
| notifications | User notifications |
| audit_logs | Change history |
| saved_views | User-saved filter configurations |

## 🔐 Roles & Permissions

| Role | Permissions |
|------|-------------|
| Admin | Full system access, user management |
| Manager | Document management, reports, view all |
| Staff | Create/edit own documents |
| Viewer | Read-only access |

## 📊 Pre-configured Document Types

The system comes with 5 document types configured for Qatar corporate compliance:

1. **Commercial Registration (CR)**
   - Registration Number, Issue Date, Expiry Date
   - Registered Activities, Capital Amount

2. **Trade License (TL)**
   - License Number, Category
   - Location/Municipality

3. **Lease Agreement (LEASE)**
   - Property Address, Landlord Details
   - Start Date, End Date, Monthly Rent

4. **Establishment Card (ESTAB)**
   - Card Number, Total Employees
   - Qatari Count, Annual Review Date

5. **Vehicle Advertisement Permit (VAP)**
   - Permit Number, Vehicle Details
   - Advertisement Description

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL connection string | postgresql://dlrms:dlrms123@db:5432/dlrms |
| SECRET_KEY | JWT signing key | (required) |
| ACCESS_TOKEN_EXPIRE_MINUTES | Token expiry | 30 |
| SMTP_HOST | Email server | smtp.gmail.com |
| SMTP_PORT | Email port | 587 |
| SMTP_USER | Email username | - |
| SMTP_PASSWORD | Email password | - |
| NOTIFICATION_FROM_EMAIL | Sender email | noreply@fba.qa |

### Notification Schedule

Notifications are processed daily at 7:00 AM. Configure notification days in the date_event_templates for each document type.

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## 📦 Production Deployment

1. **Environment Setup:**
   - Use production-grade PostgreSQL
   - Configure secure SECRET_KEY
   - Set up SMTP for email notifications

2. **Build & Deploy:**
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

3. **SSL/TLS:**
   - Use reverse proxy (nginx/traefik)
   - Configure SSL certificates

## 🔧 Maintenance

### Backup

```bash
# Database backup
docker exec dlrms-db pg_dump -U dlrms dlrms > backup.sql

# Restore
docker exec -i dlrms-db psql -U dlrms dlrms < backup.sql
```

### Logs

```bash
# View logs
docker-compose logs -f backend
docker-compose logs -f frontend
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

This project is proprietary software developed for FBA Real Estate Group.

## 📞 Support

For support, contact the IT department or raise an issue in the repository.

---

**Built with ❤️ for FBA Real Estate Group**
