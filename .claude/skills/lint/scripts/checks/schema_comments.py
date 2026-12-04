import os
import re
import sys

from repo import REPO_ROOT

CONVENTIONS_FILE = f'{REPO_ROOT}/.agents/conventions/app/schema-comments.md'
_API_VERSION = re.compile(r'^apiVersion:\s*(\S+)', re.MULTILINE)
_DOC_SEP = re.compile(r'^---[ \t]*$', re.MULTILINE)
# The whole first line of the document: the comment and a single URL, nothing else
_SCHEMA_LINE = re.compile(r'^# yaml-language-server: \$schema=\S+\s*$')


def _load_native_api_groups():
    with open(CONVENTIONS_FILE, encoding="utf-8") as f:
        content = f.read()
    section = re.search(
        r'## API groups that do NOT get schema comments\n(.*?)(?=\n##|\Z)',
        content,
        re.DOTALL,
    )
    if not section:
        print(f"WARNING: could not find native API groups section in {CONVENTIONS_FILE}", file=sys.stderr)
        return set()
    return set(re.findall(r'^- `(.+)`', section.group(1), re.MULTILINE))


def check_schema_comments(root="k8s/"):
    native_groups = _load_native_api_groups()
    issues = []
    for dirpath, _, filenames in os.walk(root):
        for filename in sorted(filenames):
            if not filename.endswith(".yaml"):
                continue
            filepath = os.path.join(dirpath, filename)
            with open(filepath, encoding="utf-8", errors="ignore") as f:
                content = f.read()

            for doc in _DOC_SEP.split(content):
                m = _API_VERSION.search(doc)
                if not m:
                    continue
                if m.group(1) in native_groups:
                    continue
                first_line = next((l for l in doc.splitlines() if l.strip()), "")
                if _SCHEMA_LINE.match(first_line):
                    continue
                issues.append(filepath)
                break

    return issues


_SCHEMA_URL = re.compile(r'^# yaml-language-server: \$schema=(\S+)\s*$')
_KIND = re.compile(r'^kind:\s*(\S+)')
_API_LINE = re.compile(r'^apiVersion:\s*(\S+)')
_SCHEMA_HOST = 'https://k8s-schemas-jnobrega.pages.dev'
_KUSTOMIZE_SCHEMA = 'https://json.schemastore.org/kustomization'


def expected_url(api_version, kind):
    """The schema URL the convention gives a resource, or None for a core type (no group)."""
    api_version = api_version.strip('"\'')
    kind = kind.strip('"\'')
    if '/' not in api_version:
        return None
    group, version = api_version.split('/', 1)
    if group == 'kustomize.config.k8s.io':
        return _KUSTOMIZE_SCHEMA
    return f'{_SCHEMA_HOST}/{group}/{kind.lower()}_{version}.json'


def _documents(lines):
    """Yield the line ranges (start, stop) of each YAML document."""
    start = 0
    for i, line in enumerate(lines):
        if _DOC_SEP.match(line.rstrip('\n')):
            yield start, i
            start = i + 1
    yield start, len(lines)


def schema_urls(lines):
    """Return (lines with each schema URL set to the expected one, [(found, expected)]).
    Only documents that already have a schema comment are looked at: a missing
    comment is the other check's job."""
    lines = list(lines)
    wrong = []
    for start, stop in _documents(lines):
        doc = range(start, stop)
        first = next((i for i in doc if lines[i].strip()), None)
        api = next((m.group(1) for i in doc if (m := _API_LINE.match(lines[i]))), None)
        kind = next((m.group(1) for i in doc if (m := _KIND.match(lines[i]))), None)
        if first is None or api is None or kind is None:
            continue
        m = _SCHEMA_URL.match(lines[first])
        want = expected_url(api, kind)
        if not m or want is None or m.group(1) == want:
            continue
        wrong.append((m.group(1), want))
        lines[first] = f'# yaml-language-server: $schema={want}\n'
    return lines, wrong


def check_schema_urls(root="k8s/"):
    """Return [(filepath, found, expected)] for every schema URL that doesn't match its resource."""
    issues = []
    for dirpath, _, filenames in os.walk(root):
        for filename in sorted(filenames):
            if not filename.endswith(".yaml"):
                continue
            filepath = os.path.join(dirpath, filename)
            with open(filepath, encoding="utf-8", errors="ignore") as f:
                _, wrong = schema_urls(f.read().splitlines(keepends=True))
            issues.extend((filepath, found, want) for found, want in wrong)
    return issues
