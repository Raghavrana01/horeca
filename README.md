# VIF Marketplace

B2B2C marketplace connecting farmers → VIF cold storage (hub) → retailers → end
customers, on a hub-and-spoke model. Full business context in `docs/BRIEF.md`;
build conventions and confirmed decisions in `CLAUDE.md`.

This is the MVP slice: Phase 1 (farmer → hub procurement) and Phase 2 (hub →
retailer ordering) working end-to-end against real inventory, plus an admin
dashboard. Phase 3 (B2C direct) and the commission-split engine are
deliberately not built yet — see `CLAUDE.md` for why.

## Setup

```bash
uv sync

# Postgres — either docker-compose or a local cluster:
docker compose up -d db
# or: pg_ctlcluster 16 main start && createuser vif -P && createdb vif_marketplace -O vif

cd backend
uv run alembic upgrade head
```

## Run

```bash
# API
cd backend && uv run uvicorn app.main:app --reload
# → http://localhost:8000/docs

# Admin dashboard
uv run streamlit run admin/dashboard.py
```

## Test

```bash
# needs a vif_marketplace_test database (see backend/tests/conftest.py)
uv run pytest backend/tests -v
```

## API walkthrough (Phase 1 → Phase 2)

1. `POST /hubs`, `POST /zones`, `POST /skus`, `POST /farmers`, `POST /retailers`
2. `POST /price-sheets` — sets procurement/storage/transport/margin, derives `mrp` and `retailer_price`
3. `POST /orders/procurement` — farmer offer recorded as `pending`
4. `POST /orders/procurement/{id}/confirm-intake` — quality-graded intake, credits hub inventory
5. `POST /orders/retailer` — retailer buys against live stock at `retailer_price`, debits inventory FIFO across batches
6. `GET /inventory/stock?hub_id=&sku_id=` — current stock
