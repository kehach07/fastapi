from fastapi import FastAPI
from pydantic import BaseModel
import re
from datetime import datetime

app = FastAPI()


class InvoiceRequest(BaseModel):
    text: str


class InvoiceResponse(BaseModel):
    vendor: str
    amount: float
    currency: str
    date: str


@app.post("/extract", response_model=InvoiceResponse)
def extract(req: InvoiceRequest):
    text = req.text.strip()

    if not text:
        return InvoiceResponse(
            vendor="",
            amount=0.0,
            currency="USD",
            date="1970-01-01"
        )

    # ---------------- Currency ----------------
    currency_match = re.search(r"\b(USD|EUR|GBP|INR|JPY|AUD|CAD)\b", text, re.I)
    currency = currency_match.group(1).upper() if currency_match else "USD"

    # ---------------- Amount ----------------
    amount = 0.0

    patterns = [
        r"total\s*(?:due|amount)?[:\s]*[$€£]?\s*([0-9]+(?:\.[0-9]{1,2})?)",
        r"amount\s*(?:due)?[:\s]*[$€£]?\s*([0-9]+(?:\.[0-9]{1,2})?)",
        r"[$€£]\s*([0-9]+(?:\.[0-9]{1,2})?)",
        r"\b([0-9]+(?:\.[0-9]{1,2})?)\b",
    ]

    for p in patterns:
        m = re.search(p, text, re.I)
        if m:
            amount = float(m.group(1))
            break

    # ---------------- Date ----------------
    date = "1970-01-01"

    m = re.search(r"(20\d{2}-\d{2}-\d{2})", text)
    if m:
        date = m.group(1)
    else:
        m = re.search(r"(\d{2}/\d{2}/20\d{2})", text)
        if m:
            date = datetime.strptime(m.group(1), "%d/%m/%Y").strftime("%Y-%m-%d")

    # ---------------- Vendor ----------------
    vendor = ""

    vendor_patterns = [
        r"Vendor[:\s]+(.+)",
        r"From[:\s]+(.+)",
        r"Supplier[:\s]+(.+)",
        r"Bill From[:\s]+(.+)",
        r"Invoice From[:\s]+(.+)",
    ]

    for p in vendor_patterns:
        m = re.search(p, text, re.I)
        if m:
            vendor = m.group(1).split("\n")[0].strip()
            break

    if vendor == "":
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if lines:
            vendor = lines[0]

    return InvoiceResponse(
        vendor=vendor,
        amount=amount,
        currency=currency,
        date=date,
    )


@app.get("/")
def root():
    return {"status": "running"}