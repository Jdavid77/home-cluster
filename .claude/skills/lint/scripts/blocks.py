"""Hand-parsed YAML mappings, shared by the checks and the fixes.

A section is a mapping whose keys the conventions order:
(label, parent_line, parent_indent, canonical). The checks report the sections
that are out of order; the fixes reorder them."""
import re

# Controllers can be keyed by an alias, e.g. `*app:`
_KEY_RE = re.compile(r'(\*?\w[\w-]*):')


def children(lines, parent_line, parent_indent):
    """Return [(key, start, stop)] for the direct children of the mapping at parent_line.
    A child runs from its key line up to the next sibling's (stop is exclusive)."""
    child_indent = parent_indent + 2
    starts = []
    end = len(lines)
    for i in range(parent_line + 1, len(lines)):
        text = lines[i].rstrip('\n')
        stripped = text.lstrip()
        if not stripped or stripped.startswith('#'):
            continue
        indent = len(text) - len(stripped)
        if indent <= parent_indent:
            end = i
            break
        if indent == child_indent:
            m = _KEY_RE.match(stripped)
            if m:
                starts.append((m.group(1), i))

    stops = [start for _, start in starts[1:]] + [end]
    return [(key, start, stop) for (key, start), stop in zip(starts, stops)]


def child_line(lines, parent_line, parent_indent, key):
    """Return the line of the child called key, or -1."""
    return next((start for k, start, _ in children(lines, parent_line, parent_indent) if k == key), -1)


def out_of_order(keys, canonical):
    """Return (found, expected) for the keys the convention orders, or None if they're in order.
    Keys the convention doesn't list are ignored."""
    found = [k for k in keys if k in canonical]
    expected = [k for k in canonical if k in found]
    return None if found == expected else (found, expected)
