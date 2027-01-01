import csv
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import etsy_listing_doctor as eld

COLS = ["TITLE", "DESCRIPTION", "PRICE", "CURRENCY_CODE", "QUANTITY",
        "TAGS", "MATERIALS", "SKU", "IMAGE1", "IMAGE2", "IMAGE3",
        "IMAGE4"]
DESC = ("Handmade stoneware mug glazed in deep blue, holds 350 ml. "
        "Each piece is thrown and fired in our small studio. "
        "Dishwasher and microwave safe. We ship within 3 business "
        "days with tracking, delivery usually 2 to 5 days. Returns "
        "accepted within 30 days if it arrives damaged.")
TAGS13 = ("mug gift,handmade mug,ceramic coffee cup,coffee lover gift,"
          "housewarming gift,kitchen gift idea,studio pottery,"
          "small batch made,birthday gift idea,tea lover gift,"
          "artisan homeware,blue ceramic mug,gift for her")
BASE = {
    "TITLE": "Blue Stoneware Mug Handmade Ceramic Coffee Cup Gift",
    "DESCRIPTION": DESC, "PRICE": "24.99", "CURRENCY_CODE": "USD",
    "QUANTITY": "12", "TAGS": TAGS13, "MATERIALS": "stoneware,glaze",
    "SKU": "MUG-BLU",
    "IMAGE1": "https://img.example.com/1.jpg",
    "IMAGE2": "https://img.example.com/2.jpg",
    "IMAGE3": "https://img.example.com/3.jpg",
    "IMAGE4": "https://img.example.com/4.jpg",
}
OPTS = {"min_tags": 13, "min_images": 3, "min_title": 40,
        "min_description": 200, "low_stock": 1, "copy_tag_min": 3,
        "verbose": True, "max_examples": 3}


def codes_for(rows, opts=None):
    records = []
    for i, row in enumerate(rows, start=2):
        rec = {"_row": i, "_images": []}
        for col in COLS:
            if col.startswith("IMAGE"):
                rec["_images"].append(row.get(col, ""))
            else:
                for field, spellings in eld.FIELD_HEADERS.items():
                    if col.lower() in spellings:
                        rec[field] = row.get(col, "")
        records.append(rec)
    findings = eld.audit(records, opts or OPTS)
    return [f.code for f in findings], findings


def one(**over):
    row = dict(BASE)
    row.update(over)
    return codes_for([row])[0]


class TestParsing(unittest.TestCase):
    def test_money_plain(self):
        self.assertEqual(eld.parse_money("24.99"),
                         (Decimal("24.99"), None))

    def test_money_blank(self):
        self.assertEqual(eld.parse_money(""), (None, None))

    def test_money_comma_decimal(self):
        self.assertEqual(eld.parse_money("9,99")[1], "comma_decimal")

    def test_money_thousands(self):
        self.assertEqual(eld.parse_money("1,234.56")[1],
                         "thousands_separator")

    def test_money_symbol(self):
        self.assertEqual(eld.parse_money("$9.99")[1], "currency_symbol")

    def test_split_list(self):
        self.assertEqual(eld.split_list("a, b ,,c"), ["a", "b", "c"])

    def test_split_list_blank(self):
        self.assertEqual(eld.split_list(""), [])

    def test_normalize(self):
        self.assertEqual(eld.normalize("Blue Mug! 2026"),
                         "blue mug 2026")


