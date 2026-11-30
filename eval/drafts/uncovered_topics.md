# Topics the corpus never mentions

**DRAFT.** This file is not part of the corpus and must never be indexed.

Rule: the corpus contains no statement about any topic below, not even a "we do not offer this".
Every unanswerable question comes from this list. "Nearest covered text" is what makes a near-miss
tempting; it must not answer the question.

The last column records Claude's re-read of the full expanded corpus, topic by topic, together with
a keyword search. It is not a proof and not a human check.

| # | Topic | Nearest covered text | Used by | Re-read after expansion |
|---|---|---|---|---|
| U1 | Gift cards and gift certificates | list of payment methods (PAY-01) | T38 | no statement found |
| U2 | Price matching | product prices (PRD-01..05) | T40 | no statement found |
| U3 | Discounts, student offers, promo codes | prices, clearance items (RET-02) | D10 | no statement found |
| U4 | Assembly or installation service | self-assembly guide and two-person lifting (PRD-03), bulky-item fee (SHIP-03) | T33 | no statement about anyone assembling for the customer |
| U5 | Shipping outside Zones 1 and 2 | zone definitions (SHIP-01) | T34 | no statement found; two sentences about the customer's location and time zone were removed before commit |
| U6 | Loyalty or reward points | account page features (ACC-02) | D07 | no statement found |
| U7 | Gift wrapping and gift messages | note with the order number in return parcels (RET-03) | D08 | no statement found |
| U8 | Business invoices, VAT or tax IDs | order number as proof of purchase and commercial-use exclusion (WAR-01), order confirmation contents (FAQ-01) | D09 | no statement found |
| U9 | Buying spare parts | missing parts sent free (PRD-03), changing a bulb (PRD-05) | T32 | nothing about buying any part from the company |
| U10 | Buying an extended warranty | free kettle extension by registration (WAR-02) | T31 | no statement found |
| U11 | Collecting an order from the company (in-store pickup) | collection from the carrier's depot after a missed delivery (SHIP-04, RET-01) | T35 | only the carrier's depot after a failed delivery; strongest near miss |
| U12 | Repair after the warranty has ended | warranty terms and claims (WAR-01, WAR-03), advice not to repair electrical items yourself (WAR-03) | T36 | no statement found |
| U13 | Pre-orders and restock dates | order statuses (SHIP-02) | T37 | no statement about stock or availability dates |
| U14 | Taking away or recycling old items | collection of returned bulky items (RET-03), unpacking advice (PRD-03) | T39 | no statement found |
| U15 | Paying in instalments or later | payment methods and one method per order (PAY-01, FAQ-01) | not used | no statement found; dropped because a reader could infer "no" from the payment rules |

Test uses U1, U2, U4, U5, U9, U10, U11, U12, U13, U14.
Dev uses U3, U6, U7, U8. No topic is shared between test and dev.
