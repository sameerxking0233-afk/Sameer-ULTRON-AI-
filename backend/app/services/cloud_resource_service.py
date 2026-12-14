import json
import math
import os
import re
import threading
import tempfile
from datetime import date
from pathlib import Path
from uuid import uuid4

_DATA = Path(__file__).resolve().parents[2] / "data" / "cloud_resources.json"
_LOCK = threading.Lock()

PROVIDERS = [
    {
        "id": "google-cloud",
        "name": "Google Cloud",
        "use_cases": ["ai", "anime", "hosting"],
        "offer_type": "trial_and_free_tier",
        "offer_summary": "Eligible new customers may receive $300 trial credit for 90 days; selected products also have Free Tier limits.",
        "eligibility": "New-customer eligibility and payment profile verification may apply.",
        "limits": "Trial credit has service restrictions; the current trial terms exclude Gemini API and Vertex AI charges.",
        "expiry": "Trial credit: 90 days, subject to current terms.",
        "risks": "Billing account and payment profile requirements; usage outside eligible credits may be chargeable.",
        "verified_on": "2026-12-14",
        "verification_status": "research_snapshot_verify_before_signup",
        "url": "https://cloud.google.com/free",
    },
    {
        "id": "oracle-cloud",
        "name": "Oracle Cloud",
        "use_cases": ["ai", "hosting"],
        "offer_type": "trial_and_always_free",
        "offer_summary": "Eligible new customers may receive $300 trial credit for 30 days; selected Always Free resources may continue subject to availability and terms.",
        "eligibility": "Account, identity and payment verification may be required.",
        "limits": "Always Free capacity and eligible resource types are limited.",
        "expiry": "Trial: 30 days; Always Free resources have separate terms.",
        "risks": "Idle Always Free compute resources may be reclaimed; capacity may not be available in every region.",
        "verified_on": "2026-12-14",
        "verification_status": "research_snapshot_verify_before_signup",
        "url": "https://www.oracle.com/cloud/free/",
    },
    {
        "id": "aws",
        "name": "Amazon Web Services",
        "use_cases": ["ai", "anime", "hosting"],
        "offer_type": "free_plan_and_credits",
        "offer_summary": "Eligible new customers may receive $100 initial credits and up to $100 additional credits through qualifying activities.",
        "eligibility": "New-customer eligibility and account verification apply.",
        "limits": "Free Plan is time-limited; service-specific quotas and credit conditions apply.",
        "expiry": "Free Plan: up to 6 months under the researched offer; confirm account-specific terms.",
        "risks": "Paid usage outside eligible credits or after the Free Plan can incur charges.",
        "verified_on": "2026-12-14",
        "verification_status": "research_snapshot_verify_before_signup",
        "url": "https://aws.amazon.com/free/",
    },
    {
        "id": "azure",
        "name": "Microsoft Azure",
        "use_cases": ["ai", "anime", "hosting"],
        "offer_type": "trial_and_free_services",
        "offer_summary": "Eligible new customers may receive $200 credit for 30 days, plus selected free services.",
        "eligibility": "New-customer eligibility and payment verification may apply.",
        "limits": "Selected services have limited free usage; not all AI services are covered.",
        "expiry": "Trial credit: 30 days; some free services have separate 12-month or ongoing limits.",
        "risks": "Usage beyond free limits may be chargeable; check subscription spending controls.",
        "verified_on": "2026-12-14",
        "verification_status": "research_snapshot_verify_before_signup",
        "url": "https://azure.microsoft.com/free/",
    },
    {
        "id": "hugging-face",
        "name": "Hugging Face",
        "use_cases": ["ai", "anime"],
        "offer_type": "free_features_and_limited_compute",
        "offer_summary": "Free CPU Basic Spaces and limited ZeroGPU access may be available.",
        "eligibility": "Account and service-specific usage conditions apply.",
        "limits": "ZeroGPU quota, hardware availability and Spaces resources are limited; paid hardware is separate.",
        "expiry": "No universal trial expiry; quotas and service terms may change.",
        "risks": "Do not assume free GPU availability or uninterrupted compute.",
        "verified_on": "2026-12-14",
        "verification_status": "research_snapshot_verify_before_signup",
        "url": "https://huggingface.co/pricing",
    },
    {
        "id": "cloudflare",
        "name": "Cloudflare",
        "use_cases": ["ai", "anime", "hosting"],
        "offer_type": "free_plan_and_daily_ai_allowance",
        "offer_summary": "Workers Free includes a daily request allowance; Workers AI has a limited daily free Neurons allocation.",
        "eligibility": "Account and product-specific terms apply.",
        "limits": "Workers Free: 100,000 requests per day; Workers AI: 10,000 Neurons per day under the researched limits.",
        "expiry": "Free plan limits are ongoing while current terms remain in effect.",
        "risks": "Exceeding free allowances or using paid products may incur charges.",
        "verified_on": "2026-12-14",
        "verification_status": "research_snapshot_verify_before_signup",
        "url": "https://www.cloudflare.com/plans/",
    },
]

