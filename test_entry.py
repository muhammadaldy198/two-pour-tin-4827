import os
import re
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal

import main

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(HERE, "main.py")

EXPECTED = (
    "Two-Pour Solid Tin, inspired by La Vie Est Belle: mix this afternoon, wear it tonight.\n"
    "Kit: 0.1g scale, dropper, 30g tin, cup over simmering water, skin-safe oils.\n"
    "1. Melt beeswax 7.50g + jojoba oil 18.00g.\n"
    "2. Off heat, stir in base and heart: praline 1.20g, vanilla 0.90g, tonka bean 0.60g, "
    "patchouli 0.30g, iris 0.30g, jasmine 0.30g, orange blossom 0.30g.\n"
    "3. Tin on the zeroed scale: pour until it reads 20.00g.\n"
    "4. Wait ~3 min, until the cup's edge clouds (hot wax burns off top notes). "
    "Stir in top notes blackcurrant 0.30g + pear 0.30g; pour over.\n"
    "Total 30.00g (15%): top swipes fruity, deeper ones praline.\n"
    "5. Set 2 hours; wear tonight. Lid on to macerate; it rounds out by day 3.\n"
    "Patch-test: swipe a little inside your elbow first and wait an hour; "
    "don't use it if skin itches or reddens."
)


def run_main(out_path=None, out_dir=None):
    env = {k: v for k, v in os.environ.items()
           if k not in ("ENTRY_OUTPUT", "MAKEFUN_OUTPUT_DIR")}
    if out_path:
        env["ENTRY_OUTPUT"] = out_path
    if out_dir:
        env["MAKEFUN_OUTPUT_DIR"] = out_dir
    return subprocess.run([sys.executable, "-P", "-s", MAIN], cwd="/", env=env,
                          capture_output=True, check=True)


class EntryTest(unittest.TestCase):
    def test_exact_text(self):
        self.assertEqual(main.LINE, EXPECTED)

    def test_gate_and_target(self):
        self.assertTrue(1 <= len(main.LINE) <= 800)
        self.assertTrue(740 <= len(main.LINE) <= 795, len(main.LINE))
        self.assertFalse(main.LINE.endswith("\n"))

    def test_first_line_anchors(self):
        first = main.LINE.split("\n")[0]
        self.assertIn("Two-Pour Solid Tin", first)
        self.assertIn("wear it tonight", first)
        self.assertIn("La Vie Est Belle", first)

    def test_rubric_anchors(self):
        # C4: mixing and maceration steps; C2: top notes named as such.
        self.assertIn("Lid on to macerate", main.LINE)
        self.assertIn("top notes blackcurrant 0.30g + pear 0.30g", main.LINE)
        self.assertIn("stir in base and heart", main.LINE)
        self.assertIn("Total 30.00g (15%)", main.LINE)
        with self.assertRaises(ValueError):
            main.validate(main.LINE.replace(" to macerate", ""))
        with self.assertRaises(ValueError):
            main.validate(main.LINE.replace("top notes blackcurrant", "blackcurrant"))

    def test_all_notes_and_carriers(self):
        for name in main.NOTES + main.CARRIERS:
            self.assertRegex(main.LINE, re.escape(name) + r" \d+\.\d\dg")
        self.assertEqual(len(main.NOTES), 9)

    def test_gram_math(self):
        grams = {n: Decimal(g) for n, g in main.INGREDIENTS}
        self.assertEqual(sum(grams.values()), Decimal("30.00"))
        fragrance = sum(grams[n] for n in main.NOTES)
        self.assertEqual(fragrance, Decimal("4.50"))
        self.assertEqual(fragrance / Decimal("30.00"), Decimal("0.15"))
        self.assertTrue(all(g >= Decimal("0.30") for g in grams.values()))
        # Two-pour split: cup after step 2 minus first pour, plus top notes.
        top = grams["blackcurrant"] + grams["pear"]
        cup = sum(grams.values()) - top
        self.assertEqual(cup - Decimal("20.00") + top, Decimal("10.00"))
        # Every gram figure in the text is an ingredient, the pour, or the total.
        found = re.findall(r"(\d+\.\d\d)g", main.LINE)
        self.assertEqual(len(found), len(main.INGREDIENTS) + 2)

    def test_ends_on_single_patch_test(self):
        self.assertTrue(main.LINE.endswith(main.PATCH_TEST))
        self.assertEqual(main.LINE.count("Patch-test"), 1)
        self.assertNotIn("24 hours", main.LINE)

    def test_stock_absence(self):
        low = main.LINE.lower()
        for bad in ("14 days", "two weeks", "spray", "alcohol", "atomizer",
                    "doctor", "allerg"):
            self.assertNotIn(bad, low)
        # No alternative ingredients ("X or Y") anywhere in the recipe body.
        body = main.LINE[: -len(main.PATCH_TEST)].lower()
        self.assertNotIn(" or ", body)

    def test_validate_rejects_broken(self):
        with self.assertRaises(ValueError):
            main.validate(main.LINE + "\n")
        with self.assertRaises(ValueError):
            main.validate(main.LINE.replace("pear 0.30g", "pear 0.40g"))
        with self.assertRaises(ValueError):
            main.validate(main.LINE + " Enjoy!")
        with self.assertRaises(ValueError):
            main.validate("x" * 801)
        with self.assertRaises(ValueError):
            main.validate(main.LINE.replace("wait an hour", "wait 24 hours"))
        with self.assertRaises(ValueError):
            main.validate(main.LINE.replace("jojoba oil 18.00g",
                                            "jojoba oil 18.00g or almond oil"))

    def test_deterministic_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a", "entry.txt"), os.path.join(d, "b", "entry.txt")
            ra, rb = run_main(out_path=a), run_main(out_path=b)
            with open(a, "rb") as fa, open(b, "rb") as fb:
                ba, bb = fa.read(), fb.read()
            self.assertEqual(ba, bb)
            self.assertEqual(ba, EXPECTED.encode("utf-8"))
            self.assertEqual(ra.stdout, ba)
            self.assertEqual(rb.stdout, ba)

    def test_makefun_output_dir(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "nested")
            run_main(out_dir=out)
            with open(os.path.join(out, "entry.txt"), "rb") as f:
                self.assertEqual(f.read(), EXPECTED.encode("utf-8"))


if __name__ == "__main__":
    unittest.main()
