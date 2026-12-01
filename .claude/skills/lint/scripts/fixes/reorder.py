"""Reorder sections in place, shared by the fix scripts."""
import os
import re
import sys

from blocks import children, out_of_order
from repo import REPO_ROOT, find_files, read_lines

_ANCHOR_RE = re.compile(r'&(\w+)')
_ALIAS_RE = re.compile(r'\*(\w+)')


def has_forward_alias(blocks):
    """Return True if, in this block order, a block uses an alias whose anchor is
    defined in a later block. blocks is a list of (key, lines)."""
    internal_anchors = set()
    for _, block_lines in blocks:
        internal_anchors.update(_ANCHOR_RE.findall(''.join(block_lines)))

    seen = set()
    for _, block_lines in blocks:
        text = ''.join(block_lines)
        # A block's own anchors count as seen: the reorder doesn't change order inside a block
        seen.update(_ANCHOR_RE.findall(text))
        aliases = set(_ALIAS_RE.findall(text))
        if aliases & internal_anchors - seen:
            return True
    return False


def reorder(lines, parent_line, parent_indent, canonical):
    """Put the children of the mapping at parent_line in canonical order, in place.
    Keys the convention doesn't list go last. Returns "fixed", "skipped" (it would
    put an alias above its anchor) or None (already in order)."""
    kids = children(lines, parent_line, parent_indent)
    if out_of_order([k for k, _, _ in kids], canonical) is None:
        return None

    position = {k: i for i, k in enumerate(canonical)}
    blocks = sorted(((k, lines[start:stop]) for k, start, stop in kids),
                    key=lambda b: position.get(b[0], len(canonical)))
    if has_forward_alias(blocks):
        return "skipped"

    lines[kids[0][1]:kids[-1][2]] = [line for _, block in blocks for line in block]
    return "fixed"


def fix_file(filepath, sections):
    """Reorder every section of one file. Returns (changed, skipped labels)."""
    lines = read_lines(filepath)
    changed = False
    skipped = []
    # Innermost first: reordering a section moves the lines inside it, so the
    # sections it contains are done before it, and its own line hasn't moved yet
    for label, line, indent, canonical in reversed(sections(lines)):
        result = reorder(lines, line, indent, canonical)
        if result == "fixed":
            changed = True
        elif result == "skipped":
            skipped.insert(0, label)

    if changed:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(''.join(lines))
    return changed, skipped


def run(filename, sections):
    """Fix every file called filename and report it. Exits 1 if a section was skipped."""
    os.chdir(REPO_ROOT)
    fixed = []
    skipped = []
    for filepath in find_files(filename):
        changed, labels = fix_file(filepath, sections)
        if changed:
            fixed.append(filepath)
        skipped.extend((filepath, label) for label in labels)

    if fixed:
        print(f"Fixed {len(fixed)} file(s):")
        for f in fixed:
            print(f"  {f}")
    if skipped:
        print(f"Skipped {len(skipped)} section(s): reordering would put an alias above its anchor, fix by hand:")
        for filepath, label in skipped:
            print(f"  {filepath} [{label}]")
        sys.exit(1)
    if not fixed:
        print("Nothing to fix.")
