# Corpus size

Words: body text only (no front matter or disclaimer lines); a word is a whitespace-separated token
containing a letter or digit. Tokens: `intfloat/multilingual-e5-base` tokenizer, body only, without
special tokens (`tokenizers` 0.23.3).

Chunk counts are an **estimate**: whole `##` sections packed greedily up to the limit, with no
overlap and no heading-path or `passage: ` prefix. The real chunker is written in Stage 2.

| doc | words | tokens | est. chunks @300 | est. chunks @500 |
|---|---:|---:|---:|---:|
| ACC-01 | 404 | 563 | 3 | 2 |
| ACC-02 | 414 | 563 | 3 | 2 |
| CON-01 | 413 | 586 | 2 | 2 |
| FAQ-01 | 408 | 520 | 2 | 2 |
| FAQ-02 | 423 | 543 | 2 | 2 |
| ORD-01 | 456 | 576 | 2 | 2 |
| PAY-01 | 447 | 572 | 2 | 2 |
| PAY-02 | 418 | 560 | 3 | 2 |
| PAY-03 | 436 | 646 | 3 | 2 |
| PRD-01 | 486 | 718 | 4 | 2 |
| PRD-02 | 516 | 819 | 4 | 2 |
| PRD-03 | 477 | 783 | 4 | 2 |
| PRD-04 | 480 | 718 | 3 | 2 |
| PRD-05 | 460 | 674 | 3 | 2 |
| RET-01 | 451 | 661 | 3 | 2 |
| RET-02 | 512 | 725 | 3 | 2 |
| RET-03 | 486 | 725 | 3 | 2 |
| RET-04 | 452 | 751 | 3 | 2 |
| SHIP-01 | 426 | 611 | 3 | 2 |
| SHIP-02 | 457 | 698 | 3 | 2 |
| SHIP-03 | 420 | 732 | 3 | 2 |
| SHIP-04 | 528 | 753 | 3 | 2 |
| WAR-01 | 413 | 602 | 3 | 2 |
| WAR-02 | 455 | 729 | 3 | 2 |
| WAR-03 | 439 | 549 | 2 | 2 |
| **total (25)** | **11277** | **16377** | **72** | **50** |
