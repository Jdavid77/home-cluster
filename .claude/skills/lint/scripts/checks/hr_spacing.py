"""Blank lines between the top-level keys of a HelmRelease's values.

A multi-line key has a blank line above and below it. Consecutive one-line keys
stay together. A comment above a key belongs to it, so the blank line goes above
the comment."""
import re

from repo import find_files, read_lines

# `values:` as a direct child of spec:
_VALUES_RE = re.compile(r'^  values:\s*$')
_KEY_RE = re.compile(r'^    ([\w"\'-][^:]*):')
_KEY_INDENT = 4


def _indent(line):
    return len(line) - len(line.lstrip(' '))


def _blank(line):
    return not line.strip()


def _keys(lines, values_line):
    """Return [(key, top, start, stop)] for each direct child of values:. top is the
    first line of the comments above the key, stop the next key's top (exclusive)."""
    found = []
    end = len(lines)
    for i in range(values_line + 1, len(lines)):
        if _blank(lines[i]) or lines[i].lstrip().startswith('#'):
            continue
        if _indent(lines[i]) < _KEY_INDENT:
            end = i
            break
        m = _KEY_RE.match(lines[i])
        if m and _indent(lines[i]) == _KEY_INDENT:
            top = i
            while (top - 1 > values_line and lines[top - 1].lstrip().startswith('#')
                   and _indent(lines[top - 1]) == _KEY_INDENT):
                top -= 1
            found.append([m.group(1), top, i, None])
    for n, key in enumerate(found):
        key[3] = found[n + 1][1] if n + 1 < len(found) else end
    return found


def _one_line(lines, top, start, stop):
    """A key with no comment above it whose value fits on the key line."""
    return top == start and all(_blank(line) for line in lines[start + 1:stop])


def spaced(lines):
    """Return (lines with the convention's blank lines, keys whose blank line above was wrong)."""
    values_line = next((i for i, line in enumerate(lines) if _VALUES_RE.match(line)), -1)
    if values_line == -1:
        return lines, []

    keys = _keys(lines, values_line)
    # Decided before any edit: an edit moves the lines below it
    single = [_one_line(lines, top, start, stop) for _, top, start, stop in keys]
    lines = list(lines)
    wrong = []
    # Bottom up, so the line numbers above stay valid
    for n in reversed(range(1, len(keys))):
        top = keys[n][1]
        gap = top
        while _blank(lines[gap - 1]):
            gap -= 1
        want = [] if single[n - 1] and single[n] else ['\n']
        if lines[gap:top] != want:
            lines[gap:top] = want
            wrong.insert(0, keys[n][0])
    return lines, wrong


def check_helm_release_spacing():
    """Return [(filepath, keys)] for every helm-release.yaml whose values spacing is wrong."""
    issues = []
    for filepath in find_files('helm-release.yaml'):
        _, wrong = spaced(read_lines(filepath))
        if wrong:
            issues.append((filepath, wrong))
    return issues
