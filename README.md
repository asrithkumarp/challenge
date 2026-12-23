# Invoice Checker: Associate Developer Submission

## The problem, in my words

Council staff receive many supplier invoices and retype invoice data into a payment
system. Manual entry creates errors and duplicate payments can occur. Invoice
Checker provides a clerk-facing review workflow: upload a PDF or image, extract
candidate fields with Gemini, compare them with deterministic checks, edit
ambiguous values, review reasons, and record a human approval. It is an assistance
tool, not an authorization or payment system.

## Questions I asked (and the answers), and questions I'd still ask

See [QUESTIONS_AND_ASSUMPTIONS.md](QUESTIONS_AND_ASSUMPTIONS.md).

My working assumption is that “subtotal” means the taxable printed subtotal
after discount, and that gross before discount, discount, shipping, rounding,
and tax should be treated separately. This has not been confirmed by council
policy. Additional council-specific questions remain open, including production
duplicate scope and retained-history policy.

## Assumptions I made

- A single council user can operate without login for this prototype.
- A clerk can verify every extraction against the source document.
- No line should be treated as safe for payment solely because automated checks pass.
- Quantity x unit-price checks can catch conflicts with gross, but they cannot
  detect an incorrect printed line amount when quantity and unit price are
  internally consistent. Clerks must compare line amounts with the source.
- The prototype does not flag unusually old invoices (for example, a 2018
  invoice) without an additional council policy; date-age review is not included.
- Invoice dates use `YYYY-MM-DD` internally.
- SQLite is a prototype/local review-history store, not production accounting data.
- Free-hosted or Streamlit Cloud storage may be ephemeral.
- The Gemini model and free-tier limits can change; live availability must be checked.
- Fake invoices only are included in the repository.

## What I built and how to run it

### Requirements

- Python 3.11 recommended
- Gemini API key

### Local setup

```bat
cd /d E:\challenge
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Add `.streamlit/secrets.toml`:

```toml
GEMINI_API_KEY = "your-key-here"
```

Never commit this file. Run:

```bat
python -m streamlit run app.py
```

Alternatively set `GEMINI_API_KEY` in the environment.

### Main files

- `app.py`: Streamlit upload, preview, editing, checks, approval, and SQLite history.
- `extract.py`: Gemini PDF/JPG/PNG extraction and null-on-unreadable normalization.
- `checks.py`: Decimal-based validation and duplicate review signals.
- `samples/`: fake, reproducible test invoices and expected values.
- `tests/`: unit tests for deterministic checks and mocked extraction.

### Streamlit Cloud

1. Push this repository to GitHub.
2. In Streamlit Cloud choose the repository and `app.py`.
3. Under **App settings > Secrets**, add:

   ```toml
   GEMINI_API_KEY = "your-key-here"
   ```

4. Confirm the repository requirements and Python runtime are compatible.
5. Open the deployed app and upload only fake invoices.

Streamlit Cloud storage can be ephemeral and is unsuitable for authoritative or
audit-grade invoice history without an external durable database.

## How I checked it works

See [VERIFICATION_LOG.md](VERIFICATION_LOG.md). At the time of submission, this
README does not claim live Gemini or deployment results that were not observed.

Run automated tests:

```bat
.venv\Scripts\python.exe -m pytest -q
```

Samples can be regenerated:

```bat
.venv\Scripts\python.exe samples\generate_samples.py
```

## How I used AI tools

AI tools were used to draft code, reason about invoice arithmetic and ambiguous
layouts, identify SDK/API changes, and draft test/documentation structure.
Every submitted behavior was reviewed and adapted in this workspace; live Gemini
calls and test outcomes must be recorded honestly. The chat transcript/shared
link should be attached to the submission as requested.

## What I'd do next with more time

- Obtain council-approved invoice and approval policies.
- Use an external durable audit database and user identity.
- Add confidence/provenance for extracted fields and source-page references.
- Add invoice-level policy for gross, discounts, shipping, tax, and rounding.
- Improve duplicate matching and vendor canonicalization.
- Add document sanitization, malware checks, retention controls, and access logging.
- Add production extraction fallbacks and cost/rate-limit handling.
- Create end-to-end browser tests and representative real-layout tests.

