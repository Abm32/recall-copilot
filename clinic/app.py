"""Clinic service: patients, appointments and patient outreach log.

A deliberately small stand-in for an outpatient clinic system. Patients are
identified by MRN, the same id the pharmacy system uses.
"""
from datetime import date, datetime, timedelta

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Clinic Service", version="1.0")

T = date.today()
d = lambda n: (T + timedelta(days=n)).isoformat()

PATIENTS = {
    "MRN-1001": {"mrn": "MRN-1001", "name": "Anita Menon", "phone": "+91-98450-10001", "dob": "1961-04-12", "primary_doctor": "Dr. Rao", "conditions": ["type 2 diabetes"]},
    "MRN-1002": {"mrn": "MRN-1002", "name": "Joseph Varghese", "phone": "+91-98450-10002", "dob": "1955-09-30", "primary_doctor": "Dr. Rao", "conditions": ["type 2 diabetes", "hypertension", "CKD stage 3"]},
    "MRN-1003": {"mrn": "MRN-1003", "name": "Fatima Khan", "phone": "+91-98450-10003", "dob": "1970-01-22", "primary_doctor": "Dr. Iyer", "conditions": ["type 2 diabetes"]},
    "MRN-1004": {"mrn": "MRN-1004", "name": "Rahul Nair", "phone": "+91-98450-10004", "dob": "1982-07-08", "primary_doctor": "Dr. Iyer", "conditions": ["prediabetes"]},
    "MRN-1005": {"mrn": "MRN-1005", "name": "Lakshmi Pillai", "phone": "+91-98450-10005", "dob": "1949-11-02", "primary_doctor": "Dr. Rao", "conditions": ["type 2 diabetes", "heart failure"]},
    "MRN-1006": {"mrn": "MRN-1006", "name": "Suresh Kumar", "phone": "+91-98450-10006", "dob": "1966-03-15", "primary_doctor": "Dr. Das", "conditions": ["hypertension"]},
    "MRN-1007": {"mrn": "MRN-1007", "name": "Meera Thomas", "phone": "+91-98450-10007", "dob": "1978-12-19", "primary_doctor": "Dr. Das", "conditions": ["hypertension"]},
    "MRN-1008": {"mrn": "MRN-1008", "name": "Arjun Reddy", "phone": "+91-98450-10008", "dob": "1959-06-27", "primary_doctor": "Dr. Iyer", "conditions": ["hyperlipidemia"]},
    "MRN-1009": {"mrn": "MRN-1009", "name": "Divya Shetty", "phone": "+91-98450-10009", "dob": "1994-02-03", "primary_doctor": "Dr. Das", "conditions": ["epilepsy"]},
    "MRN-1010": {"mrn": "MRN-1010", "name": "Thomas George", "phone": "+91-98450-10010", "dob": "1952-08-11", "primary_doctor": "Dr. Rao", "conditions": ["hypertension"]},
}

APPOINTMENTS = [
    {"appt_id": "AP-501", "mrn": "MRN-1001", "date": d(2), "doctor": "Dr. Rao", "reason": "diabetes follow-up"},
    {"appt_id": "AP-502", "mrn": "MRN-1002", "date": d(9), "doctor": "Dr. Rao", "reason": "renal function review"},
    {"appt_id": "AP-503", "mrn": "MRN-1005", "date": d(1), "doctor": "Dr. Rao", "reason": "heart failure check"},
    {"appt_id": "AP-504", "mrn": "MRN-1006", "date": d(4), "doctor": "Dr. Das", "reason": "BP review"},
    {"appt_id": "AP-505", "mrn": "MRN-1008", "date": d(3), "doctor": "Dr. Iyer", "reason": "lipid panel"},
    {"appt_id": "AP-506", "mrn": "MRN-1009", "date": d(20), "doctor": "Dr. Das", "reason": "seizure review"},
]

OUTREACH = [
    {"outreach_id": "OR-1", "mrn": "MRN-1003", "channel": "phone", "topic": "recall RC-118", "status": "reached",
     "note": "Told to stop lot ML-2207 and collect replacement", "at": d(-1)},
    {"outreach_id": "OR-2", "mrn": "MRN-1002", "channel": "sms", "topic": "recall RC-118", "status": "no_response",
     "note": "SMS sent, no reply", "at": d(-1)},
]


class OutreachIn(BaseModel):
    mrn: str
    channel: str
    topic: str
    note: str


@app.get("/patients")
def list_patients():
    """List all patients: MRN, name, contact phone, primary doctor and conditions."""
    return list(PATIENTS.values())


@app.get("/patients/search/{name}")
def search_patients(name: str):
    """Find patients whose name contains the given text. Returns MRN and contact details."""
    return [p for p in PATIENTS.values() if name.lower() in p["name"].lower()]


@app.get("/patients/{mrn}")
def get_patient(mrn: str):
    """Get one patient by MRN, including appointments and outreach history."""
    if mrn not in PATIENTS:
        raise HTTPException(404, f"unknown patient {mrn}")
    return {
        **PATIENTS[mrn],
        "appointments": [a for a in APPOINTMENTS if a["mrn"] == mrn],
        "outreach": [o for o in OUTREACH if o["mrn"] == mrn],
    }


@app.get("/appointments/upcoming/{days}")
def list_upcoming_appointments(days: int):
    """List appointments from today through the given number of days ahead."""
    return [a for a in APPOINTMENTS if d(0) <= a["date"] <= d(days)]


@app.get("/outreach/topic/{topic}")
def list_outreach_by_topic(topic: str):
    """List patient outreach records (calls, SMS) whose topic contains the text, such as a recall id like RC-118."""
    return [o for o in OUTREACH if topic.lower() in o["topic"].lower()]


@app.post("/outreach")
def log_outreach(body: OutreachIn):
    """Record that a patient was contacted. channel is phone, sms or in_person. Changes data."""
    if body.mrn not in PATIENTS:
        raise HTTPException(404, f"unknown patient {body.mrn}")
    rec = {"outreach_id": f"OR-{len(OUTREACH) + 1}", **body.model_dump(), "status": "logged",
           "at": datetime.now().isoformat(timespec="minutes")}
    OUTREACH.append(rec)
    return rec
