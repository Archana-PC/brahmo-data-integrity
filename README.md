# BRAHMO Data Integrity

Append-only knowledge graph with database-level immutability for Supra Multi-Specialty Hospital.

## Quick Start

### Prerequisites
- Python 3.11+, Node.js 18+
- Free Supabase account

### 1. Supabase Setup
1. Create project at [supabase.com](https://supabase.com)
2. Run SQL files in order in SQL Editor:
   - `supabase/schema.sql` — creates tables
   - `supabase/seed.sql` — loads 21 nodes, 5 users, edges
   - `supabase/revoke.sql` — applies database-level protection
   - `supabase/verify.sql` — confirms REVOKE works

### 2. Backend
```bash
cp .env.example .env
# Fill in your Supabase credentials in .env
pip install -r requirements.txt
cd backend && uvicorn main:app --reload --port 8000
```

### 3. Frontend
```bash
cd frontend && npm install && npm run dev
```

Open http://localhost:5173

## Architecture
See [docs/architecture.md](docs/architecture.md) for details on REVOKE, SUPERSEDE, audit trail, and rollback strategy.

## Key Features
- **REVOKE Enforcement** — UPDATE/DELETE blocked at PostgreSQL level
- **SUPERSEDE Pattern** — "Edit" = INSERT new + mark old + audit with full snapshots
- **Legal Hold** — Freeze nodes for medico-legal cases
- **Cascade Invalidation** — Bounded DERIVED_FROM walk (max_depth=3)
- **Point-in-Time Reconstruction** — Exact content at any historical timestamp
- **Compliance Export** — Anonymized CSV with date range filter
