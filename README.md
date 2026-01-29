# MW-Metrics - Binary Analysis Lab

A containerized web laboratory for binary file analysis with metrics calculation (entropy, byte statistics, compressibility, PE structure).

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose

### Development

```bash
# Clone and navigate
cd mw-metrics

# Copy environment file
cp .env.example .env

# Start all services
cd docker
docker compose up -d

# Access
# - Frontend: http://localhost:3000
# - API: http://localhost:8000
# - API Docs: http://localhost:8000/docs
```

Default admin credentials:
- Email: `admin@mw-metrics.local`
- Password: `admin123`

### Running Tests

```bash
# Backend tests (from backend directory)
cd backend
pip install -e ".[dev]"
pytest tests/ -v
```

## 📁 Project Structure

```
mw-metrics/
├── backend/           # FastAPI Python backend
│   ├── app/
│   │   ├── auth/      # JWT authentication
│   │   ├── samples/   # File upload & storage
│   │   ├── analyses/  # Metrics pipeline & worker
│   │   ├── compare/   # Analysis comparison
│   │   └── audit/     # Action logging
│   └── tests/
├── frontend/          # React + Tailwind SPA
│   └── src/
│       ├── pages/     # Login, Overview, Upload, History, etc.
│       ├── components/
│       └── api/
└── docker/
    ├── docker-compose.yml      # Development
    └── docker-compose.prod.yml # Production (Traefik)
```

## 🔧 Features

### Metrics Pipeline
- **Entropy**: Block-based Shannon entropy with threshold detection
- **Byte Statistics**: Histogram, chi-square, IoC, printable ratio
- **Compressibility**: zlib compression ratio
- **PE Structure**: Section analysis, imports, overlay detection

### Frontend
- 🌙 Dark/Light mode with system preference detection
- 📊 Interactive charts (Recharts)
- 📤 Drag & drop upload with progress
- 📈 KPI dashboard with real-time stats
- ⚖️ Multi-file comparison with entropy overlay

### Security
- JWT authentication with Argon2id password hashing
- Role-based access control (Admin, Researcher, Viewer)
- Audit logging for all actions
- SHA-256 file deduplication

## 🚢 Production Deployment

```bash
# Configure environment
cp .env.example .env
# Edit .env with production values

# Deploy with Traefik
cd docker
docker compose -f docker-compose.prod.yml up -d
```

Required environment variables for production:
- `POSTGRES_PASSWORD` - Strong database password
- `JWT_SECRET_KEY` - Random 64+ character string
- `ADMIN_PASSWORD` - Admin user password
- `DOMAIN` - Your domain (e.g., mw-metrics.example.com)

## 📖 API Documentation

When running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## 📄 License

MIT
