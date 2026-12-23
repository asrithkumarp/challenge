from datetime import date
from decimal import Decimal

from checks import (
    check_arithmetic,
    check_dates,
    check_duplicates,
    check_gross,
    run_checks,
)


def valid_invoice():
    return {
        "vendor": "Example Supplies",
        "invoice_number": "INV-100",
        "date": "2026-01-10",
        "due_date": "2026-02-10",
        "currency": "GBP",
        "line_items": [
            {"description": "Desk chair", "quantity": "1", "unit_price": "100.00", "amount": "100.00"},
            {"description": "Delivery", "quantity": "1", "unit_price": "20.00", "amount": "20.00"},
        ],
        "subtotal": "120.00",
        "discount": "0",
        "shipping": "0",
        "shipping_included_in_line_items": False,
        "tax": "24.00",
        "total": "144.00",
    }


def test_valid_invoice_passes():
    assert run_checks(valid_invoice(), today=date(2026, 12, 23)) == []


def test_missing_fields_are_reported():
    invoice = valid_invoice()
    invoice["vendor"] = None
    invoice["line_items"] = []

    reasons = run_checks(invoice, today=date(2026, 12, 23))

    assert "Missing required field: vendor." in reasons
    assert "Missing required field: line_items." in reasons


def test_line_items_mismatch_subtotal():
    invoice = valid_invoice()
    invoice["subtotal"] = "130.00"
    invoice["total"] = "154.00"

    reasons = check_arithmetic(invoice)

    assert any("Line items" in reason and "subtotal" in reason for reason in reasons)


def test_subtotal_and_tax_mismatch_total():
    invoice = valid_invoice()
    invoice["total"] = "145.00"

    reasons = check_arithmetic(invoice)

    assert any("Subtotal + tax" in reason and "total" in reason for reason in reasons)


def test_decimal_values_are_supported():
    invoice = valid_invoice()
    invoice["subtotal"] = Decimal("120")
    invoice["tax"] = Decimal("24")
    invoice["total"] = Decimal("144")

    assert check_arithmetic(invoice) == []


def test_invalid_and_reversed_dates_are_reported():
    invoice = valid_invoice()
    invoice["date"] = "2026-02-30"
    invoice["due_date"] = "not-a-date"

    reasons = check_dates(invoice, today=date(2026, 12, 23))

    assert any("Invoice date" in reason for reason in reasons)
    assert any("Due date" in reason for reason in reasons)


def test_due_before_invoice_is_reported():
    invoice = valid_invoice()
    invoice["due_date"] = "2026-01-01"

    assert "Due date is earlier than invoice date." in check_dates(
        invoice, today=date(2026, 12, 23)
    )


def test_duplicate_vendor_and_invoice_number_is_reported():
    invoice = valid_invoice()
    history = [valid_invoice()]

    assert any(
        "same vendor and invoice number" in reason
        for reason in check_duplicates(invoice, history)
    )


def test_same_vendor_amount_and_date_is_reported():
    invoice = valid_invoice()
    history = [valid_invoice()]

    assert any(
        "same vendor, amount, and date" in reason
        for reason in check_duplicates(invoice, history)
    )


def test_taxable_subtotal_check_with_separate_shipping():
    invoice = valid_invoice()
    invoice["discount"] = "20.00"
    invoice["shipping"] = "10.00"
    invoice["shipping_included_in_line_items"] = False
    invoice["subtotal"] = "110.00"
    invoice["total"] = "134.00"
    # 120 line items - 20 discount + 10 shipping = 110.

    assert check_arithmetic(invoice) == []


def test_taxable_subtotal_check_when_shipping_is_in_line_items():
    invoice = valid_invoice()
    invoice["discount"] = "20.00"
    invoice["shipping"] = "10.00"
    invoice["shipping_included_in_line_items"] = True
    invoice["subtotal"] = "100.00"
    invoice["total"] = "124.00"
    # 120 line items - 20 discount = 100; shipping is not added again.

    assert check_arithmetic(invoice) == []


def test_shipping_basis_must_be_clear():
    invoice = valid_invoice()
    invoice["discount"] = "0"
    invoice["shipping"] = "0"
    invoice["shipping_included_in_line_items"] = None

    assert any(
        "Shipping basis is unclear" in reason
        for reason in check_arithmetic(invoice)
    )


def test_gross_before_discount_and_rounding_check():
    invoice = valid_invoice()
    invoice["gross_before_discount"] = "25700.00"
    invoice["discount"] = "1730.00"
    invoice["subtotal"] = "23970.00"
    invoice["tax"] = "3454.90"
    invoice["rounding"] = "0.10"
    invoice["total"] = "27425.00"
    invoice["discount_already_in_line_amounts"] = True

    assert check_arithmetic(invoice) == []


def test_gross_check_catches_wrong_quantity_and_amount():
    invoice = valid_invoice()
    invoice["gross_before_discount"] = "120.00"
    invoice["discount_already_in_line_amounts"] = True
    invoice["line_items"] = [
        {"description": "Wrong chair", "quantity": "24", "unit_price": "999999", "amount": "999999"},
    ]

    assert check_gross(invoice) == [
        "Quantity x price (23999976) does not match gross (120.00)."
    ]


def test_gross_check_runs_when_discount_box_is_ticked():
    invoice = valid_invoice()
    invoice["gross_before_discount"] = "120.00"
    invoice["discount_already_in_line_amounts"] = True
    invoice["line_items"] = [
        {"description": "Chair", "quantity": "24", "unit_price": "999999", "amount": "999999"},
    ]

    reasons = run_checks(invoice)

    assert any("Quantity x price" in reason for reason in reasons)