class TestTitleDescription(unittest.TestCase):
    def test_base_is_clean(self):
        self.assertEqual(one(), [])

    def test_missing_title(self):
        self.assertIn("missing_title", one(TITLE=""))

    def test_title_too_long(self):
        self.assertIn("title_too_long", one(TITLE="Word " * 40))

    def test_title_at_140_ok(self):
        title = ("Handmade ceramic mug " * 7)[:140].strip()
        self.assertLessEqual(len(title), 140)
        self.assertNotIn("title_too_long", one(TITLE=title))

    def test_title_too_short(self):
        self.assertIn("title_too_short", one(TITLE="Mug"))

    def test_title_keyword_stuffing(self):
        codes = one(TITLE="Candle candle candle soy wax gift home")
        self.assertIn("title_keyword_stuffing", codes)

    def test_title_repeated_twice_ok(self):
        codes = one(TITLE="Ceramic mug and travel mug handmade gift")
        self.assertNotIn("title_keyword_stuffing", codes)

    def test_title_all_caps(self):
        codes = one(TITLE="HANDMADE CERAMIC MUG GIFT FOR COFFEE LOVERS")
        self.assertIn("title_all_caps", codes)

    def test_title_whitespace(self):
        codes = one(TITLE="Blue  Stoneware Mug Handmade Ceramic Cup Gift")
        self.assertIn("title_whitespace", codes)

    def test_title_separator_heavy(self):
        codes = one(TITLE="Mug | Ceramic | Blue | Gift | Coffee | Tea | Home")
        self.assertIn("title_separator_heavy", codes)

    def test_missing_description(self):
        self.assertIn("missing_description", one(DESCRIPTION=""))

    def test_description_too_short(self):
        self.assertIn("description_too_short",
                      one(DESCRIPTION="Nice mug, ships fast."))

    def test_description_no_shipping(self):
        desc = "Handmade stoneware mug. " * 12
        self.assertIn("description_no_shipping", one(DESCRIPTION=desc))

    def test_description_with_delivery_ok(self):
        desc = ("Handmade stoneware mug, delivery in a week. " * 6)
        self.assertNotIn("description_no_shipping",
                         one(DESCRIPTION=desc))


class TestPriceQuantity(unittest.TestCase):
    def test_invalid_price_comma(self):
        self.assertIn("invalid_price", one(PRICE="9,99"))

    def test_missing_price(self):
        self.assertIn("missing_price", one(PRICE=""))

    def test_zero_price(self):
        self.assertIn("nonpositive_price", one(PRICE="0"))

    def test_negative_price(self):
        self.assertIn("nonpositive_price", one(PRICE="-5.00"))

    def test_price_too_many_decimals(self):
        self.assertIn("price_too_many_decimals", one(PRICE="24.999"))

    def test_price_two_decimals_ok(self):
        self.assertNotIn("price_too_many_decimals", one(PRICE="24.99"))

    def test_invalid_currency(self):
        self.assertIn("invalid_currency", one(CURRENCY_CODE="US"))

    def test_missing_currency(self):
        self.assertIn("missing_currency", one(CURRENCY_CODE=""))

    def test_decimal_quantity(self):
        self.assertIn("invalid_quantity", one(QUANTITY="4.00"))

    def test_negative_quantity(self):
        self.assertIn("negative_quantity", one(QUANTITY="-2"))

    def test_zero_quantity(self):
        self.assertIn("zero_quantity_active", one(QUANTITY="0"))

    def test_low_stock(self):
        self.assertIn("low_stock", one(QUANTITY="1"))

    def test_quantity_two_ok(self):
        self.assertNotIn("low_stock", one(QUANTITY="2"))

    def test_blank_quantity_ok(self):
        codes = one(QUANTITY="")
        self.assertNotIn("invalid_quantity", codes)
        self.assertNotIn("zero_quantity_active", codes)


