import io
import sqlite3
from datetime import date
from pathlib import Path

import pymupdf
import pandas as pd
import streamlit as st
from PIL import Image

from checks import run_checks
from extract import ExtractionError, extract_invoice


DB_PATH = Path(__file__).resolve().parent / "invoice_history.sqlite"


def get_secret_key():
    try:
        key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        key = None
    if not key:
        import os

        key = os.getenv("GEMINI_API_KEY")
    return key


def init_db():
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS invoice_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor TEXT,
                invoice_number TEXT,
                invoice_date TEXT,
                total TEXT,
                filename TEXT,
                approved_by TEXT,
                approved_at TEXT,
                status TEXT
            )
            """
        )


def history_rows():
    init_db()
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT * FROM invoice_history ORDER BY id DESC LIMIT 500"
        ).fetchall()
    return [dict(row) for row in rows]


def history_as_invoices(rows):
    return [
        {
            "vendor": row.get("vendor"),
            "invoice_number": row.get("invoice_number"),
            "date": row.get("invoice_date"),
            "total": row.get("total"),
        }
        for row in rows
    ]


def save_approval(invoice, filename, clerk, status):
    init_db()
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """
            INSERT INTO invoice_history (
                vendor, invoice_number, invoice_date, total, filename,
                approved_by, approved_at, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                invoice.get("vendor"),
                invoice.get("invoice_number"),
                invoice.get("date"),
                str(invoice.get("total") or ""),
                filename,
                clerk,
                date.today().isoformat(),
                status,
            ),
        )


def render_original(upload):
    data = upload.getvalue()
    mime = upload.type or ""
    if mime == "application/pdf":
        pdf = pymupdf.open(stream=data, filetype="pdf")
        if pdf.page_count:
            pixmap = pdf[0].get_pixmap(matrix=pymupdf.Matrix(1.2, 1.2), alpha=False)
            st.image(pixmap.tobytes("png"), caption=f"{upload.name} — page 1")
            if pdf.page_count > 1:
                st.caption(f"{pdf.page_count} pages")
        pdf.close()
    elif mime in ("image/jpeg", "image/png"):
        st.image(data, caption=upload.name)
    else:
        st.error("Preview unavailable for this file type.")


