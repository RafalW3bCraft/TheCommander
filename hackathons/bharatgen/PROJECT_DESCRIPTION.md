# Project Description

Indian small businesses and repair shops receive supplier bills with subtotals, discounts, taxes, cash tendered, change and multiple similar-looking totals. A single OCR misread can silently corrupt bookkeeping. TheCommander Document Intelligence focuses on a measurable task: identify the **printed final payable/grand total** and decide whether it is safe to accept, needs human review, or should be withheld.

The application does not trust model confidence. It records the original document, raw Patram response, normalized value, evidence region, arithmetic checks, duplicate/injection warnings, automatic decision and human correction separately. Documents are untrusted data and can never authorize tools or external writes.

The design targets zero silent errors: when evidence is absent, unreadable, conflicting or arithmetically inconsistent, the system routes to REVIEW or ABSTAIN instead of inventing a value.
