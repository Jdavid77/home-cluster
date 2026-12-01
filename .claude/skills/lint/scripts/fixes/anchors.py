"""Anchor guard shared by the fix scripts."""
import re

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
