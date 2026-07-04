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


@app.get("/")
def root():
    return {"status": "running"}


@app.post("/extract", response_model=InvoiceResponse)
def extract(req: InvoiceRequest):

    text = req.text.strip()

    if not text:
        return InvoiceResponse(
            vendor="",
            amount=0.0,
            currency="USD",
            date="1970-01-01",
        )

    # ---------------- Vendor ----------------

    vendor = ""

    vendor_patterns = [
        r"Vendor\s*:\s*(.+)",
        r"Supplier\s*:\s*(.+)",
        r"From\s*:\s*(.+)",
        r"Bill From\s*:\s*(.+)",
        r"Invoice From\s*:\s*(.+)",
        r"Seller\s*:\s*(.+)",
    ]

    for p in vendor_patterns:
        m = re.search(p, text, re.I)
        if m:
            vendor = m.group(1).split("\n")[0].strip()
            break

    if not vendor:
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        vendor = lines[0] if lines else ""

    # ---------------- Currency ----------------

    currency = "USD"

    m = re.search(r"\b(USD|EUR|GBP|INR|JPY|AUD|CAD)\b", text, re.I)
    if m:
        currency = m.group(1).upper()

    # ---------------- Amount ----------------

    amount = 0.0

    priority_patterns = [
        r"grand\s+total.*?([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{2})?)",
        r"total\s+due.*?([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{2})?)",
        r"amount\s+due.*?([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{2})?)",
        r"balance\s+due.*?([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{2})?)",
        r"invoice\s+total.*?([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{2})?)",
        r"\btotal\b.*?([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{2})?)",
    ]

    for p in priority_patterns:
        m = re.search(p, text, re.I | re.S)
        if m:
            amount = float(m.group(1).replace(",", ""))
            break

    if amount == 0.0:
        values = re.findall(
            r"[0-9]+(?:,[0-9]{3})*(?:\.[0-9]{2})?",
            text,
        )

        if values:
            nums = [float(v.replace(",", "")) for v in values]
            amount = max(nums)

    # ---------------- Date ----------------

    date = "1970-01-01"

    m = re.search(r"(20\d{2}-\d{2}-\d{2})", text)
    if m:
        date = m.group(1)
    else:
        m = re.search(r"(\d{2}/\d{2}/20\d{2})", text)
        if m:
            date = datetime.strptime(
                m.group(1),
                "%d/%m/%Y"
            ).strftime("%Y-%m-%d")

    return InvoiceResponse(
        vendor=vendor,
        amount=amount,
        currency=currency,
        date=date,
    )