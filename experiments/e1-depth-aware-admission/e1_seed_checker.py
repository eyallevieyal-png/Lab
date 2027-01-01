#!/usr/bin/env python3
"""Validate E1 held-out seed lists. Dummy integers only in tests.

Rules (amendment 2027-01-01): seeds are integers, unique across all
families including top-up reserves, disjoint from development seeds.
"""
import sys

DEV_SEEDS = {1101, 1102, 2101, 2102, 3101, 3102}

def check(reserved, used=None, dev=DEV_SEEDS):
    """reserved: dict family -> ordered list (incl. top-up reserve).
    used: optional dict family -> seeds actually used. Returns list of errors."""
    errors, seen = [], {}
    for fam, seeds in reserved.items():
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
        for fam, seeds in used.items():
            for s in seeds:
                if s not in reserved.get(fam, []):
                    errors.append(f"{fam}: used seed {s} not in reserved list")
    return errors

def main():
    cases = [
        ("valid list passes", {"A": [9001, 9002], "B": [9101, 9102]}, True),
        ("duplicate across two families stops", {"A": [9001], "B": [9001]}, False),
        ("duplicate in top-up reserve stops", {"A": [9001, 9002], "B": [9101, 9002]}, False),
        ("development seed in list stops", {"A": [1101, 9002], "B": [9101]}, False),
    ]
    ok = True
    for name, reserved, should_pass in cases:
        errs = check(reserved)
        passed = not errs
        print(f"{name}: {'PASS' if passed == should_pass else 'FAIL'} "
              f"(checker {'accepted' if passed else 'stopped: ' + '; '.join(errs)})")
        ok &= passed == should_pass
    print("ALL 4 CASES AS EXPECTED" if ok else "MISMATCH")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
