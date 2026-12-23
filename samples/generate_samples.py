import json
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent


def pdf_invoice(path: Path, pages: list[list[str]], rotation: int = 0):
    document = pymupdf.open()
    for lines in pages:
        page = document.new_page(width=595, height=842)
        page.set_rotation(rotation)
        y = 70
        for line in lines:
            page.insert_text((50, y), line, fontsize=11)
            y += 18
    document.save(path)
    document.close()


def image_invoice(
    path: Path,
    lines: list[str],
    *,
    blur: float = 0,
    rotate: float = 0,
):
    image = Image.new("RGB", (900, 1100), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("arial.ttf", 26)
    except OSError:
        font = ImageFont.load_default()
    y = 70
    for line in lines:
        draw.text((70, y), line, fill="black", font=font)
        y += 44
    if blur:
        from PIL import ImageFilter

        image = image.filter(ImageFilter.GaussianBlur(blur))
    if rotate:
        image = image.rotate(rotate, expand=True, fillcolor="white")
    image.save(path)


COMMON = [
    "FAKE INVOICE - NOT FOR PAYMENT",
    "Vendor: Example Civic Supplies Ltd",
    "Invoice Number: FAKE-1001",
    "Invoice Date: 2026-01-10",
    "Due Date: 2026-02-10",
    "Currency: GBP",
]


clean = COMMON + [
    "Description | Quantity | Amount",
    "Office chairs | 2 | 100.00",
    "Delivery | 1 | 20.00",
    "Gross before discount: 120.00",
    "Discount: 0.00",
    "Taxable subtotal: 120.00",
    "Shipping: 0.00",
    "Tax: 24.00",
    "Rounding: 0.00",
    "Total: 144.00",
]

blurry = [
    "FAKE INVOICE - NOT FOR PAYMENT",
    "Vendor: Blurred Test Services",
    "Invoice Number: FAKE-BLUR",
    "Invoice Date: 2026-02-15",
    "Due Date: 2026-03-15",
    "Currency: GBP",
    "Consultancy | 1 | 500.00",
    "Gross before discount: 500.00",
    "Discount: 50.00",
    "Taxable subtotal: 450.00",
    "Shipping: 0.00",
    "Tax: 90.00",
    "Rounding: 0.00",
    "Total: 540.00",
]

wrong = [
    "FAKE INVOICE - NOT FOR PAYMENT",
    "Vendor: Wrong Total Workshop",
    "Invoice Number: FAKE-WRONG",
    "Invoice Date: 2026-03-01",
    "Currency: GBP",
    "Service | 1 | 100.00",
    "Taxable subtotal: 100.00",
    "Tax: 20.00",
    "Total: 125.00",
]

missing = [
    "FAKE INVOICE - NOT FOR PAYMENT",
    "Vendor: [missing]",
    "Invoice Number: FAKE-MISSING",
    "Currency: GBP",
    "Support | 1 | [missing]",
]


pdf_invoice(ROOT / "01_clean.pdf", [clean])
image_invoice(ROOT / "02_blurry.jpg", blurry, blur=2.4)
image_invoice(ROOT / "03_rotated.png", [
    "FAKE INVOICE - NOT FOR PAYMENT",
    "Vendor: Rotated Records Ltd",
    "Invoice Number: FAKE-Rotate",
    "Invoice Date: 2026-04-03",
    "Due Date: 2026-05-03",
    "Currency: GBP",
    "Records | 3 | 225.00",
    "Taxable subtotal: 225.00",
    "Shipping: 0.00",
    "Tax: 47.00",
    "Rounding: 0.00",
    "Total: 272.00",
], rotate=12)
pdf_invoice(ROOT / "04_wrong_total.pdf", [wrong])
pdf_invoice(ROOT / "05_duplicate.pdf", [clean])
pdf_invoice(ROOT / "06_multipage.pdf", [
    COMMON + ["Page one", "Line A | 2 | 60.00"],
    [
        "FAKE INVOICE - NOT FOR PAYMENT",
        "Line B | 1 | 40.00",
        "Gross before discount: 100.00",
        "Discount: 0.00",
        "Taxable subtotal: 100.00",
        "Shipping: 0.00",
        "Tax: 20.00",
        "Rounding: 0.00",
        "Total: 120.00",
    ],
])
image_invoice(ROOT / "07_missing_fields.png", missing)


EXPECTED = {
    "01_clean.pdf": {
        "vendor": "Example Civic Supplies Ltd",
        "invoice_number": "FAKE-1001",
        "date": "2026-01-10",
        "due_date": "2026-02-10",
        "currency": "GBP",
        "line_items": [
            {"description": "Office chairs", "quantity": "2", "amount": "100.00"},
            {"description": "Delivery", "quantity": "1", "amount": "20.00"},
        ],
        "gross_before_discount": "120.00",
        "discount": "0.00",
        "subtotal": "120.00",
        "shipping": "0.00",
        "shipping_included_in_line_items": False,
        "discount_already_in_line_amounts": True,
        "tax": "24.00",
        "rounding": "0.00",
        "total": "144.00",
    },
    "02_blurry.jpg": {
        "vendor": "Blurred Test Services",
        "invoice_number": "FAKE-BLUR",
        "date": "2026-02-15",
        "due_date": "2026-03-15",
        "currency": "GBP",
        "line_items": [{"description": "Consultancy", "quantity": "1", "amount": "500.00"}],
        "gross_before_discount": "500.00",
        "discount": "50.00",
        "subtotal": "450.00",
        "shipping": "0.00",
        "shipping_included_in_line_items": False,
        "discount_already_in_line_amounts": True,
        "tax": "90.00",
        "rounding": "0.00",
        "total": "540.00",
    },
    "03_rotated.png": {
        "vendor": "Rotated Records Ltd",
        "invoice_number": "FAKE-Rotate",
        "date": "2026-04-03",
        "due_date": "2026-05-03",
        "currency": "GBP",
        "line_items": [{"description": "Records", "quantity": "3", "unit_price": "75.00", "amount": "225.00"}],
        "gross_before_discount": None,
        "discount": "0.00",
        "subtotal": "225.00",
        "shipping": "0.00",
        "shipping_included_in_line_items": False,
        "discount_already_in_line_amounts": False,
        "tax": "47.00",
        "rounding": "0.00",
        "total": "272.00",
    },
    "04_wrong_total.pdf": {
        "vendor": "Wrong Total Workshop",
        "invoice_number": "FAKE-WRONG",
        "date": "2026-03-01",
        "due_date": None,
        "currency": "GBP",
        "line_items": [{"description": "Service", "quantity": "1", "amount": "100.00"}],
        "subtotal": "100.00",
        "tax": "20.00",
        "total": "125.00",
    },
    "05_duplicate.pdf": {
        "vendor": "Example Civic Supplies Ltd",
        "invoice_number": "FAKE-1001",
        "date": "2026-01-10",
        "due_date": "2026-02-10",
        "currency": "GBP",
        "line_items": [
            {"description": "Office chairs", "quantity": "2", "amount": "100.00"},
            {"description": "Delivery", "quantity": "1", "amount": "20.00"},
        ],
        "subtotal": "120.00",
        "tax": "24.00",
        "total": "144.00",
    },
    "06_multipage.pdf": {
        "vendor": "Example Civic Supplies Ltd",
        "invoice_number": "FAKE-1001",
        "line_items": [
            {"description": "Line A", "quantity": "2", "amount": "60.00"},
            {"description": "Line B", "quantity": "1", "amount": "40.00"},
        ],
        "subtotal": "100.00",
        "tax": "20.00",
        "total": "120.00",
    },
    "07_missing_fields.png": {
        "vendor": None,
        "invoice_number": "FAKE-MISSING",
        "due_date": None,
        "currency": "GBP",
        "line_items": [{"description": "Support", "quantity": "1", "amount": None}],
    },
}

(ROOT / "expected.json").write_text(
    json.dumps(EXPECTED, indent=2), encoding="utf-8"
)
