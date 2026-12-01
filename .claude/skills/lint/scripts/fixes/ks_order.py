#!/usr/bin/env python3
"""Bulk-fix ks.yaml spec property order across all app files."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from checks.ks_order import spec_sections
from fixes.reorder import run

if __name__ == '__main__':
    run('ks.yaml', spec_sections)
