import json
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ..config import cfg
from ..rag.answers import clean, rules
from ..rag.provider import complete

Amount = Annotated[Decimal, Field(ge=0, max_digits=18, decimal_places=4)]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=5000)


class Item(Schema):
    description: str | None = None
    quantity: Amount | None = None
    unit_price: Amount | None = None
    amount: Amount | None = None


class Invoice(Schema):
    invoice_number: str | None = None
    vendor_name: str | None = None
    customer_name: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    line_items: list[Item] | None = Field(None, max_length=500)
    subtotal: Amount | None = None
    tax: Amount | None = None
    total_amount: Amount | None = None
    currency: str | None = Field(None, pattern="^[A-Z]{3}$")


class Resume(Schema):
    candidate_name: str | None = None
    email: str | None = Field(None, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone: str | None = None
    education: str | None = None
    skills: str | None = None
    experience: str | None = None
    projects: str | None = None


class Contract(Schema):
    parties: str | None = None
    contract_date: date | None = None
    expiration_date: date | None = None
    payment_terms: str | None = None
    important_clauses: str | None = None


class Generic(Schema):
    title: str | None = None
    author: str | None = None
    date_published: date | None = None
    email: str | None = None
    keywords: str | None = None


def schema(category):
    return {"Invoice": Invoice, "Resume": Resume, "Contract": Contract}.get(category, Generic)


def parse_date(value):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %B %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def extract_fields(category, text):
    source = clean(text)
    cls = schema(category)

    def find(pattern):
        match = re.search(pattern, source, re.I | re.M)
        return match.group(1).strip()[:5000] or None if match else None

    def label(names):
        return find(r"^[ \t]*(?:" + names + r")[ \t]*(?:[:#=-][ \t]*|[ \t]+)([^\n]+)")

    def amount(names):
        raw = label(names)
        if not raw:
            return None
        match = re.fullmatch(r"(?:[A-Z]{3}|[$₹€£])?\s*([\d,]+(?:\.\d+)?)\s*(?:[A-Z]{3})?", raw)
        return match[1].replace(",", "") if match else None

    email = find(r"([\w.+-]+@[\w.-]+\.\w+)")
    if cls is Invoice:
        items = []
        for line in source.splitlines():
            m = re.fullmatch(
                r"(?:Item:\s*)?(.+?)\s*(?:\|\s*|\s+)([\d.]+)\s*(?:\|\s*|\s+)([\d.]+)\s*(?:\|\s*|\s+)([\d.]+)",
                line,
            )
            if m:
                try:
                    items.append(
                        Item(description=m[1], quantity=m[2], unit_price=m[3], amount=m[4])
                    )
                except ValidationError:
                    pass
        currency = find(r"\b(INR|EUR|USD|GBP|CAD|JPY|AUD|SGD)\b")
        raw = dict(
            invoice_number=label(r"invoice\s*(?:number|no\.?|#|id)|invoice(?=\s*[:#])"),
            vendor_name=label("vendor(?: name)?|seller|from"),
            customer_name=label("customer(?: name)?|bill to|buyer"),
            invoice_date=label("invoice date|date"),
            due_date=label("due date|payment due"),
            line_items=items[:500] or None,
            subtotal=amount("sub ?total"),
            tax=amount("tax|gst|vat"),
            total_amount=amount("total(?: amount)?|grand total|amount due"),
            currency=currency.upper()
            if currency
            else next(
                (c for sym, c in [("₹", "INR"), ("€", "EUR"), ("£", "GBP")] if sym in source), None
            ),
        )
    elif cls is Resume:
        raw = dict(
            candidate_name=label("candidate(?: name)?|name"),
            email=email,
            phone=find(r"(\+?\d[\d ()-]{7,}\d)"),
        )
        for key in ["education", "skills", "experience", "projects"]:
            raw[key] = find(
                r"^(?:technical |work |professional )?"
                + key
                + r"\s*:?\s*([\s\S]*?)(?=\n(?:technical |work |professional )?(?:education|experience|projects|skills|certifications|contact|references)\b|\Z)"
            )
    elif cls is Contract:
        raw = dict(
            parties=label("parties(?: involved)?") or find(r"\bbetween (.+? and [^\n.]+)"),
            contract_date=label("contract date|effective date"),
            expiration_date=label("expir(?:ation|y) date|expires"),
            payment_terms=label("payment terms"),
            important_clauses=label("important clauses|clauses"),
        )
    else:
        raw = dict(
            title=label("title"),
            author=label("author"),
            date_published=label("date|published"),
            email=email,
            keywords=label("keywords"),
        )
    tokens = None
    if cfg.provider != "extractive":
        result, tokens = complete(
            rules
            + " Return only a JSON object. Copy exact scalar values from the document, null if missing. Keys: "
            + ", ".join(cls.model_fields),
            json.dumps({"source": source[: cfg.context_chars]}),
        )
        try:
            extras = json.loads(result)
        except ValueError:
            extras = {}
        if isinstance(extras, dict):
            for key, value in extras.items():
                if (
                    key in raw
                    and not raw[key]
                    and isinstance(value, str)
                    and value
                    and value in source
                ):
                    raw[key] = value
    for key, value in raw.items():
        if "date" in key and value:
            raw[key] = parse_date(value)
        try:
            cls.model_validate({key: raw[key]})
        except ValidationError:
            raw[key] = None
    return cls.model_validate(raw).model_dump(mode="json"), tokens