class TestTags(unittest.TestCase):
    def test_too_many_tags(self):
        self.assertIn("too_many_tags", one(TAGS=TAGS13 + ",extra tag"))

    def test_exactly_13_ok(self):
        self.assertNotIn("too_many_tags", one())

    def test_tag_too_long(self):
        tags = TAGS13.replace("mug gift",
                              "a very long tag phrase here")
        self.assertIn("tag_too_long", one(TAGS=tags))

    def test_tag_at_20_ok(self):
        tags = TAGS13.replace("mug gift", "12345678901234567890")
        self.assertNotIn("tag_too_long", one(TAGS=tags))

    def test_tag_at_21_fails(self):
        tags = TAGS13.replace("mug gift", "123456789012345678901")
        self.assertIn("tag_too_long", one(TAGS=tags))

    def test_duplicate_tags_case_insensitive(self):
        tags = TAGS13.replace("handmade mug", "MUG GIFT")
        self.assertIn("duplicate_tags", one(TAGS=tags))

    def test_unused_tag_slots(self):
        self.assertIn("unused_tag_slots", one(TAGS="mug gift,blue mug"))

    def test_no_tags_unused(self):
        self.assertIn("unused_tag_slots", one(TAGS=""))

    def test_tag_repeated_word(self):
        tags = TAGS13.replace("mug gift", "printable printable")
        self.assertIn("tag_repeated_word", one(TAGS=tags))

    def test_tags_all_single_word(self):
        codes = one(TAGS="mug,ceramic,blue,gift,coffee,tea")
        self.assertIn("tags_all_single_word", codes)

    def test_title_words_all_in_tags(self):
        codes = one(TITLE="Blue mug",
                    TAGS="blue mug,ceramic mug,coffee cup")
        self.assertIn("title_words_all_in_tags", codes)

    def test_min_tags_option(self):
        opts = dict(OPTS, min_tags=5)
        row = dict(BASE, TAGS="a tag,b tag,c tag,d tag,e tag")
        codes, _ = codes_for([row], opts)
        self.assertNotIn("unused_tag_slots", codes)


class TestMaterialsSkuImages(unittest.TestCase):
    def test_missing_materials(self):
        self.assertIn("missing_materials", one(MATERIALS=""))

    def test_duplicate_materials(self):
        self.assertIn("duplicate_materials",
                      one(MATERIALS="clay,Clay,glaze"))

    def test_missing_sku(self):
        self.assertIn("missing_sku", one(SKU=""))

    def test_scientific_notation_sku(self):
        self.assertIn("scientific_notation_sku", one(SKU="7.89E+12"))

    def test_normal_sku_ok(self):
        self.assertNotIn("scientific_notation_sku", one(SKU="MUG-1"))

    def test_no_images(self):
        codes = one(IMAGE1="", IMAGE2="", IMAGE3="", IMAGE4="")
        self.assertIn("no_images", codes)

    def test_few_images(self):
        codes = one(IMAGE2="", IMAGE3="", IMAGE4="")
        self.assertIn("few_images", codes)

    def test_three_images_ok(self):
        self.assertNotIn("few_images", one(IMAGE4=""))

    def test_invalid_image_url(self):
        self.assertIn("invalid_image_url", one(IMAGE1="photo.jpg"))

    def test_image_not_https(self):
        codes = one(IMAGE1="http://img.example.com/1.jpg")
        self.assertIn("image_not_https", codes)

    def test_duplicate_images(self):
        codes = one(IMAGE2="https://img.example.com/1.jpg")
        self.assertIn("duplicate_images", codes)


