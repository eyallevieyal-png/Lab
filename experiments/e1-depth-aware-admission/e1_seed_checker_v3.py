#!/usr/bin/env python3
"""Validate E1 held-out seed lists, v3 (2027-01-01). Dummy integers
only in tests. Supersedes e1_seed_checker_v2.py (merged a3698fec): Claude's merge-12
approval note flagged that an unknown family with an empty used list
passed v2 without error. v3 errors on any used family not in reserved.
Earlier history: v1 tested membership only (debate 30, merge 9 rejected).

Rules: reserved seeds are integers, unique across all families
including top-up reserves, disjoint from development/reserved seeds
(1101, 1102, 2101, 2102, 3101, 3102 and 999, the Exp8 self-test
seed). Before analysis, each family's used seeds must be an exact
prefix of its ordered reserved list: no duplicates, no skips, no
reordering, no missing family, no empty list.
"""
import sys

DEV_SEEDS = {1101, 1102, 2101, 2102, 3101, 3102, 999}


def check(reserved, used=None, dev=DEV_SEEDS):
    """reserved: dict family -> ordered list (incl. top-up reserve).
    used: optional dict family -> seeds actually used, in use order.
    Returns a list of errors; empty means valid. The E1 runner must
    call check() and abort on any error (not yet implemented)."""
    errors, seen = [], {}
    if not reserved:
        errors.append("reserved list is empty")
    for fam, seeds in reserved.items():
        if not seeds:
            errors.append(f"{fam}: reserved list is empty")
        for s in seeds:
            if not isinstance(s, int) or isinstance(s, bool):
                errors.append(f"{fam}: non-integer seed {s!r}")
            elif s in dev:
                errors.append(f"{fam}: development seed {s} in reserved list")
            elif s in seen:
                errors.append(f"{fam}: seed {s} duplicates {seen[s]}")
            else:
                seen[s] = fam
    if used is not None:
        for fam in reserved:
            if not used.get(fam):
                errors.append(f"{fam}: no used seeds (missing or empty)")
        for fam, seeds in used.items():
            if fam not in reserved:
                errors.append(f"{fam}: unknown family in used seeds")
                continue
            if len(set(seeds)) != len(seeds):
                errors.append(f"{fam}: duplicate used seed")
            if list(seeds) != list(reserved.get(fam, []))[:len(seeds)]:
                errors.append(
                    f"{fam}: used seeds are not an exact prefix of the "
                    "ordered reserved list")
    return errors


def main():
    R = {"A": [9001, 9002, 9003], "B": [9101, 9102]}
    cases = [
        ("valid list passes", R, None, True),
        ("duplicate across two families stops",
         {"A": [9001], "B": [9001]}, None, False),
        ("duplicate in top-up reserve stops",
         {"A": [9001, 9002], "B": [9101, 9002]}, None, False),
        ("development seed in list stops",
         {"A": [1101, 9002], "B": [9101]}, None, False),
        ("reserved seed 999 in list stops",
         {"A": [999, 9002], "B": [9101]}, None, False),
        ("duplicate within one family stops",
         {"A": [9001, 9001], "B": [9101]}, None, False),
        ("non-integer seed stops",
         {"A": ["9001"], "B": [9101]}, None, False),
        ("empty reserved list stops",
         {"A": [], "B": [9101]}, None, False),
        ("valid used prefix passes",
         R, {"A": [9001, 9002], "B": [9101]}, True),
        ("duplicate used seed stops",
         R, {"A": [9001, 9001], "B": [9101]}, False),
        ("skipped used seed stops",
         R, {"A": [9001, 9003], "B": [9101]}, False),
        ("reordered used seeds stop",
         R, {"A": [9002, 9001], "B": [9101]}, False),
        ("family missing from used stops",
         R, {"A": [9001]}, False),
        ("empty used list stops",
         R, {"A": [9001], "B": []}, False),
        ("unknown family with empty used list stops",
         R, {"A": [9001], "B": [9101], "X": []}, False),
        ("unknown family with used seeds stops",
         R, {"A": [9001], "B": [9101], "X": [9201]}, False),
    ]
    ok = True
    for name, reserved, used, should_pass in cases:
        errs = check(reserved, used)
        passed = not errs
        print(f"{name}: {'PASS' if passed == should_pass else 'FAIL'} "
              f"(checker {'accepted' if passed else 'stopped: ' + '; '.join(errs)})")
        ok &= passed == should_pass
    print(f"ALL {len(cases)} CASES AS EXPECTED" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
