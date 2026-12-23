from types import SimpleNamespace

import pytest

from extract import ExtractionError, extract_invoice, normalize_invoice


class FakeInteractions:
    def __init__(self, text):
        self.text = text

    def create(self, **kwargs):
        return SimpleNamespace(output_text=self.text)


class FakeClient:
    def __init__(self, text):
        self.interactions = FakeInteractions(text)


def test_extract_invoice_returns_structured_json_without_network():
    response = """{
      "vendor": "Fake Council Supplies",
      "invoice_number": "FC-001",
      "date": "2026-01-10",
      "due_date": null,
      "currency": "GBP",
      "line_items": [{"description": "Paper", "quantity": "1", "unit_price": "10.00", "amount": "10.00"}],
      "subtotal": "10.00",
      "tax": "2.00",
      "total": "12.00"
    }"""

    result = extract_invoice(
        b"%PDF-fake", "application/pdf", client=FakeClient(response)
    )

    assert result["vendor"] == "Fake Council Supplies"
    assert result["due_date"] is None
    assert result["line_items"][0]["amount"] == "10.00"


def test_blank_strings_are_normalized_to_none():
    parsed = normalize_invoice({
        "vendor": " ",
        "invoice_number": None,
        "date": "2026-01-10",
        "due_date": "",
        "currency": "GBP",
        "line_items": [],
        "subtotal": None,
        "tax": None,
        "total": None,
    })

    assert parsed["vendor"] is None
    assert parsed["due_date"] is None


def test_adjustment_fields_are_normalized():
    parsed = normalize_invoice({
        "discount": "1730.00",
        "shipping": "100.00",
        "shipping_included_in_line_items": False,
    })

    assert parsed["discount"] == "1730.00"
    assert parsed["shipping"] == "100.00"
    assert parsed["shipping_included_in_line_items"] is False


def test_markdown_fenced_json_is_accepted():
    response = "```json\n" + '{"vendor": null}' + "\n```"
    result = extract_invoice(
        b"fake-image", "image/png", client=FakeClient(response)
    )
    assert result["vendor"] is None


@pytest.mark.parametrize("mime_type", ["text/plain", "application/octet-stream"])
def test_unsupported_mime_type_is_rejected(mime_type):
    with pytest.raises(ExtractionError, match="Unsupported file type"):
        extract_invoice(b"data", mime_type, client=FakeClient("{}"))


def test_empty_response_is_rejected():
    with pytest.raises(ExtractionError, match="empty response"):
        extract_invoice(b"data", "image/jpeg", client=FakeClient(""))
