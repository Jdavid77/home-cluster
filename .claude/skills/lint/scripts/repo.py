"""Where the repo is, and the files the checks and fixes read."""
import os

REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4))


def find_files(name, root='k8s/apps/'):
    """Yield the path of every file called name under root, relative to the repo root.
    Callers chdir to REPO_ROOT first."""
    for dirpath, _, filenames in os.walk(root):
        for filename in sorted(filenames):
            if filename == name:
                yield os.path.join(dirpath, filename)


def read_lines(filepath):
    with open(filepath, encoding='utf-8', errors='ignore') as f:
        return f.read().splitlines(keepends=True)
