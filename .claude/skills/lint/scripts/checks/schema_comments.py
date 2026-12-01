import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
CONVENTIONS_FILE = os.path.normpath(os.path.join(_HERE, *['..'] * 5, '.agents', 'conventions', 'app', 'schema-comments.md'))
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
