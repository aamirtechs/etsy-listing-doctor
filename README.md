# etsy-listing-doctor

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/aamirtechs/etsy-listing-doctor/blob/main/LICENSE) [![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/aamirtechs/etsy-listing-doctor/issues)

A zero-dependency Python CLI that audits the Etsy
listings CSV download offline: Shop Manager, Settings,
Options, Download Data, Currently for Sale Listings.
One row per active listing, checked against Etsy's own
limits and the quality basics buyers actually see:
unused tag slots, tags Etsy refuses, thin titles and
descriptions, missing photos, SKUs and materials,
duplicate titles and copy-pasted tag sets.

Etsy gives every listing 13 tags of 20 characters, a
140 character title and 10 photos. Most shops use a
fraction of that budget, and nothing in Shop Manager
lists the waste across the whole shop at once. The
usual audit is a spreadsheet with helper columns, or
a hosted checker you upload the catalog to. This tool
runs on your own machine, in CI, or inside a listing
service batch script, with no account, no API key
and no network.

Use it before a shop audit, a seasonal relisting
pass, a migration to Shopify, or handing a seller the
fix list for a paid listing cleanup.

## Install

Requires Python 3.9 or newer. No dependencies
beyond the standard library.

```bash
pip install etsy-listing-doctor
```

Or run it straight from the source checkout:

```bash
python3 etsy_listing_doctor.py samples/sample.csv
```

## Usage

```bash
# Audit a listings download (exit 1 if any error is found)
python3 etsy_listing_doctor.py EtsyListingsDownload.csv

# CI gate: fail on warnings too
python3 etsy_listing_doctor.py EtsyListingsDownload.csv --strict

# Relax the quality bars for a first pass
python3 etsy_listing_doctor.py EtsyListingsDownload.csv --min-tags 10 --min-images 2

# Machine-readable findings for a fixing spreadsheet
python3 etsy_listing_doctor.py EtsyListingsDownload.csv --format csv --out findings.csv
python3 etsy_listing_doctor.py EtsyListingsDownload.csv --json

# Per-cycle renewal cost of sold-out and duplicate listings
python3 etsy_listing_doctor.py EtsyListingsDownload.csv --renewal-fee 0.20

# Compare two monthly backups into a change log
python3 etsy_listing_doctor.py EtsyListingsDownload.csv --diff EtsyListingsDownload-old.csv
```

`--diff` matches listings by SKU when present, else by
normalised title, and reports listings added, removed,
and changed in price, quantity, title or tags. Text
output gains a diff section, JSON a `diff` block with
per-field old and new values; the diff never changes
the exit code or the audit findings.

| Flag | Default | Meaning |
| --- | --- | --- |
| `csv_file` | required | Etsy listings CSV path |
| `--format text\|json\|csv` | `text` | Report format; csv is one finding per row |
| `--json` | off | Shortcut for `--format json` |
| `--check` | off | CI gate: exit 1 when any error is found |
| `--strict` | off | Exit 1 on warnings as well as errors |
| `--fail-on error\|warning\|never` | `error` | Fail level; `--strict` and `--check` override it |
| `--min-tags N` | `13` | Warn below this many tags |
| `--min-images N` | `3` | Warn below this many images |
| `--min-title N` | `40` | Warn on titles shorter than this |
| `--min-description N` | `200` | Warn on descriptions shorter than this |
| `--low-stock N` | `1` | Warn at or below this quantity |
| `--copy-tag-min N` | `3` | Identical tag sets on this many listings warn |
| `--renewal-fee AMOUNT` | off | Per-listing renewal fee in the listing currency; report the per-cycle cost of `zero_quantity_active` and `duplicate_title` listings |
| `--verbose` | off | Show every finding, not just examples |
| `--max-examples N` | `3` | Example findings per check code in text mode |
| `--out FILE` | stdout | Write the report to a file |
| `--diff OLD.csv` | off | Compare against an older download: listings added, removed, and changed in price, quantity, title or tags |

Exit codes: 0 clean at the fail level, 1 findings at
or above the fail level, 2 file or usage error
(missing file, or missing TITLE, PRICE or TAGS
columns, so the file is not a listings download; an
orders download lands here). Header matching is
case-insensitive, so TITLE and Title both work, and
any IMAGE1 to IMAGE10 style columns are read.

## What it checks

Errors, things Etsy rejects, drops or cannot sell:

* `missing_title`, `title_too_long` (over 140
  characters).
* `missing_description`.
* `invalid_price` (currency symbol, thousands comma,
  comma decimal), `missing_price`,
  `nonpositive_price`.
* `invalid_currency`.
* `invalid_quantity` (including spreadsheet decimals
  like 4.00), `negative_quantity`.
* `too_many_tags` (over 13; Etsy drops the rest),
  `tag_too_long` (over 20 characters; Etsy refuses
  the tag), `duplicate_tags` (case-insensitive).
* `duplicate_title`, `duplicate_sku`,
  `duplicate_listing_id`.
* `scientific_notation_sku`: a SKU a spreadsheet
  rewrote as 7.89E+12.
* `no_images`, `invalid_image_url`.

Warnings, budget left on the table:

* `unused_tag_slots`: fewer than 13 tags, with the
  count of search phrases given away.
* `tag_repeated_word`, `tags_all_single_word`
  (buyers search in phrases),
  `title_words_all_in_tags` (both budgets buying the
  same phrases).
* `title_too_short`, `title_keyword_stuffing` (a word
  three or more times), `title_all_caps`,
  `title_whitespace`, `title_separator_heavy`.
* `description_too_short`, `description_no_shipping`
  (no shipping or delivery mention, the top
  pre-purchase question), `duplicate_description`.
* `few_images` (under 3 of the 10 allowed),
  `image_not_https`, `duplicate_images`.
* `missing_materials`, `duplicate_materials`,
  `missing_sku`.
* `zero_quantity_active` (sold out in the active
  download, still taking renewal fees), `low_stock`.
* `copy_pasted_tag_set`: the identical tag set on 3
  or more listings.
* `missing_currency`, `price_too_many_decimals`.

The report also prints tag slot usage across the
shop, image totals, price range and per-currency
price sums (never summed across currencies), a
health score (100 minus (100 times errors plus 20
times warnings) divided by listings, floored at 0),
the top ten tags by number of listings carrying
each one, the top five fix codes, and findings
grouped by code with row number, listing label,
message and fix hint. JSON gains the same ranking
as a `top_tags` list of `{"tag": ..., "count": ...}`
entries in the summary and at the top level.
With `--renewal-fee AMOUNT` it also prints the
per-cycle renewal cost of the listings flagged
`zero_quantity_active` or `duplicate_title`, counted
once per listing and totalled per currency. The fee
is a plain user-supplied amount in the listing
currency; it is never hard-coded, and without the
flag the output is unchanged.

## Example

`samples/sample.csv` is a seeded download:
5 listings with seeded problems.

```bash
python3 etsy_listing_doctor.py samples/sample.csv
echo $?
```

Real captured output:

```text
etsy-listing-doctor 1.0.0
Listings: 5
Health score: 0/100
Errors: 10  Warnings: 20
Tag slots used: 49 of 65 (3 listings use all 13)
Images: 10 total, 1 listings with none
Prices: 24.99 to 32.50 (per currency sums below, never summed across)
  USD             82.48  (3 listings)

Top tags:
  artisan homeware     3 listings
  birthday gift idea   3 listings
  ceramic tableware    3 listings
  coffee lover gift    3 listings
  housewarming gift    3 listings
  kitchen gift idea    3 listings
  small batch made     3 listings
  studio pottery       3 listings
  tea lover gift       3 listings
  mug for her          2 listings

Top fixes:
  description_too_short x2
  description_no_shipping x2
  unused_tag_slots x2
  few_images x2
  title_too_short x1

Findings:
[ERROR] duplicate_sku x1
  row 2 MUG-BLU: SKU 'MUG-BLU' is used by 2 listings (rows 2, 4)
    fix: Give each listing its own SKU.
[ERROR] duplicate_tags x1
  row 3 Mug: Duplicate tag(s) waste slots: mug
    fix: Replace each duplicate with a new search phrase.
[ERROR] duplicate_title x1
  row 2 blue stoneware mug handmade ceramic coffee cup g: Title is used by 2 listings (rows 2, 4); they compete with each other in search
    fix: Differentiate titles by size, colour or recipient.
[ERROR] invalid_currency x1
  row 3 Mug: Currency 'US' is not a three letter code
    fix: Use an ISO code like USD, EUR or GBP.
[ERROR] invalid_price x1
  row 3 Mug: Price '9,99' is not a plain number (comma decimal)
    fix: Write prices as plain decimals like 24.99.
[ERROR] invalid_quantity x1
  row 5 HANDMADE CANDLE CANDLE CANDLE SOY WAX GIFT: Quantity '2.00' is not a whole number
    fix: Quantities are whole units; check for a spreadsheet decimal like 4.00.
[ERROR] no_images x1
  row 5 HANDMADE CANDLE CANDLE CANDLE SOY WAX GIFT: Listing has no image URLs in the download
    fix: Add photos; a listing without a photo cannot sell.
[ERROR] nonpositive_price x1
  row 5 HANDMADE CANDLE CANDLE CANDLE SOY WAX GIFT: Price is 0.00; a live listing cannot be free or negative
    fix: Set a real price or deactivate the listing.
[ERROR] scientific_notation_sku x1
  row 5 HANDMADE CANDLE CANDLE CANDLE SOY WAX GIFT: SKU '7.89E+12' looks like a number a spreadsheet rewrote in scientific notation
    fix: Restore the original SKU as text.
[ERROR] tag_too_long x1
  row 3 Mug: Tag 'ceramic mug for coffee lovers who love big mugs' is 47 characters; Etsy refuses tags over 20
    fix: Shorten the tag to 20 characters or split it into two tags.
[WARNING] description_no_shipping x2
  row 3 Mug: Description never mentions shipping or delivery time
    fix: State processing and shipping times; this is the top pre-purchase question.
  row 5 HANDMADE CANDLE CANDLE CANDLE SOY WAX GIFT: Description never mentions shipping or delivery time
    fix: State processing and shipping times; this is the top pre-purchase question.
[WARNING] description_too_short x2
  row 3 Mug: Description is 9 characters (under 200)
    fix: Add sizing, materials, care, shipping time and returns in plain lines.
  row 5 HANDMADE CANDLE CANDLE CANDLE SOY WAX GIFT: Description is 85 characters (under 200)
    fix: Add sizing, materials, care, shipping time and returns in plain lines.
[WARNING] few_images x2
  row 3 Mug: Listing has 1 image(s); Etsy allows 10 and buyers compare angles and scale
    fix: Add detail, scale and in-use photos.
  row 4 Blue Stoneware Mug Handmade Ceramic Coffee Cup G: Listing has 2 image(s); Etsy allows 10 and buyers compare angles and scale
    fix: Add detail, scale and in-use photos.
[WARNING] unused_tag_slots x2
  row 3 Mug: Only 4 of 13 tag slots are used; 9 search phrases are given away
    fix: Fill every slot with a distinct buyer phrase.
  row 5 HANDMADE CANDLE CANDLE CANDLE SOY WAX GIFT: Only 6 of 13 tag slots are used; 7 search phrases are given away
    fix: Fill every slot with a distinct buyer phrase.
[WARNING] duplicate_description x1
  row 2 handmade stoneware mug glazed in deep blue holds: The same description is used by 2 listings (rows 2, 4)
    fix: Tailor each description to the item; identical copy confuses buyers and search.
[WARNING] duplicate_materials x1
  row 4 Blue Stoneware Mug Handmade Ceramic Coffee Cup G: Duplicate material(s): stoneware
    fix: List each material once.
[WARNING] image_not_https x1
  row 3 Mug: Image URL is http, not https: http://img.example.com/only.jpg
    fix: Use the https URL so browsers do not block the photo.
[WARNING] low_stock x1
  row 4 Blue Stoneware Mug Handmade Ceramic Coffee Cup G: Quantity is 1 (low stock limit 1); one sale renews the listing and may sell it out
    fix: Restock or raise the quantity if more can be made.
[WARNING] missing_materials x1
  row 3 Mug: Listing lists no materials
    fix: Materials help buyers and Etsy's filters; add them.
[WARNING] missing_sku x1
  row 3 Mug: Listing has no SKU; stock and migration matching then depend on the title
    fix: Give every listing a short stable SKU.
[WARNING] tags_all_single_word x1
  row 5 HANDMADE CANDLE CANDLE CANDLE SOY WAX GIFT: All 6 tags are single words; buyers search in phrases
    fix: Turn tags into two or three word phrases.
[WARNING] title_all_caps x1
  row 5 HANDMADE CANDLE CANDLE CANDLE SOY WAX GIFT: Title is mostly capital letters, which reads as shouting in search results
    fix: Use normal sentence or title case.
[WARNING] title_keyword_stuffing x1
  row 5 HANDMADE CANDLE CANDLE CANDLE SOY WAX GIFT: Title repeats candle three or more times; Etsy search does not reward repetition
    fix: Keep each keyword once and spend the space on new search phrases.
[WARNING] title_too_short x1
  row 3 Mug: Title is only 3 characters (under 40); most of the 140 character budget is unused
    fix: Add the words buyers search with: material, size, occasion, recipient.
[WARNING] title_words_all_in_tags x1
  row 3 Mug: Every title keyword is already in the tags; the two budgets buy the same phrases twice
    fix: Use title or tags for new phrases, not repeats.
[WARNING] zero_quantity_active x1
  row 3 Mug: Quantity is 0 in the active listings download; the listing is sold out but still taking renewal fees
    fix: Restock, deactivate, or switch to made to order.
```

Exit code: 1 (10 errors, 20 warnings, health 0/100,
49 of 65 tag slots used).

`samples/clean.csv` (2 listings) reports health
100/100, 0 errors, 0 warnings, 26 of 26 tag slots
used, exit 0, including under `--strict`.
`samples/warnings-only.csv` reports 0 errors and
7 warnings: exit 0 by default, exit 1 under
`--strict`.

## Judgment calls

* Etsy's hard limits are errors (13 tags, 20
  characters per tag, 140 character title) because
  Etsy drops or refuses the excess silently.
  Everything softer is a warning with a flag to tune
  it, because shops legitimately differ.
