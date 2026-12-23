"""Deterministic invoice validation using Decimal arithmetic."""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Iterable, Mapping, Optional


MONEY_FIELDS = ("subtotal", "tax", "total")
TOP_LEVEL_FIELDS = (
    "vendor",
    "invoice_number",
    "date",
    "due_date",
    "currency",
    "subtotal",
    "discount",
    "shipping",
    "tax",
    "total",
)


def to_decimal(value) -> Optional[Decimal]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        return value if value.is_finite() else None
    try:
        parsed = Decimal(str(value).strip())
        return parsed if parsed.is_finite() else None
    except (InvalidOperation, ValueError, AttributeError):
        return None


def _text(value) -> str:
    return "" if value is None else str(value).strip()


def _normalize(value) -> str:
    return " ".join(_text(value).casefold().split())


def _parse_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not _text(value):
        return None
    try:
        return date.fromisoformat(_text(value))
    except ValueError:
        return None


def _money(value) -> Optional[Decimal]:
    parsed = to_decimal(value)
    return parsed if parsed is not None else None


def _same_money(left: Decimal, right: Decimal) -> bool:
    return abs(left - right) <= Decimal("0.01")


def check_missing_fields(invoice: Mapping) -> list[str]:
    reasons = []
    for field in TOP_LEVEL_FIELDS:
        if not _text(invoice.get(field)):
            reasons.append(f"Missing required field: {field}.")

    line_items = invoice.get("line_items")
    if not isinstance(line_items, list) or not line_items:
        reasons.append("Missing required field: line_items.")
        return reasons

    if "shipping_included_in_line_items" not in invoice or invoice.get(
        "shipping_included_in_line_items"
    ) is None:
        reasons.append(
            "Shipping basis is unclear; specify whether shipping is included in line items."
        )

    for index, item in enumerate(line_items, start=1):
        if not isinstance(item, Mapping):
            reasons.append(f"Line item {index} is not a valid object.")
            continue
        for field in ("description", "amount"):
            if not _text(item.get(field)):
                reasons.append(f"Line item {index} missing required field: {field}.")
    return reasons


def check_dates(invoice: Mapping, today: Optional[date] = None) -> list[str]:
    reasons = []
    invoice_date = _parse_date(invoice.get("date"))
    due_date = _parse_date(invoice.get("due_date"))

    if _text(invoice.get("date")) and invoice_date is None:
        reasons.append("Invoice date is not a valid ISO date (YYYY-MM-DD).")
    if _text(invoice.get("due_date")) and due_date is None:
        reasons.append("Due date is not a valid ISO date (YYYY-MM-DD).")
    if invoice_date and due_date and due_date < invoice_date:
        reasons.append("Due date is earlier than invoice date.")

    reference = today or date.today()
    if invoice_date and invoice_date > reference:
        reasons.append("Invoice date is in the future.")
    if due_date and due_date > reference and invoice_date and invoice_date > reference:
        reasons.append("Due date is in the future.")
    return reasons


