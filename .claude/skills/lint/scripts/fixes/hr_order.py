#!/usr/bin/env python3
"""Bulk-fix helm-release.yaml values property order for app-template releases across all app files."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from checks.hr_order import release_sections
from fixes.reorder import run

if __name__ == '__main__':
    run('helm-release.yaml', release_sections)