class TestCrossListing(unittest.TestCase):
    def test_duplicate_title(self):
        a = dict(BASE)
        b = dict(BASE, SKU="MUG-RED")
        codes, _ = codes_for([a, b])
        self.assertIn("duplicate_title", codes)

    def test_duplicate_title_case_insensitive(self):
        a = dict(BASE)
        b = dict(BASE, SKU="MUG-RED", TITLE=BASE["TITLE"].upper())
        codes, _ = codes_for([a, b])
        self.assertIn("duplicate_title", codes)

    def test_duplicate_sku(self):
        a = dict(BASE)
        b = dict(BASE, TITLE="Red Stoneware Mug Handmade Ceramic Cup")
        codes, _ = codes_for([a, b])
        self.assertIn("duplicate_sku", codes)

    def test_duplicate_description(self):
        a = dict(BASE)
        b = dict(BASE, SKU="MUG-RED",
                 TITLE="Red Stoneware Mug Handmade Ceramic Cup")
        codes, _ = codes_for([a, b])
        self.assertIn("duplicate_description", codes)

    def test_copy_pasted_tag_set(self):
        rows = []
        for i in range(3):
            rows.append(dict(
                BASE, SKU="SKU-%d" % i,
                TITLE="Handmade Ceramic Item Number %d Gift Piece" % i,
                DESCRIPTION=DESC + " Variant %d." % i))
        codes, _ = codes_for(rows)
        self.assertIn("copy_pasted_tag_set", codes)

    def test_two_same_tag_sets_ok(self):
        rows = []
        for i in range(2):
            rows.append(dict(
                BASE, SKU="SKU-%d" % i,
                TITLE="Handmade Ceramic Item Number %d Gift Piece" % i,
                DESCRIPTION=DESC + " Variant %d." % i))
        codes, _ = codes_for(rows)
        self.assertNotIn("copy_pasted_tag_set", codes)

    def test_distinct_listings_clean(self):
        a = dict(BASE)
        b = dict(BASE, SKU="TOTE-1",
                 TITLE="Linen Tote Bag Reusable Shopping Bag Pocket",
                 DESCRIPTION=DESC.replace("mug", "tote"),
                 TAGS=("tote bag gift,linen tote,market bag,"
                       "reusable bag,beach tote,book tote,teacher "
                       "gift,farmers market,eco bag,carry bag,"
                       "weekend tote,handmade bag,shopping tote"))
        codes, _ = codes_for([a, b])
        self.assertEqual(codes, [])


class TestTopTags(unittest.TestCase):
    def test_tag_on_four_of_five_listings_counts_four(self):
        rows = [{"tags": tags} for tags in [
            "Shared Tag,alpha", "shared tag,beta", "SHARED TAG,gamma",
            "Shared Tag,delta", "other tag,epsilon"]]
        top = eld.compute_top_tags(rows)
        self.assertEqual(top[0], {"tag": "shared tag", "count": 4})

    def test_tags_compare_case_insensitively(self):
        rows = [{"tags": tags} for tags in
                ["Mug Gift", "mug gift", "MUG GIFT"]]
        self.assertEqual(eld.compute_top_tags(rows),
                         [{"tag": "mug gift", "count": 3}])

    def test_repeated_tag_in_one_listing_counts_once(self):
        rows = [{"tags": "mug gift,Mug Gift,other tag"}]
        by_tag = {e["tag"]: e["count"]
                  for e in eld.compute_top_tags(rows)}
        self.assertEqual(by_tag["mug gift"], 1)

    def test_tie_order_is_alphabetical(self):
        rows = [{"tags": tags} for tags in [
            "banana tag,shared tag", "apple tag,shared tag",
            "banana tag", "apple tag"]]
        top = eld.compute_top_tags(rows)
        self.assertEqual([e["tag"] for e in top],
                         ["apple tag", "banana tag", "shared tag"])
        self.assertEqual([e["count"] for e in top], [2, 2, 2])

    def test_top_tags_ranked_by_count_descending(self):
        rows = [{"tags": tags} for tags in [
            "rare tag,common tag", "common tag", "lonely tag"]]
        top = eld.compute_top_tags(rows)
        self.assertEqual(top[0], {"tag": "common tag", "count": 2})

    def test_top_tags_limit_and_empty(self):
        rows = [{"tags": "a tag,b tag,c tag"}]
        self.assertEqual(len(eld.compute_top_tags(rows, limit=2)), 2)
        self.assertEqual(eld.compute_top_tags([]), [])
        self.assertEqual(eld.compute_top_tags([{"tags": ""}]), [])

    def test_summary_includes_top_tags(self):
        records = [{"_row": i + 2, "_images": [], "price": "1.00",
                    "currency": "USD", "tags": tags}
                   for i, tags in enumerate(
                       ["Shared Tag", "shared tag", "SHARED TAG",
                        "Shared Tag", "other tag"])]
        summary = eld.summarize(records, [])
        self.assertEqual(summary["top_tags"][0],
                         {"tag": "shared tag", "count": 4})

    def test_existing_findings_unchanged(self):
        self.assertEqual(one(), [])
        self.assertEqual(one(SKU=""), ["missing_sku"])


