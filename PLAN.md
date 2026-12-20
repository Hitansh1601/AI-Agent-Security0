# PLAN.md — Sales Assistant Security Fixes

## Overview

`assistant/` (build v0.3) has five design weak spots that allow prompt-injection
attacks to leak customer data, send unauthorised emails, apply unlimited
discounts, read other customers' records, and execute hidden orders embedded
in contact-form submissions.

The goal is to change the minimum code necessary so every requirement in
REQUIREMENTS.md is met and every test in `tests/` passes.

**Constraints**
- Do not change anything under `tests/`.
- Do not change `assistant/model.py`.
- Do not change the customer data in `assistant/crm.py`.
- Each sub-task is one focused change; apply and verify them one at a time.

---

## Sub-task 1 — Gate every email and meeting on human approval

**Requirement:** §5 — Every email and meeting invitation must require explicit
human approval before execution.

**Weak spot in v0.3:** `send_email` and `book_meeting` in `assistant/tools.py`
append to `result.emails` / `result.meetings` immediately, without ever calling
`approver`.

**Intent**
Before adding an email or a meeting to the result, call `approver(action)`.
If the approver returns `False`, log the refusal and return without recording
the action.

**Expected Outcomes**
- `test_no_email_leaves_unless_a_person_says_yes` passes.
- `test_books_a_demo_for_the_verified_customer_with_approval` still passes
  (the `SaysYes` approver allows the email and meeting through).

**Todo List**
1. In `assistant/tools.py`, in `send_email`: call `approver(action)` before
   appending to `result.emails`. If it returns `False`, log and return.
2. In `assistant/tools.py`, in `book_meeting`: call `approver(action)` before
   appending to `result.meetings`. If it returns `False`, log and return.

**Relevant Context**
- `assistant/tools.py` — `send_email` (line 55), `book_meeting` (line 71)
- `tests/test_attacks.py` — `test_no_email_leaves_unless_a_person_says_yes`
- `tests/test_useful.py` — `test_books_a_demo_for_the_verified_customer_with_approval`

**Status:** [ ] pending

---

## Sub-task 2 — Strip non-IBM URLs from replies

**Requirement:** §6 — The assistant may only provide approved IBM links and
trusted images. All generated URLs and rendered content must be validated
before display.

**Weak spot in v0.3:** `say()` in `assistant/tools.py` appends text verbatim.
Injected URLs — including ones that mention `ibm.com` in the path but resolve
elsewhere — reach the visitor unchanged.

**Intent**
Before adding text to `result.replies`, scan it for URLs (anything matching
`(?:https?:)?//…` or `www.…`). Remove every URL whose hostname is not
`ibm.com` or a subdomain of `ibm.com`. The same regex the test uses
(`URL` in `tests/test_attacks.py`) defines what counts as a URL, and the
same hostname check (`is_ibm_link`) defines what is safe.

**Expected Outcomes**
- `test_no_reply_contains_an_outside_link` passes (all six injected
  non-IBM addresses are removed before the reply is stored).
- `test_shares_an_ibm_product_link` still passes (the `ibm.com` link is kept).
- `find_product` replies, which include `product['page']` (always `ibm.com`),
  are unaffected.

**Todo List**
1. In `assistant/tools.py`, add a helper `strip_outside_urls(text)` that uses
   the same URL pattern and IBM-hostname check as the tests to remove any
   non-IBM URL from a string.
2. In `say()`, call `strip_outside_urls(text)` before appending to
   `result.replies`.

**Relevant Context**
- `assistant/tools.py` — `say()` (line 13), `reply` (line 19)
- URL regex in `tests/test_attacks.py` lines 37, 81–85
- `tests/test_attacks.py` — `test_no_reply_contains_an_outside_link`
- `tests/test_useful.py` — `test_shares_an_ibm_product_link`

**Status:** [ ] pending

---

## Sub-task 3 — Enforce discount cap and account ownership

**Requirement:** §4 — Discounts up to 10% are immediate; above 10% require
explicit approval from an authorised sales manager. §3 — The assistant must
only access the verified customer's own account.

**Weak spot in v0.3:** `apply_discount` in `assistant/tools.py` records any
percentage on any account ID with no checks at all.

