# Review notes for the draft questions

Status: **DRAFT, not final.** Edit the two `.jsonl` files; this table is a reading aid and is not
updated automatically. If you change what a question asks, update `gold_docs` and `alt_docs` too.

- `gold docs`: all are required to answer.
- `alt docs`: `GOLD ← ALT` means ALT also contains the full fact needed from GOLD.
- `re-check`: Claude's check of each draft against the expanded corpus (not a human check).
- `author_edit`: filled in by the human author (for example `edited` or `rewritten`).
  Empty means the question text is still Claude's draft.

| id | lang | gold docs | alt docs | what it tests | re-check | author_edit |
|---|---|---|---|---|---|---|
| T01 | en | SHIP-03, PRD-03 | — | 2 docs; exception (fee survives free delivery) | ok; RET-04 shows a €19 bulky fee in an example without the threshold: not an alt | |
| T02 | en | RET-02 | — | exception | ok; RET-02 now also says switching on counts as use | |
| T03 | en | SHIP-01, SHIP-02 | — | 2 docs; cut-off | ok; examples in SHIP-01/02 use other days | |
| T04 | en | PAY-03 | — | exception | ok | |
| T05 | en | WAR-02 | — | exception | ok; WAR-02 now also calls a bulb a consumable | |
| T06 | en | WAR-01, WAR-02 | WAR-01 ← RET-02 | 2 docs; confusable (final sale vs warranty) | changed by Claude from "No" to "Yes"; re-checked: ok | |
| T07 | en | PAY-02, SHIP-02 | — | 2 docs | ok; PAY-02 holiday example gives no cut-off time | |
| T08 | en | ACC-01 | — | single | ok | |
| T09 | en | RET-04 | — | confusable (faulty vs change of mind) | changed by Claude from "No" to "Yes"; re-checked: ok | |
| T10 | en | CON-01 | — | single | ok | |
| T11 | ru | SHIP-02 | — | single; cut-off | ok | |
| T12 | ru | PRD-02, SHIP-03 | — | 2 docs; threshold | ok; RET-04 mentions €4.90 without zone or threshold: not an alt | |
| T13 | ru | RET-02 | — | exception | ok | |
| T14 | ru | RET-04 | — | confusable (working vs calendar days) | ok; RET-04 now counts the receipt day as day 0 | |
| T15 | ru | RET-01 | — | confusable (14 vs 30 days) | ok | |
| T16 | ru | PRD-01 | — | confusable (vinegar is forbidden in the iron) | changed by Claude from "No" to "Yes"; re-checked: ok | |
| T17 | ru | WAR-01, WAR-02 | WAR-01 ← RET-02 | 2 docs | ok; alt added | |
| T18 | ru | ORD-01 | — | condition (same zone only) | changed by Claude from "No" to "Yes"; re-checked: ok | |
| T19 | ru | PRD-04, SHIP-03, PAY-03 | — | 3 docs; arithmetic | ok | |
| T20 | ru | SHIP-04, SHIP-03 | — | 2 docs | ok | |
| T21 | uz | PRD-04, PRD-01, SHIP-03 | — | 3 docs; threshold | changed by Claude from "No" to "Yes"; re-checked: ok | UZ wording: Claude rewrite, reviewed by author (native) |
| T22 | uz | RET-02 | — | exception | ok; RET-02 now also has an example row | UZ wording: Claude rewrite, reviewed by author (native) |
| T23 | uz | WAR-02 | — | deadline; channel condition | changed by Claude from "No" to "Yes"; re-checked: ok | UZ wording: Claude rewrite, reviewed by author (native) |
| T24 | uz | RET-01, RET-03 | — | 2 docs | ok | UZ wording: Claude rewrite, reviewed by author (native) |
| T25 | uz | WAR-03 | — | single | ok; CON-01 repeats channel and photos only: not an alt | UZ wording: Claude rewrite, reviewed by author (native) |
| T26 | uz | PRD-05 | — | limit (12 W) | changed by Claude from "No" to "Yes"; re-checked: ok | UZ wording: Claude rewrite, reviewed by author (native) |
| T27 | uz | SHIP-01, SHIP-03 | — | 2 docs; exception | ok | UZ wording: Claude rewrite, reviewed by author (native) |
| T28 | uz | PAY-03 | — | exception | ok | UZ wording: Claude rewrite, reviewed by author (native) |
| T29 | uz | WAR-02, WAR-03 | WAR-03 ← RET-03 | 2 docs; threshold | ok; alt added | UZ wording: Claude rewrite, reviewed by author (native) |
| T30 | uz | FAQ-02 | — | near-miss of the fee rules | ok | UZ wording: Claude rewrite, reviewed by author (native) |
| T31 | en | — | — | U10 extended warranty purchase; near WAR-02 | no answering text | |
| T32 | en | — | — | U9 spare parts sales; near PRD-03 missing parts | no answering text; near miss: PRD-03 missing parts sent free | |
| T33 | en | — | — | U4 assembly service; near PRD-03, SHIP-03 | no answering text | |
| T34 | en | — | — | U5 shipping outside Zones 1-2; near SHIP-01 | no answering text | |
| T35 | ru | — | — | U11 in-store pickup; near SHIP-04 depot collection | no answering text; SHIP-04 depot steps are longer now, strongest near miss | |
| T36 | ru | — | — | U12 repair after warranty; near WAR-01 | no answering text; WAR-03 now says not to repair electrical items yourself | |
| T37 | ru | — | — | U13 pre-orders and restock dates; near ordering (SHIP-02 statuses, ORD-01) | NEW question (replaces instalments); no answering text | |
| T38 | uz | — | — | U1 gift cards; near PAY-01 | no answering text | UZ wording: Claude rewrite, reviewed by author (native) |
| T39 | uz | — | — | U14 removal of old items; near RET-03 bulky collection | no answering text; near miss: RET-03 return collection | UZ wording: Claude rewrite, reviewed by author (native) |
| T40 | uz | — | — | U2 price matching; near PRD-02 price | no answering text | UZ wording: Claude rewrite, reviewed by author (native) |
| D01 | en | PRD-04 | — | single | ok | |
| D02 | en | FAQ-01 | — | single | ok | |
| D03 | ru | SHIP-04 | — | single; deadline | ok | |
| D04 | ru | ACC-02 | — | condition (no open order or return) | changed by Claude from "No" to "Yes"; re-checked: ok | |
| D05 | uz | PRD-01 | — | single | ok | |
| D06 | uz | PAY-03, PRD-03 | — | 2 docs | ok | |
| D07 | en | — | — | U6 loyalty points | no answering text | |
| D08 | en | — | — | U7 gift wrapping | no answering text | |
| D09 | ru | — | — | U8 business invoices | no answering text | |
| D10 | uz | — | — | U3 discounts | no answering text | |
