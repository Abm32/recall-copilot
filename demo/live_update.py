

@app.get("/lots/{lot_id}/replacement")
def find_replacement_lot(lot_id: str):
    """For a recalled lot, find an active lot of the same drug that can replace it, with current stock."""
    if lot_id not in LOTS:
        raise HTTPException(404, f"unknown lot {lot_id}")
    sku = LOTS[lot_id]["sku"]
    ok = [l for l in LOTS.values() if l["sku"] == sku and l["status"] == "active"]
    needed = sum(x["qty"] for x in DISPENSES if x["lot_id"] == lot_id)
    return {"recalled_lot": lot_id, "sku": sku, "units_to_replace": needed,
            "replacement_lots": ok, "stock_on_hand": DRUGS[sku]["stock"],
            "enough_stock": DRUGS[sku]["stock"] >= needed}
