"""VIF Marketplace — ops dashboard. Reads straight off the backend's SQLAlchemy models.

Run with: uv run streamlit run admin/dashboard.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

import pandas as pd
import streamlit as st
from sqlalchemy import func, select

from app.database import SessionLocal
from app.models.farmer import Farmer
from app.models.hub import Hub
from app.models.inventory import InventoryLedger, TxnType
from app.models.order import Order, OrderLine, OrderStatus, OrderType
from app.models.retailer import Retailer
from app.models.sku import SKU
from app.models.zone import Zone

st.set_page_config(page_title="VIF Marketplace — Ops Dashboard", layout="wide")
st.title("VIF Marketplace — Ops Dashboard")

db = SessionLocal()

# ---- Inventory levels ----
st.header("Inventory levels")

stock_stmt = (
    select(
        Hub.name.label("hub"),
        SKU.produce_type.label("produce"),
        SKU.unit.label("unit"),
        (
            func.coalesce(func.sum(InventoryLedger.qty).filter(InventoryLedger.txn_type == TxnType.IN), 0)
            - func.coalesce(func.sum(InventoryLedger.qty).filter(InventoryLedger.txn_type == TxnType.OUT), 0)
        ).label("qty_available"),
    )
    .join(Hub, Hub.id == InventoryLedger.hub_id)
    .join(SKU, SKU.id == InventoryLedger.sku_id)
    .group_by(Hub.name, SKU.produce_type, SKU.unit)
    .having(
        (
            func.coalesce(func.sum(InventoryLedger.qty).filter(InventoryLedger.txn_type == TxnType.IN), 0)
            - func.coalesce(func.sum(InventoryLedger.qty).filter(InventoryLedger.txn_type == TxnType.OUT), 0)
        )
        > 0
    )
)
stock_rows = db.execute(stock_stmt).all()
if stock_rows:
    st.dataframe(pd.DataFrame(stock_rows, columns=["Hub", "Produce", "Unit", "Qty available"]), width="stretch")
else:
    st.info("No inventory yet.")

# ---- Pending orders ----
st.header("Open orders")

open_statuses = [OrderStatus.PENDING, OrderStatus.CONFIRMED]
orders_stmt = select(Order).where(Order.status.in_(open_statuses)).order_by(Order.created_at.desc())
orders = db.execute(orders_stmt).scalars().all()

col1, col2 = st.columns(2)
with col1:
    st.subheader("Phase 1 — Procurement (awaiting intake)")
    procurement = [o for o in orders if o.order_type == OrderType.B2B_PROCUREMENT]
    if procurement:
        st.dataframe(
            pd.DataFrame(
                [{"Order ID": o.id, "Hub ID": o.hub_id, "Farmer ID": o.farmer_id, "Status": o.status, "Created": o.created_at} for o in procurement]
            ),
            width="stretch",
        )
    else:
        st.info("None pending.")

with col2:
    st.subheader("Phase 2 — Retailer orders (in fulfillment)")
    retailer_orders = [o for o in orders if o.order_type == OrderType.B2B_RETAILER]
    if retailer_orders:
        st.dataframe(
            pd.DataFrame(
                [{"Order ID": o.id, "Hub ID": o.hub_id, "Retailer ID": o.retailer_id, "Status": o.status, "Created": o.created_at} for o in retailer_orders]
            ),
            width="stretch",
        )
    else:
        st.info("None open.")

# ---- Basic P&L per zone ----
st.header("Basic P&L per zone")

revenue_stmt = (
    select(Zone.name.label("zone"), func.sum(OrderLine.qty * OrderLine.unit_price).label("revenue"))
    .join(Order, Order.id == OrderLine.order_id)
    .join(Retailer, Retailer.id == Order.retailer_id)
    .join(Zone, Zone.id == Retailer.zone_id)
    .where(Order.order_type == OrderType.B2B_RETAILER)
    .group_by(Zone.name)
)
revenue_by_zone = {row.zone: row.revenue for row in db.execute(revenue_stmt).all()}

cost_stmt = (
    select(Zone.name.label("zone"), func.sum(OrderLine.qty * OrderLine.unit_price).label("cost"))
    .join(Order, Order.id == OrderLine.order_id)
    .join(Farmer, Farmer.id == Order.farmer_id)
    .join(Zone, Zone.id == Farmer.zone_id)
    .where(Order.order_type == OrderType.B2B_PROCUREMENT, Order.status == OrderStatus.FULFILLED)
    .group_by(Zone.name)
)
cost_by_zone = {row.zone: row.cost for row in db.execute(cost_stmt).all()}

zones = sorted(set(revenue_by_zone) | set(cost_by_zone))
if zones:
    pnl_df = pd.DataFrame(
        [
            {
                "Zone": z,
                "Procurement cost": cost_by_zone.get(z, 0),
                "Retailer revenue": revenue_by_zone.get(z, 0),
                "Gross margin": revenue_by_zone.get(z, 0) - cost_by_zone.get(z, 0),
            }
            for z in zones
        ]
    )
    st.dataframe(pnl_df, width="stretch")
    st.caption(
        "Procurement cost is a farmer's zone, retailer revenue is a retailer's zone — "
        "they're not the same zone unless procurement and distribution zones happen to coincide."
    )
else:
    st.info("No fulfilled orders yet.")

db.close()
