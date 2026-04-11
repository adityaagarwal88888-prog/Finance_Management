import io
import re
import pdfplumber
import pandas as pd
from datetime import datetime

# =====================================================
# CATEGORY KEYWORDS (EXTENSIVE)
# =====================================================
CATEGORY_KEYWORDS = {
    "Food": [
        "zomato","swiggy","mcdonald","kfc","burger","pizza","domino",
        "restaurant","cafe","hotel","canteen","biryani","meal"
    ],
    "Fuel": [
        "petrol","diesel","fuel","indianoil","bharatpetroleum","bpcl",
        "hpcl","shell","petroleum","fuel station"
    ],
    "Bills": [
        "airtel","jio","vodafone","vi","bsnl","electricity","water",
        "gas","bill","broadband","wifi","recharge","dth"
    ],
    "Shopping": [
        "amazon","flipkart","myntra","ajio","nykaa","mall","shop","store"
    ],
    "Medicines": [
        "medical","medicine","pharmacy","chemist","apollo","1mg",
        "hospital","clinic","doctor"
    ],
    "Travel": [
        "uber","ola","irctc","indigo","airindia","spicejet",
        "bus","train","flight","taxi"
    ],
    "Investment": [
        "sip","mutual","mf","etf","rd","fd","nps","groww",
        "zerodha","upstox","demat"
    ],
    "Salary": [
        "salary","payroll","credited by employer"
    ],
    "Entertainment": [
        "netflix","prime video","spotify","hotstar","disney",
        "movie","theatre","concert"
    ],
}

# =====================================================
# REGEX
# =====================================================
DATE_RE = re.compile(r"\b\d{2}/\d{2}/\d{2,4}\b")
AMOUNT_RE = re.compile(r"\d{1,3}(?:,\d{3})*(?:\.\d{2})")

IFSC_RE = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")
PIN_RE = re.compile(r"\b\d{6}\b")
ONLY_NUM_RE = re.compile(r"^[\d\s]+$")
SUMMARY_RE = re.compile(r"statement summary|opening balance|closing balance|dr count|cr count", re.I)

IGNORE_WORDS = [
    "page no","branch","address","gstin","balance","limit"
]

# =====================================================
# HELPERS
# =====================================================
def parse_date(s):
    try:
        return datetime.strptime(s, "%d/%m/%y").date()
    except:
        return None

def clean_amount(a):
    return float(a.replace(",", ""))

def clean_text(t):
    t = re.sub(r"\s+", " ", t)
    return t.strip()

def is_noise(line):
    l = line.lower()
    return (
        SUMMARY_RE.search(l)
        or any(w in l for w in IGNORE_WORDS)
        or IFSC_RE.search(line)
        or PIN_RE.search(line)
        or ONLY_NUM_RE.match(line)
        or len(l) < 10
    )

# =====================================================
# CREDIT / DEBIT (STABLE VERSION)
# =====================================================
def detect_type(desc, amounts=None):
    d = desc.lower()

    # 🔒 EMI is ALWAYS debit
    if "emi" in d or "installment" in d or "loan" in d:
        return "debit"

    # 🔒 ATM & CASH are ALWAYS debit
    if any(k in d for k in ["atm", "cash withdrawal", "cash withdraw"]):
        return "debit"

    # 🔒 Salary / refund / interest are credit
    if any(k in d for k in [
        "salary", "credited", "credit", "refund",
        "reversal", "cashback", "interest"
    ]):
        return "credit"

    # 🔒 UPI logic (simple + stable)
    if "upi" in d:
        if any(k in d for k in ["refund", "reversal", "cashback"]):
            return "credit"
        return "debit"

    # 🔒 Column-based fallback (PDF tables)
    if amounts and len(amounts) >= 2:
        # Common Indian format: withdrawal | deposit | balance
        withdrawal, deposit = amounts[0], amounts[1]
        if deposit > 0 and withdrawal == 0:
            return "credit"
        return "debit"

    # Safe default
    return "debit"

    



# =====================================================
# CATEGORY DETECTION
# =====================================================
def detect_category(desc):
    d = desc.lower()

    for cat, keys in CATEGORY_KEYWORDS.items():
        if any(k in d for k in keys):
            return cat

    if "upi" in d:
        return "UPI"

    return "Others"

# =====================================================
# PDF PARSER (STABLE)
# =====================================================
def parse_pdf_bytes(file_bytes):
    txns = []
    current_date = None

    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue

            for line in text.split("\n"):
                line = line.strip()
                if not line or is_noise(line):
                    continue

                date_match = DATE_RE.search(line)
                if date_match:
                    current_date = parse_date(date_match.group())

                if not current_date:
                    continue

                amounts = AMOUNT_RE.findall(line)
                if len(amounts) < 2:
                    continue

                nums = [clean_amount(a) for a in amounts]

                # transaction amount = withdrawal OR deposit
                txn_amount = nums[-2] if nums[-2] > 0 else nums[-3]

                desc = clean_text(
                    AMOUNT_RE.sub("", DATE_RE.sub("", line))
                )

                # kill "66 9" like garbage
                if desc.isdigit() or len(desc) < 5:
                    continue

                txn_type = detect_type(desc, nums)
                category = detect_category(desc)

                txns.append({
                    "tx_date": str(current_date),
                    "description": desc,
                    "amount": txn_amount,
                    "type": txn_type,
                    "category": category
                })

    if not txns:
        raise ValueError("No transactions detected")

    return txns

# =====================================================
# CSV PARSER (SAFE)
# =====================================================
def parse_csv_bytes(file_bytes):
    df = pd.read_csv(io.BytesIO(file_bytes), dtype=str)
    df.columns = [c.lower() for c in df.columns]

    txns = []
    for _, row in df.iterrows():
        date = parse_date(row.get("date",""))
        if not date:
            continue

        desc = row.get("description","")
        debit = row.get("debit")
        credit = row.get("credit")

        if credit and credit.strip():
            amount = float(credit)
            txn_type = "credit"
        else:
            amount = float(debit)
            txn_type = "debit"

        txns.append({
            "tx_date": str(date),
            "description": desc,
            "amount": amount,
            "type": txn_type,
            "category": detect_category(desc)
        })

    return txns
