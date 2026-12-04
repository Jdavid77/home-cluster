#!/usr/bin/env python3
"""Bulk-fix schema comment URLs that don't match their resource's apiVersion and kind."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from checks.schema_comments import check_schema_urls, schema_urls
from repo import REPO_ROOT, read_lines


def main():
    os.chdir(REPO_ROOT)
    files = sorted({filepath for filepath, _, _ in check_schema_urls()})
    for filepath in files:
        lines, _ = schema_urls(read_lines(filepath))
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(''.join(lines))

    if files:
        print(f"Fixed {len(files)} file(s):")
        for f in files:
            print(f"  {f}")
    else:
        print("Nothing to fix.")


if __name__ == '__main__':
    main()