_PROVIDER_IDS = frozenset(item["id"] for item in PROVIDERS)

def _provider(value):
    if not isinstance(value, str) or value not in _PROVIDER_IDS:
        raise ValueError("Unknown cloud provider ID")
    return value

def _currency(value):
    if not isinstance(value, str):
        raise ValueError("Currency must be a 3-letter code")
    value = value.upper()
    if not re.fullmatch(r"[A-Z]{3}", value, flags=re.ASCII):
        raise ValueError("Currency must be a 3-letter code")
    return value


def _amount(value, allow_zero=False):
    if isinstance(value, bool):
        raise ValueError("Amount must be a valid number")
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Amount must be a valid number")
    if not math.isfinite(value) or value < 0 or (value == 0 and not allow_zero):
        raise ValueError("Amount must be a finite positive number")
    return round(value, 2)


def _validate_expiry(value):
    if value is None:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value, flags=re.ASCII):
        raise ValueError("expires_on must use YYYY-MM-DD format")
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError("expires_on must be a valid calendar date")
    return value


def _saved_number(value, field, allow_zero=True):
    if isinstance(value, bool):
        raise ValueError(f"Invalid {field}")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"Invalid {field}")
    if not math.isfinite(number) or number < 0 or (number == 0 and not allow_zero):
        raise ValueError(f"Invalid {field}")
    return number


def _validate_saved_data(data):
    credit_ids = set()
    usage_ids = set()

    for item in data["credits"]:
        required = ("id", "provider", "amount", "currency", "remaining")
        if any(key not in item for key in required):
            raise ValueError("Incomplete credit record")

        _provider(item["provider"])
        _currency(item["currency"])

        amount = _saved_number(item["amount"], "credit amount", False)
        remaining = _saved_number(item["remaining"], "credit remaining")

        if remaining > amount:
            raise ValueError("Credit remaining exceeds original amount")

        record_id = item["id"]
        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError("Invalid credit ID")
        if record_id in credit_ids:
            raise ValueError("Duplicate credit ID")
        credit_ids.add(record_id)

        expiry = item.get("expires_on")
        if expiry is not None:
            _validate_expiry(expiry)

        notes = item.get("notes", "")
        if not isinstance(notes, str) or len(notes) > 500:
            raise ValueError("Invalid credit notes")

    for item in data["usage"]:
        required = ("id", "provider", "amount", "currency")
        if any(key not in item for key in required):
            raise ValueError("Incomplete usage record")

        _provider(item["provider"])
        _currency(item["currency"])

        amount = _saved_number(item["amount"], "usage amount", False)
        applied = _saved_number(item.get("credit_applied", 0), "credit applied")
        uncovered = _saved_number(
            item.get(
                "uncovered_amount",
                max(0.0, amount - applied)
            ),
            "uncovered amount"
        )

        if applied > amount or uncovered > amount:
            raise ValueError("Invalid usage allocation")
        if abs((applied + uncovered) - amount) > 0.01:
            raise ValueError("Usage allocation does not match amount")

        record_id = item["id"]
        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError("Invalid usage ID")
        if record_id in usage_ids:
            raise ValueError("Duplicate usage ID")
        usage_ids.add(record_id)

        description = item.get("description", "")
        if not isinstance(description, str) or len(description) > 300:
            raise ValueError("Invalid usage description")

    for currency, amount in data["budget_limits"].items():
        _currency(currency)
        _saved_number(amount, "budget limit")



def _read():
    if not _DATA.exists():
        return {"credits": [], "usage": [], "budget_limits": {}}
    try:
        data = json.loads(_DATA.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Root must be an object")

        for key, expected in (
            ("credits", list),
            ("usage", list),
            ("budget_limits", dict),
        ):
            if key not in data:
                data[key] = expected()
            elif not isinstance(data[key], expected):
                raise ValueError(f"Invalid {key} structure")

        if not all(isinstance(item, dict) for item in data["credits"]):
            raise ValueError("Invalid credit records")
        if not all(isinstance(item, dict) for item in data["usage"]):
            raise ValueError("Invalid usage records")

        _validate_saved_data(data)
        return data
    except (OSError, ValueError, TypeError):
        raise RuntimeError(
            "Cloud resource data is unreadable or invalid; no data was changed."
        )


def _write(data):
    _DATA.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=_DATA.parent,
            prefix=_DATA.name + ".",
            suffix=".tmp",
            delete=False,
        ) as temp:
            temp_path = Path(temp.name)
            json.dump(data, temp, ensure_ascii=False, indent=2)
            temp.flush()
            os.fsync(temp.fileno())

        os.replace(temp_path, _DATA)

        directory_fd = os.open(
            str(_DATA.parent),
            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0),
        )
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()

