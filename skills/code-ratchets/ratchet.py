#!/usr/bin/env python3
"""
Code ratchet: prevents deprecated patterns from proliferating.
Fails if count > expected (proliferation) or count < expected (time to ratchet down).

Usage:
    python scripts/ratchet.py           # Run all ratchets
    python scripts/ratchet.py --init    # Print current counts for initialization
"""
import argparse
import subprocess
import sys
from pathlib import Path


# ============================================================
# RATCHET CONFIGURATION - Edit counts here as patterns decrease
# ============================================================
RATCHETS = {
    "TODO comments": {
        "pattern": r"TODO:",
        "expected": 0,  # Set to current count when initializing
        "glob": "*.py",
        "exclude_dirs": [".git", "node_modules", "__pycache__", ".venv", "venv"],
        "reason": "Resolve TODOs before adding new ones",
    },
    "Type ignores": {
        "pattern": r"# type: ignore",
        "expected": 0,
        "glob": "*.py",
        "exclude_dirs": [".git", "node_modules", "__pycache__", ".venv", "venv"],
        "reason": "Fix type errors instead of ignoring them",
    },
    # Add more ratchets here:
    # "Any types": {
    #     "pattern": r": Any[,\)\]]",
    #     "expected": 0,
    #     "glob": "*.py",
    #     "exclude_dirs": [".git", "node_modules", "__pycache__"],
    #     "reason": "Use specific types instead of Any",
    # },
}


def count_pattern(pattern: str, glob: str, exclude_dirs: list[str]) -> tuple[int, list[str]]:
    """
    Count pattern occurrences using grep.
    Returns (count, list of matching files with counts).
    """
    exclude_args = []
    for d in exclude_dirs:
        exclude_args.extend(["--exclude-dir", d])

    try:
        result = subprocess.run(
            ["grep", "-r", "-E", "--include", glob, *exclude_args, "-c", pattern, "."],
            capture_output=True,
            text=True,
        )
        matches = []
        total = 0
        for line in result.stdout.strip().split("\n"):
            if line and ":" in line:
                parts = line.rsplit(":", 1)
                if len(parts) == 2:
                    filepath, count_str = parts
                    count = int(count_str)
                    if count > 0:
                        matches.append(f"  {filepath}: {count}")
                        total += count
        return total, matches
    except FileNotFoundError:
        print("Error: grep not found. Please install grep.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error counting pattern: {e}", file=sys.stderr)
        return 0, []


def run_ratchets(verbose: bool = False) -> int:
    """Run all ratchets and return exit code (0 = pass, 1 = fail)."""
    failed = False

    for name, config in RATCHETS.items():
        actual, matches = count_pattern(
            config["pattern"],
            config["glob"],
            config.get("exclude_dirs", []),
        )
        expected = config["expected"]

        if actual > expected:
            print(f"❌ RATCHET FAILED: {name}")
            print(f"   Expected ≤{expected}, found {actual} (+{actual - expected})")
            print(f"   Reason: {config['reason']}")
            print(f"   Pattern: {config['pattern']}")
            if verbose and matches:
                print("   Matches:")
                for match in matches[:10]:  # Limit output
                    print(f"   {match}")
                if len(matches) > 10:
                    print(f"   ... and {len(matches) - 10} more files")
            print()
            failed = True
        elif actual < expected:
            print(f"🎉 RATCHET DOWN: {name}")
            print(f"   Expected {expected}, found {actual} (-{expected - actual})")
            print(f"   Great progress! Update expected count in ratchet.py:")
            print(f'   "expected": {actual},')
            print()
            failed = True  # Still fail to prompt the update
        else:
            print(f"✓ {name}: {actual}/{expected}")

    return 1 if failed else 0


def init_counts() -> None:
    """Print current counts for all ratchets to help initialization."""
    print("Current pattern counts (use these to initialize your ratchets):\n")

    for name, config in RATCHETS.items():
        actual, matches = count_pattern(
            config["pattern"],
            config["glob"],
            config.get("exclude_dirs", []),
        )
        print(f'"{name}": {{')
        print(f'    "pattern": r"{config["pattern"]}",')
        print(f'    "expected": {actual},  # Current count')
        print(f'    "glob": "{config["glob"]}",')
        print(f'    "exclude_dirs": {config.get("exclude_dirs", [])},')
        print(f'    "reason": "{config["reason"]}",')
        print("},")
        if matches:
            print(f"  # Found in: {', '.join(m.split(':')[0].strip() for m in matches[:5])}")
            if len(matches) > 5:
                print(f"  # ... and {len(matches) - 5} more files")
        print()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Code ratchet: prevent proliferation of deprecated patterns"
    )
    parser.add_argument(
        "--init",
        action="store_true",
        help="Print current counts to help initialize ratchet configuration",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show files containing matches when ratchet fails",
    )
    args = parser.parse_args()

    if args.init:
        init_counts()
        return 0

    return run_ratchets(verbose=args.verbose)


if __name__ == "__main__":
    sys.exit(main())