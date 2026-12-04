#!/usr/bin/env python3
"""Bulk-fix the blank lines between the top-level values keys of every helm-release.yaml."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from checks.hr_spacing import spaced
from repo import REPO_ROOT, find_files, read_lines


def main():
    os.chdir(REPO_ROOT)
    fixed = []
    for filepath in find_files('helm-release.yaml'):
        lines, wrong = spaced(read_lines(filepath))
        if wrong:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(''.join(lines))
            fixed.append(filepath)

    if fixed:
        print(f"Fixed {len(fixed)} file(s):")
        for f in fixed:
            print(f"  {f}")
    else:
        print("Nothing to fix.")


if __name__ == '__main__':
    main()
