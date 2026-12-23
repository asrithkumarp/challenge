"""Gemini-backed invoice extraction."""

import base64
import json
import os
import re
from typing import Any, Optional

from google import genai


DEFAULT_MODEL = "gemini-helium"
SUPPORTED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
}


class ExtractionError(RuntimeError):
    pass


NULLABLE_STRING = {
    "anyOf": [
        {"type": "string"},
        {"type": "null"},
    ]
}

INVOICE_SCHEMA = {
    "type": "object",
    "properties": {
        "vendor": NULLABLE_STRING,
        "invoice_number": NULLABLE_STRING,
        "date": NULLABLE_STRING,
        "due_date": NULLABLE_STRING,
        "currency": NULLABLE_STRING,
        "line_items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "description": NULLABLE_STRING,
                    "quantity": NULLABLE_STRING,
                    "unit_price": NULLABLE_STRING,
                    "amount": NULLABLE_STRING,
                },
            },
        },
        "subtotal": NULLABLE_STRING,
        "gross_before_discount": NULLABLE_STRING,
        "discount": NULLABLE_STRING,
        "shipping": NULLABLE_STRING,
        "rounding": NULLABLE_STRING,
        "shipping_included_in_line_items": {
            "anyOf": [
                {"type": "boolean"},
                {"type": "null"},
            ]
        },
        "discount_already_in_line_amounts": {
            "anyOf": [
                {"type": "boolean"},
                {"type": "null"},
            ]
        },
        "tax": NULLABLE_STRING,
        "total": NULLABLE_STRING,
    },
}


PROMPT = """Extract the supplier invoice in the attached document.

Return only the requested JSON object. Use null for any field that is unreadable,
missing, ambiguous, or not visibly present. Never guess, infer, or calculate an
missing value. Preserve invoice text as it appears. Dates must use YYYY-MM-DD
when clearly available in that or an unambiguous alternative calendar date.
Line-item amounts and totals should be strings without currency symbols,
thousands separators, or surrounding text. Include every visible line item.
subtotal is the taxable amount after discounts. A printed "TOTAL BEFORE TAX"
that is before discount belongs in gross_before_discount. Use null if unclear.
Extract gross_before_discount and invoice-level discount, shipping, and rounding
as strings, using "0" if discount, shipping, or rounding are not shown and null
for gross_before_discount if no gross is shown. Never guess. Set
shipping_included_in_line_items to true only when a shipping amount is already
included in a line-item amount, false when shipping is separate, and null when
unclear. Set discount_already_in_line_amounts to true when printed line amounts
already reflect invoice or line discounts, false when the discount is separate,
and null when unclear.
Do not add fields outside the supplied schema."""


def _api_key(api_key: Optional[str] = None) -> str:
    key = api_key or os.getenv("GEMINI_API_KEY")
    if not key:
        raise ExtractionError(
            "A Gemini API key is required. Set GEMINI_API_KEY or pass api_key."
        )
    return key


def _decode_json(text: str) -> dict[str, Any]:
    if not isinstance(text, str) or not text.strip():
        raise ExtractionError("Gemini returned an empty response.")

    candidate = text.strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", candidate, flags=re.I | re.S)
    if fenced:
        candidate = fenced.group(1).strip()

    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise ExtractionError("Gemini returned invalid JSON.") from exc
    if not isinstance(parsed, dict):
        raise ExtractionError("Gemini response JSON was not an object.")
    return parsed


def _null_blank_strings(value: Any) -> Any:
    if isinstance(value, str):
        return None if not value.strip() else value
    if isinstance(value, list):
        return [_null_blank_strings(item) for item in value]
    if isinstance(value, dict):
        return {key: _null_blank_strings(item) for key, item in value.items()}
    return value


def normalize_invoice(parsed: dict[str, Any]) -> dict[str, Any]:
    normalized = _null_blank_strings(parsed)
    result = {
        "vendor": None,
        "invoice_number": None,
        "date": None,
        "due_date": None,
        "currency": None,
        "line_items": [],
        "subtotal": None,
        "gross_before_discount": None,
        "discount": None,
        "shipping": None,
        "rounding": None,
        "shipping_included_in_line_items": None,
        "discount_already_in_line_amounts": None,
        "tax": None,
        "total": None,
    }
    for field in ("vendor", "invoice_number", "date", "due_date", "currency",
                  "subtotal", "gross_before_discount", "discount", "shipping",
                  "rounding", "tax", "total"):
        value = normalized.get(field)
        result[field] = value if isinstance(value, str) else None

    included = normalized.get("shipping_included_in_line_items")
    if isinstance(included, bool):
        result["shipping_included_in_line_items"] = included
    discount_in_lines = normalized.get("discount_already_in_line_amounts")
    if isinstance(discount_in_lines, bool):
        result["discount_already_in_line_amounts"] = discount_in_lines

    line_items = normalized.get("line_items")
    if isinstance(line_items, list):
        for item in line_items:
            if not isinstance(item, dict):
                continue
            result["line_items"].append({
                "description": item.get("description")
                if isinstance(item.get("description"), str) else None,
                "quantity": item.get("quantity")
                if isinstance(item.get("quantity"), str) else None,
                "unit_price": item.get("unit_price")
                if isinstance(item.get("unit_price"), str) else None,
                "amount": item.get("amount")
                if isinstance(item.get("amount"), str) else None,
            })
    return result


def extract_invoice(
    file_bytes: bytes,
    mime_type: str,
    api_key: Optional[str] = None,
    model: str = DEFAULT_MODEL,
    client: Optional[Any] = None,
) -> dict[str, Any]:
    """Extract an invoice; unreadable values are normalized to null."""
    if not file_bytes:
        raise ExtractionError("No file data was supplied.")
    mime_type = mime_type.lower()
    if mime_type not in SUPPORTED_MIME_TYPES:
        raise ExtractionError(
            f"Unsupported file type '{mime_type}'. Use PDF, JPG/JPEG, or PNG."
        )

    if client is None:
        client = genai.Client(api_key=_api_key(api_key))

    encoded = base64.b64encode(file_bytes).decode("ascii")
    content_type = "document" if mime_type == "application/pdf" else "image"
    input_items = [
        {
            "type": content_type,
            "data": encoded,
            "mime_type": mime_type,
        },
        {"type": "text", "text": PROMPT},
    ]

    try:
        interaction = client.interactions.create(
            model=model,
            input=input_items,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": INVOICE_SCHEMA,
            },
        )
    except Exception as exc:
        raise ExtractionError(f"Gemini extraction request failed: {exc}") from exc

    text = getattr(interaction, "output_text", None)
    if text is None:
        raise ExtractionError("Gemini response did not contain output text.")
    return normalize_invoice(_decode_json(text))
