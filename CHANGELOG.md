# Changelog

## Unreleased

* `--renewal-fee AMOUNT` (off by default): reports the
  per-cycle renewal cost of listings flagged
  `zero_quantity_active` or `duplicate_title`, each
  listing counted once even if flagged by both. The
  fee is a plain user-supplied amount in the listing
  currency (never hard-coded) and totals are per
  currency, never summed across. Without the flag
  the output is unchanged. Text reports a line such
  as `Renewal cost: 0.40 USD (2 flagged listings at
  0.20 each)`; JSON adds `renewal_fee`,
  `renewal_flagged_listings`,
  `renewal_cost_by_currency` and
  `renewal_counts_by_currency` to the summary.
* `--diff OLD.csv` compares the audit file against an
  older listings download. Listings match by SKU when
  present, else by normalised title; the report lists
  listings added, removed, and changed in price,
  quantity, title or tags with old and new values.
  Text output gains a diff section, JSON a `diff`
  block; running without `--diff` is unchanged and
  the diff never affects the exit code.
* Report: shop-wide top tags. The text report lists
  the ten tags carried by the most listings and the
  JSON report gains a `top_tags` list in the summary
  (and at the top level). Tags compare
  case-insensitively, a tag repeated inside one
  listing counts once for that listing, and ties
  break alphabetically. Findings are unchanged.

## 1.0.0 - 2026-12-12

Initial release.

* Offline audit of one Etsy listings CSV download
  (EtsyListingsDownload.csv, active listings, one row
  per listing). Header matching is case-insensitive;
  TITLE, PRICE and TAGS are required, anything else
  is rejected with exit 2, so an orders download
  fails loudly instead of auditing nonsense. Any
  IMAGE1 to IMAGE10 style columns are read.
* Errors: missing title, title over 140 characters,
  missing description, invalid, missing or
  non-positive price, invalid currency, decimal or
  negative quantity, more than 13 tags, a tag over
  20 characters, duplicate tags, duplicate title,
  duplicate SKU, duplicate listing ID, scientific
  notation SKU, no images, invalid image URL.
* Warnings: unused tag slots, repeated word inside
  one tag, all single-word tags, every title keyword
  already in the tags, short title, title keyword
  stuffing (a content word three or more times),
  all-caps title, title whitespace, separator-heavy
  title, short description, description with no
  shipping or delivery mention, duplicate
  description, few images, http image URL, duplicate
  images, missing or duplicate materials, missing
  SKU, zero quantity in the active download, low
  stock, copy-pasted tag set on 3 or more listings,
  missing currency, price with more than two decimal
  places.
* Report: listings, health score (100 minus (100
  times errors plus 20 times warnings) divided by
  listings, floored at 0), tag slot usage, image
  totals, price range and per-currency price sums
  (never summed across), top five fix codes,
  findings grouped by code with row, listing, message
  and fix hint.
* Flags: `--format text|json|csv`, `--json`,
  `--check`, `--strict`, `--fail-on
  error|warning|never`, `--min-tags` (default 13),
  `--min-images` (default 3), `--min-title` (default
  40), `--min-description` (default 200),
  `--low-stock` (default 1), `--copy-tag-min`
  (default 3), `--verbose`, `--max-examples`,
  `--out`. Exit codes 0 clean at the fail level, 1
  findings at or above it, 2 file or usage error.
* Samples: `samples/clean.csv` (2 listings, health
  100, 26 of 26 tag slots, exit 0),
  `samples/warnings-only.csv` (0 errors, 7
  warnings), `samples/sample.csv` (5 listings, 10
  errors, 20 warnings, 49 of 65 tag slots used).
* Judgment calls: Etsy's hard limits (13 tags, 20
  characters per tag, 140 character title) are
  errors, softer quality bars are warnings with
  flags; title stuffing fires at three repeats, not
  two; the shipping check is a presence check for
  "ship" or "deliver"; duplicate titles and
  descriptions compare normalised, SKUs compare
  exactly; copy-pasted tag sets warn at 3 or more
  listings; zero quantity warns because the download
  is active listings only; no fee or profit maths,
  the download carries no cost data.
* Zero dependencies, Python 3.9 or newer. 79 tests.