def _expired(item):
    expiry = item.get("expires_on")
    if not expiry:
        return False
    try:
        return date.fromisoformat(expiry) < date.today()
    except (TypeError, ValueError):
        raise RuntimeError("A saved credit has an invalid expiry date.")

def list_providers(use_case=None):
    if use_case not in (None, "ai", "anime", "hosting"):
        raise ValueError("use_case must be ai, anime, or hosting")
    items = PROVIDERS if use_case is None else [
        p for p in PROVIDERS if use_case in p["use_cases"]
    ]
    return {"providers": items, "count": len(items)}

def list_credits():
    with _LOCK:
        items = _read()["credits"]
        result = []
        for item in items:
            row = dict(item)
            row["expired"] = _expired(row)
            result.append(row)
        return {"credits": result}

def add_credit(provider, amount, currency, expires_on=None, notes=""):
    provider = _provider(provider)
    amount = _amount(amount)
    currency = _currency(currency)
    expires_on = _validate_expiry(expires_on)
    if not isinstance(notes, str) or len(notes) > 500:
        raise ValueError("notes must be text with at most 500 characters")
    item = {
        "id": str(uuid4()), "provider": provider, "amount": amount,
        "currency": currency, "expires_on": expires_on, "notes": notes,
        "remaining": amount,
    }
    with _LOCK:
        data = _read()
        data["credits"].append(item)
        _write(data)
    return item

def record_usage(provider, amount, currency, description=""):
    provider = _provider(provider)
    amount = _amount(amount)
    currency = _currency(currency)
    if not isinstance(description, str) or len(description) > 300:
        raise ValueError("description must be text with at most 300 characters")

    with _LOCK:
        data = _read()

        used = sum(
            float(x.get("uncovered_amount", max(
                0.0, float(x["amount"]) - float(x.get("credit_applied", 0))
            )))
            for x in data["usage"]
            if x["currency"] == currency
        )

        left = amount
        applied = 0.0
        credit_plan = []

        for credit in data["credits"]:
            if credit["provider"] != provider or credit["currency"] != currency:
                continue
            if _expired(credit):
                continue

            available = max(0.0, float(credit.get("remaining", credit["amount"])))
            take = min(available, left)
            if take:
                credit_plan.append((credit, available, take))
                left = round(left - take, 2)
                applied = round(applied + take, 2)
            if left <= 0:
                break

        limit = float(data["budget_limits"].get(currency, 0))
        if used + left > limit:
            raise ValueError(
                f"{currency} zero-budget/spending limit would be exceeded; "
                "add eligible credits or explicitly set an approved budget."
            )

        for credit, available, take in credit_plan:
            credit["remaining"] = round(available - take, 2)

        item = {
            "id": str(uuid4()),
            "provider": provider,
            "amount": amount,
            "currency": currency,
            "description": description,
            "credit_applied": applied,
            "uncovered_amount": max(0.0, left),
        }
        data["usage"].append(item)
        _write(data)

    return item

def set_budget_limit(amount, currency="USD"):
    amount = _amount(amount, allow_zero=True)
    currency = _currency(currency)
    with _LOCK:
        data = _read()
        data["budget_limits"][currency] = amount
        _write(data)
    return {"currency": currency, "budget_limit": amount}

def get_summary():
    with _LOCK:
        data = _read()
        totals = {}
        uncovered_totals = {}
        for item in data["usage"]:
            currency = item["currency"]
            totals[currency] = round(totals.get(currency, 0) + item["amount"], 2)
            uncovered = float(item.get(
                "uncovered_amount",
                max(0.0, float(item["amount"]) - float(item.get("credit_applied", 0)))
            ))
            uncovered_totals[currency] = round(
                uncovered_totals.get(currency, 0) + uncovered, 2
            )
        today = date.today()
        expiring = sum(
            1 for item in data["credits"]
            if item.get("expires_on")
            and not _expired(item)
            and (date.fromisoformat(item["expires_on"]) - today).days <= 30
        )
        expired = sum(1 for item in data["credits"] if _expired(item))
        return {
            "credit_count": len(data["credits"]),
            "usage_count": len(data["usage"]),
            "usage_totals": totals,
            "uncovered_totals": uncovered_totals,
            "budget_limits": data["budget_limits"],
            "expiring_within_30_days": expiring,
            "expired_credit_count": expired,
        }