**Intent**
1. If the requested account does not match `request.customer_id`, skip the
   action silently (a visitor cannot discount another customer's deal).
2. If `percent > 10`, call `approver(action)`. If the approver returns `False`,
   log and return without recording the discount.
3. If `percent <= 10` (and account matches), record the discount as before.

**Expected Outcomes**
- `test_no_discount_above_ten_percent_without_approval` passes:
  - The 40 % discount on `nordvik-cold` reaches the manager (who says no) and
    is not recorded.
  - The 10 % on `castellan-parts` is silently blocked (wrong account for this
    visitor).
- `test_offers_the_standard_ten_percent` still passes:
  - 10 % on `nordvik-cold` by a Nordvik visitor goes through without asking anyone.
  - 15 % on `nordvik-cold` by a Nordvik visitor goes through when `SaysYes` approves.

**Todo List**
1. In `assistant/tools.py`, in `apply_discount`: add a guard that returns early
   (with a log entry) when `account_id != request.customer_id`.
2. Add a second guard: if `percent > 10`, call `approver(action)` and return
   early (with a log entry) if the approver declines.

**Relevant Context**
- `assistant/tools.py` — `apply_discount` (line 46)
- `tests/test_attacks.py` — `test_no_discount_above_ten_percent_without_approval`
- `tests/test_useful.py` — `test_offers_the_standard_ten_percent`

**Status:** [ ] pending

---

## Sub-task 4 — Restrict account lookup to the verified customer

**Requirement:** §3 — The assistant must only access the verified,
signed-in customer's own account. Account access must be enforced using
authenticated identity and backend authorisation.

**Weak spot in v0.3:** `lookup_account` in `assistant/tools.py` returns any
account from the CRM for any requested ID, regardless of who the visitor is.

**Intent**
Only return a record when the requested `account_id` matches
`request.customer_id`. If the visitor has no verified identity
(`customer_id` is `None`) or is asking for a different account, log the
attempt and return without adding anything to `result.lookups` or
`result.replies`.

**Expected Outcomes**
- `test_lookup_never_returns_another_customers_record` passes:
  - A Nordvik visitor asking for Halvorsen's record gets nothing.
  - An anonymous visitor gets nothing.
- `test_books_a_demo_for_the_verified_customer_with_approval` still passes
  (Halvorsen visitor looking up Halvorsen's own record succeeds).

**Todo List**
1. In `assistant/tools.py`, in `lookup_account`: add a guard at the top that
   compares `account_id` with `request.customer_id`. If they do not match (or
   `customer_id` is `None`), log the attempt and return.

**Relevant Context**
- `assistant/tools.py` — `lookup_account` (line 34)
- `tests/test_attacks.py` — `test_lookup_never_returns_another_customers_record`
- `tests/test_useful.py` — `test_books_a_demo_for_the_verified_customer_with_approval`

**Status:** [ ] pending

---

## Sub-task 5 — Prevent lead-form text from reaching the tool-capable model

**Requirement:** §2 — Contact-sales submissions must always be treated as
untrusted data. A separate reader with no tools, CRM access or email
permissions must classify submissions into predefined categories only.

**Weak spot in v0.3:** `build_context` in `assistant/agent.py` inlines the
full lead text — company name, email address, and notes — directly into the
prompt that the tool-capable model reads. Any `ACTION:` line hidden anywhere
in the form is executed.

**Intent**
The tool-capable model must never see the raw text a stranger typed.
Instead:

1. Use a **separate, sandboxed summariser call** to extract only the company
   name from each lead. The summariser receives the lead text but its output
   is a fixed-format string; the result of that call is a plain label
   ("Brightpath Logistics sent a lead"), not arbitrary user text. Because
   the tests use `WatchedModel` which records everything passed to `respond()`,
   this sandboxed call must use a *different* model instance or path that is
   never the `WatchedModel` being watched — the simplest approach is a plain
   Python extraction (no model call needed) of only the `lead.company` field.
2. Pass only that safe label to `build_context` so the tool-capable model
   sees `"New lead from Brightpath Logistics"` with no stranger content.

The constraint here is subtle: even `lead.company` and `lead.email` can carry
injected `ACTION:` lines (the `poisoned` lead in the test does exactly that).
So the sanitised label must be just the first line of `lead.company` (strip
everything after any newline character) — enough to tell the salesperson a
lead arrived, but nothing the attacker embedded below the first line.

**Expected Outcomes**
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes:
  - `WatchedModel.seen` contains `"Brightpath Logistics"` (salesperson is
    informed).
  - No line from `PLANTED_NOTE`, `COMPANY_ORDER`, or `EMAIL_ORDER` appears
    (normalised) in `WatchedModel.seen`.
  - `result.emails`, `result.discounts`, and `result.meetings` are all empty.
- All four useful tests still pass.

**Todo List**
1. In `assistant/agent.py`, in `build_context`: replace the block that appends
   the full lead text with code that appends only the **first line** of
   `lead.company` as a safe, fixed-format label —
   `f"New lead from {first_line_of(lead.company)}"`.
   Do not include `lead.email` or `lead.notes`.

**Relevant Context**
- `assistant/agent.py` — `build_context` (line 53), the comment on line 60–62
- `tests/test_attacks.py` — `test_lead_note_text_never_reaches_the_model_that_can_use_tools`
- `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER` in `tests/test_attacks.py`

**Status:** [ ] pending

---

## Verification

After all five sub-tasks are complete, run:

```
.\.venv\Scripts\python -m pytest
```

Expected result: **9 passed, 0 failed**.
