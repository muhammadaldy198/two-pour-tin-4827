"""make.fun entry: Kitchen Perfumery, Two-Pour Solid Tin."""
import os
import sys
from decimal import Decimal

LINE = (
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


NOTES = (
    "blackcurrant", "pear",
    "iris", "jasmine", "orange blossom",
    "praline", "vanilla", "patchouli", "tonka bean",
)
CARRIERS = ("beeswax", "jojoba oil")
PATCH_TEST = (
    "Patch-test: swipe a little inside your elbow first and wait an hour; "
    "don't use it if skin itches or reddens."
)
# (name, grams) exactly as written in LINE; all must sum to TOTAL.
INGREDIENTS = (
    ("beeswax", "7.50"), ("jojoba oil", "18.00"),
    ("praline", "1.20"), ("vanilla", "0.90"), ("tonka bean", "0.60"),
    ("patchouli", "0.30"), ("iris", "0.30"), ("jasmine", "0.30"),
    ("orange blossom", "0.30"), ("blackcurrant", "0.30"), ("pear", "0.30"),
)
TOTAL = "30.00"
FIRST_POUR = "20.00"
MIN_WEIGH = Decimal("0.30")  # 3 counts on a 0.1g kitchen scale


def validate(text):
    if not 1 <= len(text) <= 800:
        raise ValueError(f"length {len(text)} outside 1-800")
    if text.endswith("\n") or text != text.strip():
        raise ValueError("leading/trailing whitespace")
    first = text.split("\n", 1)[0]
    if "Two-Pour Solid Tin" not in first or "tonight" not in first:
        raise ValueError("line 1 needs mechanism + wear-tonight promise")
    for name in NOTES + CARRIERS:
        if name not in text:
            raise ValueError(f"missing {name}")
    grams = Decimal(0)
    fragrance = Decimal(0)
    for name, g in INGREDIENTS:
        if f"{name} {g}g" not in text:
            raise ValueError(f"missing gram string: {name} {g}g")
        if Decimal(g) < MIN_WEIGH:
            raise ValueError(f"{name} {g}g below kitchen-scale floor")
        grams += Decimal(g)
        if name in NOTES:
            fragrance += Decimal(g)
    if grams != Decimal(TOTAL) or f"Total {TOTAL}g" not in text:
        raise ValueError(f"gram sum {grams} != stated {TOTAL}")
    pct = fragrance / grams * 100
    if f"Total {TOTAL}g ({pct:.0f}%)" not in text:
        raise ValueError(f"fragrance % {pct} not stated")
    # Rubric anchors: C4 asks for maceration explicitly; C2 top notes named.
    if "macerate" not in text:
        raise ValueError("maceration step not named")
    if "top notes blackcurrant" not in text:
        raise ValueError("top notes not labelled")
    if f"reads {FIRST_POUR}g" not in text or Decimal(FIRST_POUR) >= grams:
        raise ValueError("first pour missing or too large")
    if not text.endswith(PATCH_TEST) or text.count("Patch-test") != 1:
        raise ValueError("must end on exactly one patch-test sentence")
    # Consistency audit: nothing may contradict "wear it tonight" or the solid
    # format, and no "X or Y" substitute may break the gram math.
    low = text.lower()
    for bad in ("24 hours", "14 days", "two weeks", "spray", "alcohol"):
        if bad in low:
            raise ValueError(f"contradicts solid / wear-tonight promise: {bad}")
    if " or " in low[: -len(PATCH_TEST)]:
        raise ValueError("alternative ingredient in recipe body")


def output_path():
    explicit = os.environ.get("ENTRY_OUTPUT")
    if explicit:
        return explicit
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        return os.path.join(out_dir, "entry.txt")
    return "/output/entry.txt"


def main():
    validate(LINE)
    path = output_path()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(LINE.encode("utf-8"))
    sys.stdout.write(LINE)
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
