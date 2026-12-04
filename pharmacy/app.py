"""Pharmacy service: drug stock, lots, recalls and dispense records.

A deliberately small stand-in for a hospital pharmacy system. Patients are
identified by MRN, the same id the clinic system uses.
"""
from datetime import date, timedelta

from fastapi import FastAPI, HTTPException

app = FastAPI(title="Pharmacy Service", version="1.0")

T = date.today()
d = lambda n: (T + timedelta(days=n)).isoformat()

DRUGS = {
    "MET500": {"sku": "MET500", "name": "Metformin 500 mg ER", "class": "biguanide", "stock": 140, "reorder_level": 200},
    "ATV20": {"sku": "ATV20", "name": "Atorvastatin 20 mg", "class": "statin", "stock": 820, "reorder_level": 300},
    "LSN10": {"sku": "LSN10", "name": "Losartan 50 mg", "class": "ARB", "stock": 95, "reorder_level": 150},
    "AML5": {"sku": "AML5", "name": "Amlodipine 5 mg", "class": "calcium channel blocker", "stock": 610, "reorder_level": 250},
    "LEV500": {"sku": "LEV500", "name": "Levetiracetam 500 mg", "class": "antiepileptic", "stock": 60, "reorder_level": 80},
    "SIT100": {"sku": "SIT100", "name": "Sitagliptin 100 mg", "class": "DPP-4 inhibitor", "stock": 300, "reorder_level": 100},
}

LOTS = {
    "ML-2207": {"lot_id": "ML-2207", "sku": "MET500", "expiry": d(220), "status": "recalled"},
    "ML-2311": {"lot_id": "ML-2311", "sku": "MET500", "expiry": d(400), "status": "active"},
    "LS-0912": {"lot_id": "LS-0912", "sku": "LSN10", "expiry": d(180), "status": "recalled"},
    "LS-1104": {"lot_id": "LS-1104", "sku": "LSN10", "expiry": d(500), "status": "active"},
    "AT-5521": {"lot_id": "AT-5521", "sku": "ATV20", "expiry": d(300), "status": "active"},
    "AM-3310": {"lot_id": "AM-3310", "sku": "AML5", "expiry": d(260), "status": "active"},
    "LV-7781": {"lot_id": "LV-7781", "sku": "LEV500", "expiry": d(90), "status": "active"},
    "SG-4410": {"lot_id": "SG-4410", "sku": "SIT100", "expiry": d(330), "status": "active"},
}

RECALLS = [
    {"recall_id": "RC-118", "lot_id": "ML-2207", "sku": "MET500", "recall_class": "II",
     "reason": "NDMA impurity above acceptable daily intake", "issued": d(-2)},
    {"recall_id": "RC-121", "lot_id": "LS-0912", "sku": "LSN10", "recall_class": "II",
     "reason": "Nitrosamine (NMBA) impurity detected", "issued": d(-1)},
]

DISPENSES = [
    {"dispense_id": "DS-01", "mrn": "MRN-1001", "sku": "MET500", "lot_id": "ML-2207", "qty": 60, "date": d(-20)},
    {"dispense_id": "DS-02", "mrn": "MRN-1002", "sku": "MET500", "lot_id": "ML-2207", "qty": 90, "date": d(-15)},
    {"dispense_id": "DS-03", "mrn": "MRN-1003", "sku": "MET500", "lot_id": "ML-2207", "qty": 60, "date": d(-11)},
    {"dispense_id": "DS-04", "mrn": "MRN-1004", "sku": "MET500", "lot_id": "ML-2311", "qty": 60, "date": d(-5)},
    {"dispense_id": "DS-05", "mrn": "MRN-1005", "sku": "MET500", "lot_id": "ML-2207", "qty": 30, "date": d(-8)},
    {"dispense_id": "DS-06", "mrn": "MRN-1006", "sku": "LSN10", "lot_id": "LS-0912", "qty": 30, "date": d(-9)},
    {"dispense_id": "DS-07", "mrn": "MRN-1002", "sku": "LSN10", "lot_id": "LS-0912", "qty": 30, "date": d(-15)},
    {"dispense_id": "DS-08", "mrn": "MRN-1007", "sku": "LSN10", "lot_id": "LS-1104", "qty": 30, "date": d(-3)},
    {"dispense_id": "DS-09", "mrn": "MRN-1008", "sku": "ATV20", "lot_id": "AT-5521", "qty": 30, "date": d(-12)},
    {"dispense_id": "DS-10", "mrn": "MRN-1009", "sku": "LEV500", "lot_id": "LV-7781", "qty": 60, "date": d(-6)},
    {"dispense_id": "DS-11", "mrn": "MRN-1010", "sku": "AML5", "lot_id": "AM-3310", "qty": 30, "date": d(-4)},
    {"dispense_id": "DS-12", "mrn": "MRN-1003", "sku": "SIT100", "lot_id": "SG-4410", "qty": 30, "date": d(-11)},
]


@app.get("/drugs")
def list_drugs():
    """List every drug with current stock and reorder level."""
    return list(DRUGS.values())


@app.get("/drugs/low-stock")
def list_low_stock_drugs():
    """List drugs at or below their reorder level (need replenishment)."""
    return [x for x in DRUGS.values() if x["stock"] <= x["reorder_level"]]


@app.get("/drugs/{sku}")
def get_drug(sku: str):
    """Get one drug by SKU, including stock and all its lots."""
    if sku not in DRUGS:
        raise HTTPException(404, f"unknown sku {sku}")
    return {**DRUGS[sku], "lots": [l for l in LOTS.values() if l["sku"] == sku]}


@app.get("/recalls")
def list_recalls():
    """List active drug recalls: recall id, affected lot, SKU, FDA recall class and reason."""
    return RECALLS


@app.get("/lots/{lot_id}/dispenses")
def list_lot_dispenses(lot_id: str):
    """List every dispense of one lot: which patients (by MRN) received it, how much and when."""
    return [x for x in DISPENSES if x["lot_id"] == lot_id]


@app.get("/patients/{mrn}/dispenses")
def list_patient_dispenses(mrn: str):
    """List one patient's dispense history by MRN: drugs, lots and dates."""
    return [x for x in DISPENSES if x["mrn"] == mrn]


@app.post("/lots/{lot_id}/quarantine")
def quarantine_lot(lot_id: str):
    """Quarantine a lot so it can no longer be dispensed. Changes data."""
    if lot_id not in LOTS:
        raise HTTPException(404, f"unknown lot {lot_id}")
    LOTS[lot_id]["status"] = "quarantined"
    return LOTS[lot_id]
