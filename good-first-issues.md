# Good first issues

Seeded issues for new contributors. File each one on GitHub with
the `good first issue` and `help wanted` labels.

## 1. Add a tag phrase overlap report

Title: Report tag phrases shared across the whole shop

Description: The copy-pasted tag set check catches
identical sets, but shops also drift into using the
same five tags on every listing with small variations.
Add a shop-wide table of the most used tags with the
number of listings carrying each one, in text and
JSON, so a seller can see which phrases are doing all
the work and which listings never got their own tags.

Difficulty: Easy

Acceptance criteria: a fixture with a tag on 4 of 5
listings reports that tag with count 4; tags compare
case-insensitively; JSON gains a `top_tags` list;
existing findings are unchanged; tests cover the
counting and the tie order.

## 2. Check title and tag character budgets together

Title: Warn when title plus tags leave search budget unused

Description: A listing can pass the title length and
tag count checks separately while still wasting most
of its combined search budget, for example a 45
character title and 13 very short tags. Add a
`title_tag_budget` summary (title characters used of
140, tag characters used of 260) and warn when the
combined usage is under a `--min-budget-percent`
threshold, default off so current output is stable.

Difficulty: Easy

Acceptance criteria: with the flag set, a thin
listing warns with both usage numbers; without the
flag output is byte-identical to today; JSON summary
gains the budget fields either way; tests cover the
boundary.

## 3. Add a second-file diff mode

Title: Add a diff mode comparing two listing downloads

Description: Sellers download the listings file
monthly as a backup. Add a `--diff OLD.csv` flag that
matches listings by SKU when present, else by
normalised title, and reports listings added,
removed, and changed in price, quantity, title or
tags. That turns two backups into a change log
before a seasonal relisting pass.

Difficulty: Medium

Acceptance criteria: diffing the sample against the
clean file lists added and removed listings; a price
change on a matched SKU is reported with old and new
values; listings without SKU fall back to title
matching; JSON gains a `diff` block; running without
`--diff` is unchanged; tests cover each case.

## 4. Warn on renewal-fee waste

Title: Estimate monthly renewal cost of weak listings

Description: Every active listing costs a renewal
fee each cycle, including sold-out and duplicate
ones. Add a `--renewal-fee X` flag (off by default)
that totals the per-cycle cost of listings already
flagged `zero_quantity_active` or `duplicate_title`,
so the money leak is a number, not a feeling. Keep
the fee a plain user-supplied amount in the listing
currency; do not hardcode Etsy's current fee, it
changes.

Difficulty: Easy

Acceptance criteria: with `--renewal-fee 0.20` two
flagged listings report a 0.40 total with currency;
unflagged listings add nothing; without the flag
output is unchanged; README and CHANGELOG updated;
tests cover the maths and the off state.