class TestCli(unittest.TestCase):
    def run_cli(self, rows, extra=None, cols=None):
        cols = cols or COLS
        with tempfile.NamedTemporaryFile(
                "w", suffix=".csv", delete=False, newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=cols)
            writer.writeheader()
            for row in rows:
                writer.writerow({c: row.get(c, "") for c in cols})
            path = fh.name
        try:
            out = io.StringIO()
            with redirect_stdout(out):
                code = eld.main([path] + (extra or []))
            return code, out.getvalue()
        finally:
            os.unlink(path)

    def shared_tag_rows(self):
        variants = ["Shared Tag", "shared tag", "SHARED TAG", "Shared Tag"]
        rows = []
        for i in range(5):
            shared = variants[i] if i < 4 else "Solo Tag"
            tags = [shared] + ["tag%02d%02d word%02d" % (i, j, j)
                               for j in range(12)]
            rows.append(dict(
                BASE, SKU="SKU-%d" % i,
                TITLE="Handmade Ceramic Item Number %d Gift Piece" % i,
                DESCRIPTION=DESC + " Variant %d." % i,
                TAGS=",".join(tags)))
        return rows

    def test_clean_exit_zero(self):
        code, text = self.run_cli([BASE])
        self.assertEqual(code, 0)
        self.assertIn("Health score: 100/100", text)

    def test_error_exit_one(self):
        code, _ = self.run_cli([dict(BASE, PRICE="0")])
        self.assertEqual(code, 1)

    def test_warning_exit_zero_default(self):
        code, _ = self.run_cli([dict(BASE, SKU="")])
        self.assertEqual(code, 0)

    def test_warning_strict_exit_one(self):
        code, _ = self.run_cli([dict(BASE, SKU="")], ["--strict"])
        self.assertEqual(code, 1)

    def test_fail_on_never(self):
        code, _ = self.run_cli([dict(BASE, PRICE="0")],
                               ["--fail-on", "never"])
        self.assertEqual(code, 0)

    def test_json_output(self):
        code, text = self.run_cli([BASE], ["--json"])
        data = json.loads(text)
        self.assertEqual(data["summary"]["listings"], 1)
        self.assertEqual(data["summary"]["tag_slots_used"], 13)
        self.assertEqual(data["findings"], [])

    def test_top_tags_json(self):
        code, text = self.run_cli(self.shared_tag_rows(), ["--json"])
        data = json.loads(text)
        self.assertEqual(data["summary"]["top_tags"][0],
                         {"tag": "shared tag", "count": 4})
        self.assertEqual(data["top_tags"], data["summary"]["top_tags"])
        self.assertEqual(data["findings"], [])

    def test_top_tags_text(self):
        code, text = self.run_cli(self.shared_tag_rows())
        self.assertIn("Top tags:", text)
        shared_line = [line for line in text.splitlines()
                       if "shared tag" in line][0]
        self.assertIn("4", shared_line)
        self.assertIn("4 listings", shared_line)

    def test_csv_format(self):
        code, text = self.run_cli([dict(BASE, PRICE="0")],
                                  ["--format", "csv"])
        self.assertIn("nonpositive_price", text)

    def test_missing_file_exit_two(self):
        with redirect_stderr(io.StringIO()):
            code = eld.main(["/nonexistent/listings.csv"])
        self.assertEqual(code, 2)

    def test_wrong_file_exit_two(self):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".csv", delete=False) as fh:
            fh.write("a,b\n1,2\n")
            path = fh.name
        try:
            with redirect_stderr(io.StringIO()):
                code = eld.main([path])
            self.assertEqual(code, 2)
        finally:
            os.unlink(path)

    def test_lowercase_headers_accepted(self):
        cols = [c.lower() for c in COLS]
        row = {c.lower(): v for c, v in BASE.items()}
        code, text = self.run_cli([row], cols=cols)
        self.assertEqual(code, 0)

    def test_out_file(self):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".csv", delete=False, newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=COLS)
            writer.writeheader()
            writer.writerow({c: BASE.get(c, "") for c in COLS})
            path = fh.name
        out_path = path + ".txt"
        try:
            code = eld.main([path, "--out", out_path])
            self.assertEqual(code, 0)
            with open(out_path) as fh:
                self.assertIn("etsy-listing-doctor", fh.read())
        finally:
            os.unlink(path)
            os.unlink(out_path)

    def test_currency_sums_not_mixed(self):
        a = dict(BASE)
        b = dict(BASE, SKU="MUG-EUR", CURRENCY_CODE="EUR",
                 TITLE="Red Stoneware Mug Handmade Ceramic Cup Gift",
                 DESCRIPTION=DESC + " Red glaze.")
        code, text = self.run_cli([a, b], ["--json"])
        data = json.loads(text)
        self.assertEqual(data["summary"]["currency_price_sums"],
                         {"EUR": "24.99", "USD": "24.99"})

    def test_health_score_floor(self):
        rows = [dict(BASE, PRICE="0", TITLE="", SKU="S%d" % i)
                for i in range(5)]
        code, text = self.run_cli(rows, ["--json"])
        data = json.loads(text)
        self.assertGreaterEqual(data["summary"]["health_score"], 0)

    def test_renewal_fee_two_sold_out_listings(self):
        rows = [dict(BASE, QUANTITY="0"),
                dict(BASE, QUANTITY="0", SKU="MUG-RED",
                     TITLE="Red Stoneware Mug Handmade Ceramic Cup Gift",
                     DESCRIPTION=DESC.replace("blue", "red"))]
        code, text = self.run_cli(rows, ["--renewal-fee", "0.20"])
        self.assertIn("Renewal cost: 0.40 USD", text)
        self.assertIn("2 flagged listings at 0.20 each", text)

    def test_renewal_fee_duplicate_title_counts_each_listing(self):
        rows = [dict(BASE), dict(BASE, SKU="MUG-RED")]
        code, text = self.run_cli(rows, ["--renewal-fee", "0.20"])
        self.assertIn("Renewal cost: 0.40 USD", text)
        self.assertIn("2 flagged listings at 0.20 each", text)

    def test_renewal_fee_both_codes_counted_once(self):
        rows = [dict(BASE, QUANTITY="0"),
                dict(BASE, QUANTITY="0", SKU="MUG-RED")]
        code, text = self.run_cli(rows, ["--renewal-fee", "0.20"])
        self.assertIn("Renewal cost: 0.40 USD", text)

    def test_renewal_fee_unflagged_adds_nothing(self):
        code, text = self.run_cli([BASE], ["--renewal-fee", "0.20"])
        self.assertEqual(code, 0)
        self.assertIn("Renewal cost: 0.00", text)
        self.assertIn("0 flagged listings", text)

    def test_renewal_fee_off_by_default_text(self):
        code, text = self.run_cli([dict(BASE, QUANTITY="0")])
        self.assertNotIn("Renewal cost", text)

    def test_renewal_fee_off_by_default_json(self):
        code, text = self.run_cli([dict(BASE, QUANTITY="0")], ["--json"])
        summary = json.loads(text)["summary"]
        self.assertNotIn("renewal_fee", summary)
        self.assertNotIn("renewal_cost_by_currency", summary)

    def test_renewal_fee_json_summary(self):
        rows = [dict(BASE, QUANTITY="0"),
                dict(BASE, QUANTITY="0", SKU="MUG-RED",
                     TITLE="Red Stoneware Mug Handmade Ceramic Cup Gift",
                     DESCRIPTION=DESC.replace("blue", "red"))]
        code, text = self.run_cli(rows, ["--json",
                                         "--renewal-fee", "0.20"])
        summary = json.loads(text)["summary"]
        self.assertEqual(summary["renewal_fee"], "0.20")
        self.assertEqual(summary["renewal_flagged_listings"], 2)
        self.assertEqual(summary["renewal_cost_by_currency"],
                         {"USD": "0.40"})
        self.assertEqual(summary["renewal_counts_by_currency"],
                         {"USD": 2})

    def test_renewal_fee_mixed_currencies_not_summed(self):
        rows = [dict(BASE, QUANTITY="0"),
                dict(BASE, QUANTITY="0", SKU="MUG-EUR",
                     CURRENCY_CODE="EUR",
                     TITLE="Red Stoneware Mug Handmade Ceramic Cup Gift",
                     DESCRIPTION=DESC.replace("blue", "red"))]
        code, text = self.run_cli(rows, ["--json",
                                         "--renewal-fee", "0.20"])
        summary = json.loads(text)["summary"]
        self.assertEqual(summary["renewal_flagged_listings"], 2)
        self.assertEqual(summary["renewal_cost_by_currency"],
                         {"EUR": "0.20", "USD": "0.20"})

    def test_renewal_fee_arg_validation(self):
        self.assertEqual(eld.renewal_fee_arg("0.20"), Decimal("0.20"))
        self.assertEqual(eld.renewal_fee_arg("0"), Decimal("0"))
        for bad in ("abc", "-1", "NaN", "Infinity"):
            with self.subTest(bad=bad):
                with self.assertRaises(eld.argparse.ArgumentTypeError):
                    eld.renewal_fee_arg(bad)

    def test_renewal_fee_invalid_cli_exit_two(self):
        with redirect_stderr(io.StringIO()), \
                self.assertRaises(SystemExit) as caught:
            self.run_cli([BASE], ["--renewal-fee=abc"])
        self.assertEqual(caught.exception.code, 2)


