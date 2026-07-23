# VIF Marketplace — Claude Code Project Brief

Paste this whole file into Claude Code as `CLAUDE.md` in your repo root, or paste it as your first message in a new session. It gives full business context so Claude Code plans architecture correctly instead of guessing.

---

## 1. Vision

A B2B2C marketplace for fruits and vegetables connecting **farmers → VIF cold storage (the hub) → retailers (vegetable retailers + HORECA) → end customers**, operating on a **hub-and-spoke** distribution model across **North India**, starting with a single hub and a small number of zones before expanding.

VIF's cold storage facility is the hub. All produce flows through it. Farmers sell into it (B2B), retailers buy from it (B2B), and in select cases VIF sells directly to end customers (B2C) — but every B2C customer is mapped to a retailer, so retailers are compensated even on sales they didn't personally fulfill. **The retailer must experience VIF as infrastructure that grows their business, not as a competitor undercutting them.** This principle should be visible in the product, not just the pricing — retailers get visibility into their mapped customers' orders, get paid on B2C sales in their territory, and are given tools (inventory access, credit terms, demand data) that a middleman never gave them.

## 2. Actors & Roles

| Actor | Description |
|---|---|
| **Farmer** | Sells produce into the nearest VIF hub. Assigned to a procurement zone. |
| **VIF (Hub / Cold Storage)** | Central node. Procures from farmers, stores, sets pricing, fulfills to retailers and directly to mapped B2C customers. |
| **Retailer** | Two sub-types: vegetable retailer and HORECA (restaurant/hotel/catering buyer). Buys from VIF (Phase 2), resells to their own customers, and has customers mapped to them for B2C revenue share. |
| **End Customer** | Individual/household buyer. Always mapped to exactly one retailer, even when ordering directly from VIF (Phase 3). |
| **Admin/Ops (VIF internal)** | Manages hub inventory, zone definitions, pricing rules, approves farmer/retailer onboarding, views dashboards. |

## 3. Geographic Model — Hub & Spoke

- Each **VIF hub** (cold storage facility) serves a defined geographic radius, split into:
  - **Procurement zones**: clusters of farmers within a transport-viable radius of the hub (inbound leg).
  - **Distribution zones**: clusters of retailers/customers within a transport-viable radius of the hub (outbound leg).
- Zone boundaries should be **configurable, not hardcoded** — set by max viable transport distance/cost, not fixed administrative boundaries (a district can span two zones if a river or highway changes transport economics).
- V1 geographic scope: **North India**, but the schema should support multi-hub from day one even if V1 only deploys one hub — retrofitting multi-hub later is expensive; scoping for it now (via a `hub_id` foreign key everywhere) is cheap.
- Every farmer, retailer, and customer record carries a `zone_id`, and every zone carries a `hub_id`.

## 4. Pricing Model

Three distinct prices per SKU per zone, as specified:

- **Procurement Price** — what VIF pays the farmer (Phase 1 leg).
- **Transport Price** — cost of moving goods (varies by leg: farmer→hub, hub→retailer, hub→customer — these may differ and should be tracked separately even though they share a name).
- **Customer Price (MRP)** — ceiling price shown to end customers.
- **Storage Price** — cost of holding inventory at the hub (implied, not explicitly named as a "price" in your spec but required for the MRP formula).

**Formula as specified:** `MRP = Procurement Price + Storage Price + Transportation Price`

**⚠️ Flagged assumption — needs your confirmation before build:** This formula is a *cost price*, not a price with margin built in. Two things are still undefined and will materially change the platform's economics:

1. **Where does VIF's own margin live?** Either (a) it's embedded inside "Storage Price" as a loaded cost-plus-margin line item, or (b) there should be an explicit separate `vif_margin` field. Recommend **(b)** — keep costs and margin as separate line items so you can report true cost vs. profit, and so margin % is a lever you can tune per zone/SKU without lying about your storage cost.
2. **What price does the retailer actually pay in Phase 2?** Two models are possible:
   - **Model A (cost-pass-through):** Retailer pays `Procurement + Storage + Transport(hub→retailer)` — i.e., VIF's cost price, no VIF margin — and the retailer sets their own resale price freely, keeping 100% of their markup.
   - **Model B (MRP-minus-margin):** Retailer pays `MRP − Retailer Margin %`, where Retailer Margin % is a configured trade discount, and the retailer is expected (not forced) to resell near MRP.

   **This spec proceeds on Model B as the default assumption**, because it's the only one that makes "margin split into two" in Phase 3 mathematically well-defined (see Section 6). If you actually intend Model A, say so before Claude Code builds the pricing engine — it's a one-paragraph fix now, a schema migration later.

All four price fields (`procurement_price`, `storage_price`, `transport_price`, `mrp`) should be stored per `(sku_id, zone_id, effective_date)` so pricing can change over time and by region without overwriting history — you'll want this for margin analysis later even if you don't need it on day one.

## 5. Goods Flow — Three Phases

1. **Phase 1 (B2B):** Farmer → VIF Cold Storage. Farmer lists/offers produce; VIF (or an ops user) accepts at the procurement price; inventory is credited to the hub upon quality-graded intake.
2. **Phase 2 (B2B):** VIF Cold Storage → Retailer. Retailer places an order against hub inventory at the Phase 2 retailer price (see Section 4); inventory is debited from the hub, order enters fulfillment/dispatch.
3. **Phase 3 (B2C, direct):** VIF Cold Storage → End Customer, bypassing the retailer physically, but not commercially — every B2C order is attributed to the customer's mapped retailer for margin-split purposes (Section 6).

