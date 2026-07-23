# VIF Marketplace — CLAUDE.md

## What this is
A B2B2C marketplace connecting farmers → VIF cold storage (the hub) → retailers
(vegetable retailers + HORECA) → end customers, on a hub-and-spoke model across
North India. Full business context: see `docs/BRIEF.md`.

## Confirmed decisions (do not re-litigate without asking)
- **Phase 2 retailer pricing: Model B.** Retailer pays `MRP − retailer_margin_pct`,
  not a cost pass-through. This is what makes the Phase 3 commission split
  well-defined later.
- **VIF margin is an explicit line item** (`vif_margin`), not folded into
  storage price. `mrp = procurement_price + storage_price + transport_price + vif_margin`.
- Schema carries `hub_id` on every zone-scoped entity so multi-hub is a
  non-event later, even though V1 runs a single hub. Do not build multi-hub
  UI/ops tooling in V1.
- **Build order** (do not build later phases before earlier ones work
  end-to-end with real data):
  1. Hub + Zone + Farmer + procurement order (Phase 1)
  2. Retailer + Phase 2 ordering against live inventory
  3. Admin dashboard (inventory + both order types)
  4. Only then: customer mapping, Phase 3 B2C, commission-split engine
- **Explicitly deferred** — do not build until MVP is validated: Phase 3 B2C
  ordering, retailer–customer mapping, commission/payout ledger, WhatsApp
  ordering, route planning, multi-hub tooling, dynamic pricing, mobile apps.

## Open questions not yet resolved
- Commission split ratio default for Phase 3 (brief suggests 50/50, configurable) — deferred, doesn't block MVP.
- Customer→retailer mapping logic (geography vs referral vs hybrid) — deferred, doesn't block MVP.
- Whether storage_price is flat per-unit or time-based on dwell time — MVP treats it as a flat per-unit rate set on the price sheet; revisit when spoilage economics are modeled.

## Tech stack
- Backend: Python 3.11 + FastAPI, SQLAlchemy 2.0, Alembic migrations
- DB: PostgreSQL
- Admin dashboard: Streamlit (V1), reads via the same SQLAlchemy models
- Package/env manager: `uv`
- Tests: pytest, one Postgres test DB (no SQLite — we rely on Postgres-specific behavior)

## Repo layout
```
backend/app/models/      SQLAlchemy models (one file per entity)
backend/app/schemas/     Pydantic request/response schemas
backend/app/routers/     FastAPI routers, one per resource
backend/app/services/    Business logic (pricing calc, inventory ledger, order flows)
backend/alembic/         Migrations
backend/tests/           pytest suite
admin/dashboard.py       Streamlit ops dashboard
docs/BRIEF.md            Full original business brief
```

## Commands
```
uv sync                                   # install deps
docker compose up -d db                   # start Postgres (or: pg_ctlcluster 16 main start)
cd backend && uv run alembic upgrade head # run migrations
cd backend && uv run uvicorn app.main:app --reload
cd backend && uv run pytest
uv run streamlit run admin/dashboard.py
```

## Conventions
- Every table that is zone-scoped carries `zone_id`; every zone carries `hub_id`.
- Money fields are `Numeric`, never `Float`.
- Price sheets are versioned by `effective_from`/`effective_to`, never overwritten.
- Inventory only ever changes through `InventoryLedger` rows — no direct stock mutation.
- Order types: `B2B_PROCUREMENT`, `B2B_RETAILER`, `B2C_DIRECT` (enum exists now; `B2C_DIRECT` unused until Phase 3).
