# Questions and Assumptions

## Questions asked

### What does “subtotal” mean?

For this prototype, the taxable printed subtotal is used after discounts.
Gross-before-discount is a separate field. The working formula is:

`gross_before_discount - discount = taxable subtotal`.

### How should shipping be handled?

Shipping is extracted separately (0 if none). The clerk selects whether shipping
is separate or already included in line amounts. When unclear, it remains a
review signal.

### How should discounts and line amounts relate?

The current prototype can distinguish discounts already reflected in printed
line amounts from discounts applied separately. It should not reapply discounts
that are already in the line amounts.

### How should rounding be handled?

Rounding is separate. The final check is:

`taxable subtotal + tax + rounding = total`.

## Questions I'd still ask the council

- What invoice layouts, currencies, tax regimes, and document formats are in scope?
- Which fields are mandatory for approval, and can missing optional fields remain?
- What exactly is “safe to approve”: all checks passed, or separate delegated
  thresholds and supplier/payment controls?
- How should discounts be presented and identified across council suppliers?
- What is the canonical vendor identity and permitted aliases?
- Is duplicate detection scoped to vendor plus invoice number, vendor/amount/date,
  council department, payment period, or another rule?
- How long should invoice history and uploaded documents be retained?
- Are documents sent to third-party AI allowed, including operational and free-tier
  data-use terms?
- What audit fields, user roles, and approval separation are required?
- What is the procedure and escalation route when extraction or arithmetic fails?
- What is the numeric tolerance for rounding and foreign-currency transactions?
- Should staff be allowed to edit extracted fields and, if so, what evidence or
  audit trail is required?

## Assumptions carried forward

- This is a prototype, not a payment or authorization system.
- No login or payment integration is included.
- Clerk approval is a local recorded confirmation, not council authorization.
- SQLite and uploaded document handling are local/prototype mechanisms.
- 1-penny/tolerated-decimal policy is not a council policy and may need adjustment.
- Free-hosted storage is not assumed durable.
- Fake data only is included.