Each phase should be its own order type in the data model (`order_type: B2B_PROCUREMENT | B2B_RETAILER | B2C_DIRECT`) sharing a common inventory ledger, so hub stock is always consistent regardless of which phase moved it.

## 6. Retailer–Customer Mapping & Margin Split

- Every end customer has exactly one `mapped_retailer_id` (assignment logic — by geography, by retailer referral/signup code, or both — is a decision you'll need to make; geography-first with retailer-referral override is a reasonable default).
- **When a Phase 3 (B2C direct) order is placed by a mapped customer:** the retailer's Phase-2 margin (`MRP − Retailer Price`, under Model B above) is **split in two** between VIF and the mapped retailer, rather than the retailer receiving nothing. Default split ratio should be a **configurable percentage** (e.g., 50/50 to start), not hardcoded, since you'll want to tune it once you see real numbers.
- This split should be visible to the retailer as a **payout/commission**, ideally with its own ledger entry and dashboard line — "customers in your territory generated ₹X in direct orders, your share: ₹Y" — because the *visibility* of this fairness is what makes retailers trust VIF as an enabler rather than a competitor. Don't just pay it silently; show it.
- Retailers should also get read access to demand signals from their mapped customers (what's being ordered, how often) — this is a genuine value-add a traditional mandi middleman never gave them, and it's worth building even in a minimal form in V1.

## 7. Core Modules

**MVP (build first, single hub, 2–3 zones):**
- Farmer onboarding + produce listing + procurement order flow (Phase 1)
- Hub inventory ledger (stock in/out, batch tracking, basic spoilage/expiry flag)
- Zone management (admin-configurable procurement + distribution zones)
- Pricing engine: 4-field price sheet per SKU/zone with effective dates
- Retailer onboarding + catalog browsing + ordering (Phase 2)
- Admin/ops dashboard: inventory levels, pending orders, basic P&L per zone

**Phase 2 build (after MVP is validated with real transactions):**
- Customer-facing ordering (Phase 3, B2C direct)
- Retailer–customer mapping + margin-split commission engine + retailer payout ledger
- Retailer dashboard (their orders, their mapped customers' direct orders, their commission)
- WhatsApp-first ordering for farmers/retailers who won't use an app (matches how HORECA and mandi-adjacent buyers actually operate)
- Logistics/route planning for hub→spoke dispatch

**Explicitly deferred (do not build in V1 — resist the urge):**
- Multi-hub orchestration (schema should support it; UI/ops tooling for it can wait)
- Dynamic/algorithmic pricing (start with manually-set price sheets, automate later once you have data)
- Farmer/retailer mobile apps (web + WhatsApp is enough to validate)

## 8. Data Model Sketch (starting point, not final)

```
Hub(id, name, location, capacity)
Zone(id, hub_id, name, type[procurement|distribution], boundary_data)
Farmer(id, name, phone, zone_id)
Retailer(id, name, type[vegetable|horeca], zone_id, hub_id, credit_terms)
Customer(id, name, phone, zone_id, mapped_retailer_id)
SKU(id, produce_type, unit, grade)
PriceSheet(id, sku_id, zone_id, procurement_price, storage_price,
           transport_price, vif_margin, mrp, retailer_price,
           effective_from, effective_to)
InventoryLedger(id, hub_id, sku_id, batch_id, qty, txn_type[in|out],
                order_id, timestamp)
Order(id, order_type[B2B_PROCUREMENT|B2B_RETAILER|B2C_DIRECT],
      buyer_id, seller_id, hub_id, status, created_at)
OrderLine(id, order_id, sku_id, qty, unit_price)
CommissionLedger(id, order_id, retailer_id, amount, split_ratio, status)
```

## 9. Tech Stack Recommendation

Given this needs to move from prototype to something your dad's team and real farmers/retailers actually use:

- **Backend:** Python + FastAPI (typed, fast to build, easy for Claude Code to scaffold cleanly)
- **Database:** PostgreSQL (you're outgrowing SQLite the moment you have concurrent orders across three actor types)
- **Admin/ops dashboard:** Streamlit for V1 (you already know it — fastest path to something your dad can use this week), migrate to a proper React frontend once the business logic is proven
- **Retailer/customer-facing ordering:** WhatsApp Business API + n8n for V1 (you already have this stack running for outreach automation — reuse it), formal web app later
- **Auth:** Use an established SDK (Clerk, Supabase Auth, or similar) — don't roll your own, per your own rule
- **Payments (when you get there):** Razorpay or similar SDK, not custom

## 10. Build Order (avoid overbuilding — ship the smallest real loop first)

1. Hub + Zone + Farmer + Procurement order (Phase 1) — get one real farmer transaction working end-to-end
2. Retailer + Phase 2 ordering against live inventory — get one real retailer transaction working
3. Admin dashboard showing inventory + both order types
4. Only then: Customer mapping, Phase 3 B2C, and the commission-split engine

Resist building the margin-split engine before Phase 1 and 2 are moving real inventory — it's the most complex piece and the least urgent for validating whether farmers and retailers will actually transact through this at all.

## 11. Open Questions to Resolve Before or During Build

- Confirm: Model A vs Model B for Phase 2 retailer pricing (Section 4)
- Confirm: default commission split ratio for Phase 3 (Section 6)
- Customer-to-retailer mapping logic: geography-only, retailer-referral-only, or hybrid?
- Does "storage price" vary by how long goods sit in the hub (time-based) or is it a flat per-unit cost regardless of dwell time? This affects spoilage economics significantly for perishables.
