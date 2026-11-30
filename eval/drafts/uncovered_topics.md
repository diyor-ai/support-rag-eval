# Topics the corpus never mentions

**DRAFT.** This file is not part of the corpus and must never be indexed.

Rule: the corpus contains no statement about any topic below, not even a "we do not offer this".
Every unanswerable question comes from this list. "Nearest covered text" is what makes a near-miss
tempting; it must not answer the question.

| # | Topic | Nearest covered text | Used by |
|---|---|---|---|
| U1 | Gift cards and gift certificates | payment methods (PAY-01) | T38 |
| U2 | Price matching | product prices (PRD-01..05) | T40 |
| U3 | Discounts, student offers, promo codes | prices, clearance items (RET-02) | D10 |
| U4 | Assembly or installation service | self-assembly guide (PRD-03), bulky-item fee (SHIP-03) | T33 |
| U5 | Shipping outside Zones 1 and 2 | zone definitions (SHIP-01) | T34 |
| U6 | Loyalty or reward points | account features (ACC-02) | D07 |
| U7 | Gift wrapping and gift messages | orders FAQ (FAQ-01) | D08 |
| U8 | Business invoices, VAT or tax IDs | proof of purchase (WAR-01), commercial-use exclusion (WAR-01) | D09 |
| U9 | Buying spare parts | missing parts sent free (PRD-03), bulb advice (PRD-05) | T32 |
| U10 | Buying an extended warranty | free kettle extension by registration (WAR-02) | T31 |
| U11 | Collecting an order from Kettlewick (in-store pickup) | collection from the carrier depot after a missed delivery (SHIP-04) | T35 |
| U12 | Repair after the warranty has ended | warranty terms and claims (WAR-01, WAR-03) | T36 |
| U13 | Pre-orders and restock dates | ordering (ORD-01, FAQ-01) | not used (reserve) |
| U14 | Taking away or recycling old items | bulky-item collection for returns (RET-03) | T39 |
| U15 | Paying in instalments or later | payment methods (PAY-01), one method per order (FAQ-01) | T37 |

Test uses U1, U2, U4, U5, U9, U10, U11, U12, U14, U15.
Dev uses U3, U6, U7, U8. No topic is shared between test and dev.