def write_csv(rows, cols=None):
    cols = cols or COLS
    fh = tempfile.NamedTemporaryFile(
        "w", suffix=".csv", delete=False, newline="")
    writer = csv.DictWriter(fh, fieldnames=cols)
    writer.writeheader()
    for row in rows:
        writer.writerow({c: row.get(c, "") for c in cols})
    fh.close()
    return fh.name


class TestDiff(unittest.TestCase):
    def make_row(self, sku, title, price="24.99", qty="12", tags=None):
        row = dict(BASE)
        row.update({"SKU": sku, "TITLE": title, "PRICE": price,
                    "QUANTITY": qty, "TAGS": tags or TAGS13})
        return row

    def to_records(self, rows):
        path = write_csv(rows)
        try:
            records, _ = eld.load_rows(path)
        finally:
            os.unlink(path)
        return records

    def diff(self, old_rows, new_rows):
        return eld.diff_rows(self.to_records(old_rows),
                             self.to_records(new_rows))

    def test_added_and_removed(self):
        old = [self.make_row("SKU-1", "Alpha Mug Handmade Ceramic Gift")]
        new = [self.make_row("SKU-2", "Beta Mug Handmade Ceramic Gift")]
        diff = self.diff(old, new)
        self.assertEqual(diff["counts"]["added"], 1)
        self.assertEqual(diff["counts"]["removed"], 1)
        self.assertEqual(diff["added"][0]["sku"], "SKU-2")
        self.assertEqual(diff["removed"][0]["sku"], "SKU-1")

    def test_price_change_matched_by_sku(self):
        old = [self.make_row("SKU-1", "Alpha Mug Handmade Ceramic Gift")]
        new = [self.make_row("SKU-1", "Alpha Mug Handmade Ceramic Gift",
                             price="29.99")]
        diff = self.diff(old, new)
        self.assertEqual(diff["counts"]["changed"], 1)
        change = diff["changed"][0]["changes"][0]
        self.assertEqual(change["field"], "price")
        self.assertEqual(change["old"], "24.99")
        self.assertEqual(change["new"], "29.99")

    def test_quantity_title_tags_changes(self):
        old = [self.make_row("SKU-1", "Alpha Mug Handmade Ceramic Gift")]
        new = [self.make_row("SKU-1", "Beta Mug Handmade Ceramic Gift",
                             qty="3", tags=TAGS13 + ",extra tag")]
        diff = self.diff(old, new)
        fields = sorted(c["field"] for c in diff["changed"][0]["changes"])
        self.assertEqual(fields, ["quantity", "tags", "title"])

    def test_title_fallback_without_sku(self):
        old = [self.make_row("", "Alpha Mug Handmade Ceramic Gift")]
        new = [self.make_row("", "alpha mug handmade ceramic gift",
                             price="30.00")]
        diff = self.diff(old, new)
        self.assertEqual(diff["counts"]["changed"], 1)
        self.assertEqual(diff["counts"]["added"], 0)
        self.assertEqual(diff["counts"]["removed"], 0)

    def test_unchanged_listing(self):
        old = [self.make_row("SKU-1", "Alpha Mug Handmade Ceramic Gift")]
        new = [self.make_row("SKU-1", "Alpha Mug Handmade Ceramic Gift")]
        diff = self.diff(old, new)
        self.assertEqual(diff["counts"]["unchanged"], 1)
        self.assertEqual(diff["counts"]["changed"], 0)

    def test_sku_match_preferred_over_title(self):
        # Same title but different SKU is not a match for the SKU row.
        old = [self.make_row("SKU-1", "Alpha Mug Handmade Ceramic Gift")]
        new = [self.make_row("SKU-2", "Alpha Mug Handmade Ceramic Gift")]
        diff = self.diff(old, new)
        self.assertEqual(diff["counts"]["added"], 1)
        self.assertEqual(diff["counts"]["removed"], 1)