* Title keyword stuffing fires at three or more
  repeats of a content word; twice is normal English
  ("ceramic mug and travel mug") and passes.
* The shipping check looks for "ship" or "deliver"
  anywhere in the description. It is a presence
  check, not a quality judgment.
* Duplicate titles and descriptions compare after
  lowercasing and stripping punctuation, so case-only
  edits do not hide a duplicate. Duplicate SKUs
  compare exactly, because SKUs are identifiers.
* Copy-pasted tag sets warn at 3 or more listings by
  default; two similar listings sharing tags can be
  deliberate, a whole shop cannot.
* Top tags rank by listings carrying each tag, not
  total occurrences: tags compare case-insensitively
  and a tag repeated inside one listing counts once.
  Ties break alphabetically and the report shows
  the top ten.
* Quantity 0 warns rather than errors: the download
  covers active listings, so zero means sold out but
  still renewing, which is a money leak, not bad data.
* Prices are summed per currency for a shop overview
  and never across currencies. Renewal costs follow
  the same rule: `--renewal-fee` takes a plain
  user-supplied amount in the listing currency (the
  fee changes over time, so it is never hard-coded),
  each flagged listing counts once per cycle even if
  it is both sold out and a duplicate title, and
  totals stay per currency.

## Development

```bash
python3 -m unittest discover -s tests -v
```

109 tests, standard library only, covering money
parsing, title and description rules, tag boundaries
(13 tags, 20 and 21 character tags), shop-wide top
tags (counting, case-insensitive compare and tie
order), price and quantity rules, materials, SKU
and image checks, cross-listing duplicates, renewal
fee maths and its off state, and the CLI exit codes,
JSON, CSV, lowercase headers and `--out` paths.

## License

MIT. Copyright (c) 2026 Amir Hussain.
