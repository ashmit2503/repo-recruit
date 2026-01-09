# RepoRecruit

AI-powered developer matching platform that analyzes GitHub portfolios to connect developers with relevant job opportunities.

## Features

- **GitHub Integration**: Connect your GitHub and get repositories analyzed automatically
- **AI Analysis**: GPT-4 powered summaries and skill extraction
- **Smart Matching**: Algorithm-based job matching (70% skills + 15% experience + 15% projects)
- **Developer Portal**: View profile, manage repos, browse job matches
- **Company Portal**: Post jobs, discover matched developers, contact candidates

## Tech Stack

**Backend**: Django 5, Django REST Framework, Celery, PostgreSQL, Redis
**Frontend**: React 18, TypeScript, Vite, React Query, Zustand
**AI**: OpenAI GPT-4, scikit-learn (ML quality prediction)
**Infrastructure**: Docker, nginx, GitHub Actions CI/CD

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 20+
- (Optional) OpenAI API key for AI features

### Development Setup

```bash
# Clone the repository
git clone https://github.com/your-org/repo-recruit.git
cd repo-recruit

# Copy environment file
cp .env.example .env
# Edit .env with your settings

# Start backend services
docker-compose up -d

# Run migrations
docker-compose exec web python manage.py migrate

# Create admin user
docker-compose exec web python manage.py createsuperuser

# Start frontend
cd frontend
npm install
npm run dev
```

### Access
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000/api/v1/
- **Admin**: http://localhost:8000/admin/
- **API Docs**: http://localhost:8000/api/docs/ (dev only)

## Project Structure

```
repo-recruit/
├── backend/
│   ├── apps/
│   │   ├── users/          # Auth, Developer, Company
│   │   ├── github/         # OAuth, API client
│   │   ├── repositories/   # Analysis, ML model
│   │   ├── skills/         # Skill extraction
│   │   ├── jobs/           # Job postings
│   │   ├── matching/       # Matching algorithm
│   │   ├── notifications/  # Notifications
│   │   └── ai/             # GPT-4 integration
│   ├── config/             # Django settings
│   └── templates/          # Email templates
├── frontend/
│   └── src/
│       ├── lib/            # API client, auth
│       ├── layouts/        # Public, Dashboard
│       ├── components/     # Reusable UI
│       └── pages/          # Developer & Company
├── nginx/                  # Production nginx
├── .github/workflows/      # CI/CD
├── docker-compose.yml      # Development
└── docker-compose.prod.yml # Production
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `POST /api/v1/auth/register/` | User registration |
| `POST /api/v1/auth/login/` | JWT login |
| `GET /api/v1/github/auth/` | Start GitHub OAuth |
| `GET /api/v1/developers/me/` | Current developer profile |
| `POST /api/v1/developers/reanalyze/` | Trigger profile analysis |
| `GET /api/v1/jobs/` | List active jobs |
| `GET /api/v1/matches/developer/` | Developer's job matches |

## Configuration

### Required Environment Variables

```bash
SECRET_KEY=your-django-secret-key
DATABASE_URL=postgres://user:pass@host:5432/db
REDIS_URL=redis://localhost:6379/0
GITHUB_CLIENT_ID=your-github-oauth-client-id
GITHUB_CLIENT_SECRET=your-github-oauth-secret
ENCRYPTION_KEY=32-byte-encryption-key
```

### Optional
```bash
OPENAI_API_KEY=sk-...  # For AI features
SENTRY_DSN=...         # Error tracking
AWS_*=...              # S3 media storage
EMAIL_*=...            # SMTP settings
```

## Production Deployment

```bash
# Copy production env template
cp .env.prod.example .env.prod

# Build and start services
docker-compose -f docker-compose.prod.yml up -d

# Run migrations
docker-compose -f docker-compose.prod.yml exec web python manage.py migrate

# Collect static files
docker-compose -f docker-compose.prod.yml exec web python manage.py collectstatic
```

## Testing

```bash
# Backend tests
cd backend
pytest --cov=apps

# Frontend type check
cd frontend
npm run typecheck
```

## License

MIT License - see LICENSE file for details.
