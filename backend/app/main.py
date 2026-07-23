from fastapi import FastAPI

from app.routers import farmers, hubs, inventory, orders, pricing, retailers, skus, zones

app = FastAPI(title="VIF Marketplace API")

app.include_router(hubs.router)
app.include_router(zones.router)
app.include_router(farmers.router)
app.include_router(retailers.router)
app.include_router(skus.router)
app.include_router(pricing.router)
app.include_router(inventory.router)
app.include_router(orders.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
