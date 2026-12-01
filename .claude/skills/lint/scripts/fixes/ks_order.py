#!/usr/bin/env python3
"""Bulk-fix ks.yaml spec property order across all app files."""
import os
import re
import sys

_SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _SCRIPTS)
from checks.ks_order import CANONICAL_SPEC_ORDER
from fixes.anchors import has_forward_alias

REPO_ROOT = os.path.normpath(os.path.join(_SCRIPTS, *['..'] * 4))
SPEC_KEY_RE = re.compile(r'^  (\w+):')


def reorder_spec_in_lines(lines):
    """Reorder the spec keys of one document.
    Returns (lines, skipped): skipped is True when reordering would put an
    alias above its anchor, in which case the lines come back unchanged."""
    spec_line_idx = None
    for i, line in enumerate(lines):
        if line.rstrip('\n').rstrip() == 'spec:':
            spec_line_idx = i
            break
    if spec_line_idx is None:
        return lines, False

    spec_props = []
    current_key = None
    current_prop_lines = []
    i = spec_line_idx + 1

    while i < len(lines):
        line = lines[i]
        stripped = line.rstrip('\n')
        if stripped and not stripped.startswith(' '):
            break
        m = SPEC_KEY_RE.match(stripped)
        if m:
            if current_key is not None:
                spec_props.append((current_key, current_prop_lines))
            current_key = m.group(1)
            current_prop_lines = [line]
        elif current_key is not None:
            current_prop_lines.append(line)
        i += 1

    if current_key is not None:
        spec_props.append((current_key, current_prop_lines))

    end_of_spec = i
    key_order = {k: idx for idx, k in enumerate(CANONICAL_SPEC_ORDER)}
    reordered = sorted(spec_props, key=lambda p: key_order.get(p[0], len(CANONICAL_SPEC_ORDER)))
    if reordered == spec_props:
        return lines, False
    if has_forward_alias(reordered):
        return lines, True

    result = lines[:spec_line_idx + 1]
    for _, prop_lines in reordered:
        result.extend(prop_lines)
    result.extend(lines[end_of_spec:])
    return result, False


def fix_file(filepath):
    """Returns (changed, skipped): skipped is True when a document was left alone."""
    with open(filepath, encoding='utf-8') as f:
        content = f.read()

    segments = []
    current_lines = []
    for line in content.splitlines(keepends=True):
        if line.rstrip('\n') == '---':
            segments.append(current_lines)
            current_lines = []
        else:
            current_lines.append(line)
    segments.append(current_lines)

    results = [reorder_spec_in_lines(seg) for seg in segments]
    result = '---\n'.join(''.join(seg) for seg, _ in results)
    skipped = any(s for _, s in results)

    if result != content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(result)
        return True, skipped
    return False, skipped


def main():
    os.chdir(REPO_ROOT)
    fixed = []
    skipped = []
    for dirpath, _, filenames in os.walk('k8s/apps/'):
        for filename in sorted(filenames):
            if filename != 'ks.yaml':
                continue
            filepath = os.path.join(dirpath, filename)
            changed, was_skipped = fix_file(filepath)
            if changed:
                fixed.append(filepath)
            if was_skipped:
                skipped.append(filepath)

    if fixed:
        print(f"Fixed {len(fixed)} file(s):")
        for f in fixed:
            print(f"  {f}")
    if skipped:
        print(f"Skipped {len(skipped)} file(s): reordering would put an alias above its anchor, fix by hand:")
        for f in skipped:
            print(f"  {f}")
        sys.exit(1)
    if not fixed:
        print("Nothing to fix.")


if __name__ == '__main__':
    main()
