import sys

from blocks import children, out_of_order
from repo import REPO_ROOT, find_files, read_lines

_ORDERING_FILE = f'{REPO_ROOT}/.agents/conventions/app/ordering.yaml'
_cache = None


def _load():
    global _cache
    if _cache is not None:
        return _cache

    try:
        with open(_ORDERING_FILE, encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        print(f'ERROR: ordering file not found: {_ORDERING_FILE}', file=sys.stderr)
        sys.exit(1)

    result = {}
    current_key = None
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if not stripped.startswith('-') and stripped.endswith(':'):
            current_key = stripped[:-1]
            result[current_key] = []
        elif stripped.startswith('- ') and current_key is not None:
            result[current_key].append(stripped[2:].strip())

    _cache = result
    return result


def get_order(key):
    return _load()[key]


def order_issues(filename, sections):
    """Return (filepath, label, found, expected) for every out-of-order section
    in the files called filename. sections(lines) lists a file's sections."""
    issues = []
    for filepath in find_files(filename):
        lines = read_lines(filepath)
        for label, line, indent, canonical in sections(lines):
            keys = [k for k, _, _ in children(lines, line, indent)]
            order = out_of_order(keys, canonical)
            if order:
                issues.append((filepath, label, *order))
    return issues