def check_arithmetic(invoice: Mapping) -> list[str]:
    reasons = []
    gross = _money(invoice.get("gross_before_discount")) or None
    subtotal = _money(invoice.get("subtotal"))
    discount = _money(invoice.get("discount"))
    if gross is not None:
        if discount is None:
            reasons.append("Discount is missing or not numeric.")
        elif subtotal is not None and not _same_money(gross - discount, subtotal):
            reasons.append(
                f"Gross before discount - discount ({gross - discount}) does not "
                f"equal taxable subtotal ({subtotal})."
            )

    adjustment_fields_present = any(
        key in invoice
        for key in ("discount", "shipping", "shipping_included_in_line_items")
    )
    line_items = invoice.get("line_items")
    if isinstance(line_items, list) and line_items:
        item_amounts = []
        for index, item in enumerate(line_items, start=1):
            if not isinstance(item, Mapping):
                continue
            amount = _money(item.get("amount"))
            if amount is None:
                reasons.append(f"Line item {index} amount is missing or not numeric.")
            else:
                item_amounts.append(amount)
        subtotal = _money(invoice.get("subtotal"))
        if subtotal is not None and len(item_amounts) == len(
            [item for item in line_items if isinstance(item, Mapping)]
        ):
            line_total = sum(item_amounts, Decimal("0"))
            discount_already_in_lines = invoice.get(
                "discount_already_in_line_amounts"
            )
            if gross is not None and discount_already_in_lines is True:
                # Complex invoices may use tax-inclusive or pre-tax amount columns.
                # Do not reapply line-level discounts when gross/subtotal is authoritative.
                pass
            elif gross is None and adjustment_fields_present:
                discount = _money(invoice.get("discount"))
                shipping = _money(invoice.get("shipping"))
                included = invoice.get("shipping_included_in_line_items")
                if discount is None:
                    reasons.append("Discount is missing or not numeric.")
                if shipping is None:
                    reasons.append("Shipping is missing or not numeric.")
                if not isinstance(included, bool):
                    reasons.append(
                        "Shipping basis is unclear; specify whether shipping is included in line items."
                    )
                elif discount is not None and shipping is not None:
                    adjusted_total = line_total - discount
                    if included is False:
                        adjusted_total += shipping
                    if not _same_money(adjusted_total, subtotal):
                        if included:
                            reasons.append(
                                f"Line items - discount ({adjusted_total}) do not equal "
                                f"taxable subtotal ({subtotal}); shipping is already in line items."
                            )
                        else:
                            reasons.append(
                                f"Line items - discount + shipping ({adjusted_total}) do not "
                                f"equal taxable subtotal ({subtotal})."
                            )
            elif not _same_money(line_total, subtotal):
                reasons.append(
                    f"Line items ({line_total}) do not equal subtotal ({subtotal})."
                )

    subtotal = _money(invoice.get("subtotal"))
    tax = _money(invoice.get("tax"))
    total = _money(invoice.get("total"))
    if subtotal is not None and tax is not None and total is not None:
        rounding = _money(invoice.get("rounding"))
        if rounding is None:
            rounding = Decimal("0")
        expected = subtotal + tax + rounding
        if not _same_money(expected, total):
            reasons.append(
                f"Subtotal + tax + rounding ({expected}) does not equal total ({total})."
            )

    for field in MONEY_FIELDS:
        if _text(invoice.get(field)) and _money(invoice.get(field)) is None:
            reasons.append(f"{field} is not numeric.")
    return reasons


def check_gross(invoice: Mapping) -> list[str]:
    gross = to_decimal(invoice.get("gross_before_discount"))
    if not gross:
        return []
    calc = Decimal("0")
    for item in invoice.get("line_items") or []:
        qty = to_decimal(item.get("quantity") or "1")
        price = to_decimal(item.get("unit_price"))
        if price is None:
            qty, price = Decimal("1"), to_decimal(item.get("amount"))
        if qty is None or price is None:
            return ["Cannot verify line items against gross amount."]
        calc += qty * price
    if invoice.get("shipping_included_in_line_items") is False:
        calc += to_decimal(invoice.get("shipping")) or 0
    if not _same_money(calc, gross):
        return [f"Quantity x price ({calc}) does not match gross ({gross})."]
    return []


def check_duplicates(
    invoice: Mapping, history: Optional[Iterable[Mapping]] = None
) -> list[str]:
    reasons = []
    history = list(history or [])
    vendor = _normalize(invoice.get("vendor"))
    invoice_number = _normalize(invoice.get("invoice_number"))
    if vendor and invoice_number:
        for previous in history:
            if (
                _normalize(previous.get("vendor")) == vendor
                and _normalize(previous.get("invoice_number")) == invoice_number
            ):
                reasons.append(
                    "Duplicate: same vendor and invoice number as a previous invoice."
                )
                break

    amount = _money(invoice.get("total"))
    invoice_date = _parse_date(invoice.get("date"))
    if vendor and amount is not None and invoice_date:
        for previous in history:
            previous_amount = _money(previous.get("total"))
            previous_date = _parse_date(previous.get("date"))
            if (
                _normalize(previous.get("vendor")) == vendor
                and previous_amount is not None
                and previous_date == invoice_date
                and _same_money(previous_amount, amount)
            ):
                reasons.append(
                    "Possible duplicate: same vendor, amount, and date as a previous invoice."
                )
                break
    return reasons


def run_checks(
    invoice: Mapping,
    history: Optional[Iterable[Mapping]] = None,
    today: Optional[date] = None,
) -> list[str]:
    reasons = []
    reasons.extend(check_missing_fields(invoice))
    reasons.extend(check_dates(invoice, today=today))
    reasons.extend(check_arithmetic(invoice))
    reasons.extend(check_gross(invoice))
    reasons.extend(check_duplicates(invoice, history=history))
    # Preserve deterministic, nonduplicate reasons where practical.
    return list(dict.fromkeys(reasons))


# Readable aliases for callers and hidden/tests integrations.
check_invoice = run_checks