class TestDiffCli(unittest.TestCase):
    def run_cli(self, new_rows, old_rows, extra):
        new_path = write_csv(new_rows)
        old_path = write_csv(old_rows)
        try:
            out = io.StringIO()
            with redirect_stdout(out):
                code = eld.main([new_path, "--diff", old_path] + extra)
            return code, out.getvalue()
        finally:
            os.unlink(new_path)
            os.unlink(old_path)

    def test_json_diff_block(self):
        old = [dict(BASE)]
        new = [dict(BASE, PRICE="29.99")]
        code, text = self.run_cli(new, old, ["--json"])
        data = json.loads(text)
        self.assertIn("diff", data)
        self.assertEqual(data["diff"]["counts"]["changed"], 1)
        change = data["diff"]["changed"][0]["changes"][0]
        self.assertEqual(change["field"], "price")
        self.assertEqual(change["old"], "24.99")
        self.assertEqual(change["new"], "29.99")

    def test_text_diff_section(self):
        old = [dict(BASE)]
        new = [dict(BASE, PRICE="29.99")]
        code, text = self.run_cli(new, old, [])
        self.assertIn("Diff vs", text)
        self.assertIn("price: 24.99 -> 29.99", text)

    def test_no_diff_flag_json_unchanged(self):
        path = write_csv([BASE])
        try:
            out = io.StringIO()
            with redirect_stdout(out):
                eld.main([path, "--json"])
            data = json.loads(out.getvalue())
            self.assertNotIn("diff", data)
            self.assertEqual(sorted(data.keys()),
                             ["findings", "summary", "tool", "top_tags", "version"])
        finally:
            os.unlink(path)

    def test_missing_diff_file_exit_two(self):
        path = write_csv([BASE])
        try:
            with redirect_stderr(io.StringIO()):
                code = eld.main([path, "--diff", "/nonexistent/old.csv"])
            self.assertEqual(code, 2)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
