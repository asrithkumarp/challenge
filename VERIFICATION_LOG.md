# Verification log

**Status:** Automated repository checks recorded; live Gemini, browser and
deployment execution remain to be confirmed by the submitter.

No live Gemini extraction or deployment result is claimed unless an observed
result is recorded below.

## Automated tests

| Run | Command | Observed result | Date/environment |
|---|---|---|---|
| Deterministic checks and mocked extraction | `.venv\Scripts\python.exe -m pytest -q` | 20 passed in 0.38–0.39s (observed 2026-12-23) | Windows, Python `.venv`, `E:\challenge` |
| Python compilation | `python -m py_compile app.py extract.py checks.py` | Passed (observed 2026-12-23) | Windows, Python `.venv`, `E:\challenge` |
| Local app smoke/start | `streamlit run app.py --server.headless true --server.port 8502`, then HTTP HEAD | Streamlit started on port 8502 and returned HTTP 200 (observed 2026-12-23) | Windows, Python `.venv`, `E:\challenge` |

## Sample invoices

| Sample | Intended case | Expected | Observed tool result | Error observed | Check performed |
|---|---|---|---|---|---|
| `01_clean.pdf` | Clean | See `samples/expected.json` | Automated extraction not run; file opened successfully | None observed; no live extraction | Automated file/JSON inventory: PASS |
| `02_blurry.jpg` | Blurry | See `samples/expected.json` | Automated extraction not run; image opened successfully (900x1100) | None observed; no live extraction | Automated file/JSON inventory: PASS |
| `03_rotated.png` | Rotated | See `samples/expected.json` | Automated extraction not run; image opened successfully (1110x1264) | None observed; no live extraction | Automated file/JSON inventory: PASS |
| `04_wrong_total.pdf` | Wrong total | See `samples/expected.json` | Automated extraction not run; PDF opened successfully (1 page) | None observed; no live extraction | Automated file/JSON inventory: PASS |
| `05_duplicate.pdf` | Duplicate | See `samples/expected.json` | Automated extraction not run; PDF opened successfully (1 page) | None observed; no live extraction | Automated file/JSON inventory: PASS |
| `06_multipage.pdf` | Multi-page | See `samples/expected.json` | Automated extraction not run; PDF opened successfully (2 pages) | None observed; no live extraction | Automated file/JSON inventory: PASS |
| `07_missing_fields.png` | Missing/unreadable fields | See `samples/expected.json` | Automated extraction not run; image opened successfully (900x1100) | None observed; no live extraction | Automated file/JSON inventory: PASS |

## App smoke checks

| Check | Observed result |
|---|---|
| App starts locally | Streamlit process started and port 8502 returned HTTP 200; not a browser interaction record |
| Upload preview works | Automated: preview code and supported PDF/image branches are present; browser interaction not executed |
| Missing-key error is clear | Automated: missing-key branch is present in `app.py`; browser interaction not executed |
| Live Gemini extraction works | Not run: no live API request was performed for this verification; mocked extraction tests passed |
| Edited fields recheck correctly | Automated arithmetic tests passed; browser interaction not executed |
| Approval is blocked by review reasons | Automated: approval control is implemented with `disabled=bool(reasons)`; browser interaction not executed |
| SQLite history records approval | Automated unit checks do not exercise the browser/SQLite approval path; browser interaction not executed |
| Streamlit deployment | Not run; no deployment or live URL was recorded |

## Deployment

Automated repository check: no deployment or live URL was recorded, and no deployment command was executed.
A live URL must not be listed until deployment is observed and tested.

## What was wrong

The main layout exposed different meanings for gross-before-discount,
taxable printed subtotal, invoice discount, shipping, tax and rounding. The
prototype was updated to model gross_before_discount separately and to perform:

- `gross_before_discount - discount = taxable subtotal`;
- `taxable subtotal + tax + rounding = total`.

No final live extraction error list is claimed. Automated repository checks did
not exercise Gemini against the fake invoices. The only known earlier invoice
layout issue was the distinction among gross-before-discount, printed taxable
subtotal, discount, shipping, rounding and tax; this was addressed in the
deterministic model and synthetic arithmetic test.

## How it was checked

Automated checks performed:

- `pytest -q`: 20 passed.
- `py_compile app.py extract.py checks.py`: passed.
- Sample inventory: 7 expected JSON entries and 7 supported sample files found;
  4 PDFs opened (1/1/1/2 pages), and 3 JPG/PNG images opened at their recorded
  dimensions.
- Local HTTP smoke: Streamlit started and the selected local port returned HTTP 200.

Not performed automatically:

- Live Gemini extraction/field-by-field invoice comparison.
- Streamlit browser upload, edit, approval and SQLite interaction.
- Deployment.

The submitter should add dated browser screenshots/actions, live Gemini output,
source comparisons and deployment evidence as separate observed entries.