def empty_invoice():
    return {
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


st.set_page_config(page_title="Invoice Checker", layout="wide")
st.title("Invoice Checker")
st.caption("Extraction assistance only. A clerk must verify the source and approve.")

init_db()

upload = st.file_uploader(
    "Upload invoice",
    type=["pdf", "jpg", "jpeg", "png"],
)

if upload is not None:
    upload_key = f"{upload.name}:{upload.size}:{upload.type}"
    if st.session_state.get("upload_key") != upload_key:
        st.session_state["upload_key"] = upload_key
        st.session_state["invoice"] = empty_invoice()
        st.session_state["extracted"] = False
        st.session_state["approval_saved"] = False

    original, editor = st.columns(2)
    with original:
        st.subheader("Original")
        render_original(upload)

    with editor:
        st.subheader("Extracted fields")
        if not st.session_state.get("extracted"):
            if st.button("Extract invoice", type="primary"):
                key = get_secret_key()
                if not key:
                    st.error(
                        "Gemini API key is not configured. "
                        "Add GEMINI_API_KEY to Streamlit secrets or the environment."
                    )
                else:
                    mime = upload.type
                    if mime == "application/jpg":
                        mime = "image/jpeg"
                    try:
                        with st.spinner("Extracting..."):
                            extracted = extract_invoice(
                                upload.getvalue(), mime, api_key=key
                            )
                        st.session_state["invoice"] = extracted
                        st.session_state["extracted"] = True
                        st.session_state["approval_saved"] = False
                        st.rerun()
                    except ExtractionError as exc:
                        st.error(str(exc))
                    except Exception as exc:
                        st.error(f"Unexpected extraction error: {exc}")

        if st.session_state.get("extracted"):
            invoice = st.session_state["invoice"]

            def text_value(field):
                value = invoice.get(field)
                return "" if value is None else str(value)

            with st.form("invoice_fields"):
                vendor = st.text_input("Vendor", value=text_value("vendor"))
                invoice_number = st.text_input(
                    "Invoice number", value=text_value("invoice_number")
                )
                date_value = st.text_input("Invoice date (YYYY-MM-DD)", value=text_value("date"))
                due_date = st.text_input("Due date (YYYY-MM-DD)", value=text_value("due_date"))
                currency = st.text_input("Currency", value=text_value("currency"))
                gross_before_discount = st.text_input(
                    "Gross before discount", value=text_value("gross_before_discount")
                )
                subtotal = st.text_input("Subtotal", value=text_value("subtotal"))
                discount = st.text_input("Invoice discount", value=text_value("discount"))
                shipping = st.text_input("Shipping", value=text_value("shipping"))
                rounding = st.text_input("Rounding", value=text_value("rounding"))
                included_value = invoice.get("shipping_included_in_line_items")
                included_options = {
                    "Basis unclear": None,
                    "Shipping is separate": False,
                    "Shipping is included in line items": True,
                }
                included_label = next(
                    (
                        label
                        for label, value in included_options.items()
                        if value is included_value
                    ),
                    "Basis unclear",
                )
                included_label = st.selectbox(
                    "Shipping basis",
                    list(included_options),
                    index=list(included_options).index(included_label),
                )
                discount_in_lines = st.checkbox(
                    "Invoice/line discounts are already reflected in line amounts",
                    value=invoice.get("discount_already_in_line_amounts") is True,
                )
                tax = st.text_input("Tax", value=text_value("tax"))
                total = st.text_input("Total", value=text_value("total"))

                items = invoice.get("line_items") or []
                item_frame = pd.DataFrame(items)
                if item_frame.empty:
                    item_frame = pd.DataFrame(
                        columns=["description", "quantity", "unit_price", "amount"]
                    )
                edited_items = st.data_editor(
                    item_frame,
                    num_rows="dynamic",
                    width="stretch",
                    hide_index=True,
                    key="line_items_editor",
                )
                update = st.form_submit_button("Update & recheck")

            if update:
                cleaned_items = edited_items.where(pd.notnull(edited_items), "").to_dict(
                    "records"
                )
                st.session_state["invoice"] = {
                    "vendor": vendor or None,
                    "invoice_number": invoice_number or None,
                    "date": date_value or None,
                    "due_date": due_date or None,
                    "currency": currency or None,
                    "line_items": cleaned_items,
                    "subtotal": subtotal or None,
                    "gross_before_discount": gross_before_discount or None,
                    "discount": discount or "0",
                    "shipping": shipping or "0",
                    "rounding": rounding or "0",
                    "shipping_included_in_line_items": included_options[included_label],
                    "discount_already_in_line_amounts": discount_in_lines,
                    "tax": tax or None,
                    "total": total or None,
                }
                st.session_state["approval_saved"] = False
                st.rerun()

            invoice = st.session_state["invoice"]
            rows = history_rows()
            reasons = run_checks(
                invoice,
                history=history_as_invoices(rows),
            )

            if reasons:
                st.error("Needs review")
                for reason in reasons:
                    st.write(f"- {reason}")
            else:
                st.success("Passed checks")

            if invoice:
                clerk = st.text_input("Clerk name", key="clerk_name")
                if st.button("Record human approval", disabled=bool(reasons)):
                    if not clerk.strip():
                        st.error("Enter clerk name before approving.")
                    else:
                        save_approval(invoice, upload.name, clerk.strip(), "approved")
                        st.session_state["approval_saved"] = True
                        st.success("Approval recorded in local SQLite history.")

            if st.session_state.get("approval_saved"):
                st.info("Human approval recorded.")

    st.divider()
    st.subheader("Recent invoice history")
    records = history_rows()
    if records:
        st.dataframe(
            pd.DataFrame(records)[
                [
                    "id",
                    "vendor",
                    "invoice_number",
                    "invoice_date",
                    "total",
                    "filename",
                    "approved_by",
                    "approved_at",
                    "status",
                ]
            ],
            width="stretch",
            hide_index=True,
        )
    else:
        st.caption("No approvals recorded.")
else:
    st.info("Choose a PDF, JPG, or PNG invoice to begin.")
