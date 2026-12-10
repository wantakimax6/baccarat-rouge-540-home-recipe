#!/usr/bin/env python3
"""Baccarat Rouge 540: Write the Home Recipe.

"Crimson Ember" - an original home blend inspired by Baccarat Rouge 540,
built from its public notes only (not the commercial formula). The program
writes exactly that recipe to /output/entry.txt (or to
$MAKEFUN_OUTPUT_DIR/entry.txt when the grader sets it). Python standard
library only; run it from any working directory:

    python3 main.py

The recipe's numbers are checked at build time so a bad formula fails
loudly here instead of silently at grading time: the drops must add up
to 100, the saffron bloom must be counted in the concentrate, and the
dilution must land exactly on 20% extrait strength.
"""

import os
import re
import sys
from pathlib import Path

ENTRY = """Crimson Ember — an original home blend inspired by Baccarat Rouge 540, not the commercial formula.

Buy from a perfumery supplier (Perfumer's Apprentice or Etsy): saffron and jasmine absolutes, amberwood, ambergris accord, fir balsam, cedarwood, sugar-cane accord, ambroxan, oakmoss absolute, perfumer's alcohol, a 30 ml amber spray bottle.

Bloom first: stir 4 drops saffron absolute into 1 ml warm alcohol; rest 24 hours — saffron releases slowly.

Build base to top: ambroxan 34 drops, amberwood 16, cedarwood 8, fir balsam 6, oakmoss 4; then ambergris accord 6 and jasmine 12; last, the saffron bloom and sugar-cane accord 10. 100 drops (~5 ml) in all. Swirl, never shake hard.

Dilute to 20% extrait: top up with perfumer's alcohol to 30 ml. Macerate 4 weeks in a cool dark cupboard, swirling weekly. Ready when a test strip smells warm amber, no alcohol edge.

Patch-test on your inner arm 24 hours. Wear 2 sprays on pulse points; never rub. Store capped, cool and dark; best within a year."""

# Drops of each material in the concentrate, in build order (base, heart,
# top). They must sum to 100 drops, about 5 ml of oils.
DROPS = {
    "ambroxan": 34,
    "amberwood": 16,
    "cedarwood": 8,
    "fir balsam": 6,
    "oakmoss": 4,
    "ambergris accord": 6,
    "jasmine": 12,
    "saffron": 4,
    "sugar-cane accord": 10,
}

# The saffron bloom adds 1 ml of alcohol to the 5 ml of oils, so the
# concentrate is 6 ml; topped up to 30 ml that is exactly 20% extrait.
BLOOM_ALCOHOL_ML = 1
CONCENTRATE_OILS_ML = 5
FINAL_VOLUME_ML = 30

# Every public note the brief names must appear in the recipe.
REQUIRED_NOTES = (
    "saffron",
    "jasmine",
    "amberwood",
    "ambergris",
    "fir balsam",
    "cedar",
    "sugar",
    "ambroxan",
    "oakmoss",
)


def fail(message: str) -> "NoReturn":
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def validate_formula_matches_text(text: str) -> None:
    """Cross-check the recipe prose against the DROPS table it must encode.

    The numbers in the text and the numbers in the formula are two copies
    of the same recipe: if a later edit changes one and not the other, the
    entry would tell the reader a different blend than the program checked.
    Each material's drop count must appear next to its name in the text,
    either as "<name> <n>" or as "<n> drops <name>" (the saffron bloom is
    written the second way), and the dilution the text promises must be
    the one the formula computes.
    """
    lowered = text.lower()
    for name, drops in DROPS.items():
        pattern = (
            rf"{re.escape(name)}\s+{drops}\b"
            rf"|\b{drops}\s+drops?\s+{re.escape(name)}"
        )
        if not re.search(pattern, lowered):
            fail(
                f"recipe text does not state {drops} drops for {name!r} "
                "as the formula requires"
            )
    # The text must promise the same final volume and strength the
    # formula computes, not just any dilution.
    if f"to {FINAL_VOLUME_ML} ml" not in lowered:
        fail(f"recipe text does not dilute to {FINAL_VOLUME_ML} ml")
    if "20% extrait" not in lowered:
        fail("recipe text does not state the 20% extrait strength")


def validate_entry(text: str) -> None:
    """Check the entry the same way the sealed gate does, plus the recipe."""
    if text.strip() == "":
        fail("entry must not be blank")
    # The gate counts characters (code points), not bytes: an em dash is
    # one character, and the entry must be 1 to 1000 of them.
    length = len(text)
    if length < 1 or length > 1000:
        fail(f"entry must be 1 to 1000 characters, got {length}")
    for note in REQUIRED_NOTES:
        if note not in text.lower():
            fail(f"entry is missing the public note {note!r}")
    if sum(DROPS.values()) != 100:
        fail(f"drops must add up to 100, got {sum(DROPS.values())}")
    concentrate_ml = CONCENTRATE_OILS_ML + BLOOM_ALCOHOL_ML
    strength = concentrate_ml / FINAL_VOLUME_ML
    if abs(strength - 0.20) > 1e-9:
        fail(f"dilution must be 20% extrait, got {strength:.1%}")
    if "Macerate 4 weeks" not in text:
        fail("entry is missing its maceration time")
    validate_formula_matches_text(text)


def output_dir() -> Path:
    from_env = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    if from_env:
        return Path(from_env)
    return Path("/output")


def main() -> None:
    validate_entry(ENTRY)
    out_dir = output_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "entry.txt"
    out_path.write_text(ENTRY, encoding="utf-8")

    # Read the file back as raw bytes and confirm what landed on disk is
    # byte-identical to the validated text: a truncated write, a stray
    # trailing newline, or a non-UTF-8 byte must fail loudly here instead
    # of reaching the grader as a wrong entry. Comparing text alone would
    # miss a byte-level difference (for example a different encoding of
    # the same characters), so check the exact bytes and the byte length.
    raw = out_path.read_bytes()
    expected = ENTRY.encode("utf-8")
    if raw != expected:
        fail(
            "entry.txt on disk is not byte-identical to the validated "
            f"recipe (wrote {len(expected)} bytes, read back {len(raw)} "
            "bytes)"
        )
    # The gate counts characters, so decode strictly: any byte that is
    # not valid UTF-8, or any trailing whitespace the recipe does not
    # have, fails here rather than at grading time.
    written = raw.decode("utf-8")
    if written != ENTRY:
        fail(
            "entry.txt on disk does not match the validated recipe "
            f"(wrote {len(ENTRY)} chars, read back {len(written)} chars)"
        )
    print(f"wrote {out_path} ({len(ENTRY)} characters)")


if __name__ == "__main__":
    main()
