import os
import re

from repo import read_lines

MODELS_DIR = 'k8s/apps/automation/agentgateway/models'
_POLICY = 'llm-agent-auth'
_DOC_SEP = re.compile(r'^---[ \t]*$', re.MULTILINE)
_KIND = re.compile(r'^kind:\s*(\S+)', re.MULTILINE)
_NAME = re.compile(r'^metadata:\n(?:  .*\n)*?  name:\s*(?:&\S+\s+)?(\S+)', re.MULTILINE)
_CHAT_PATH = re.compile(r'^\s+(?:- )?value:\s*["\']?\S*/chat/completions["\']?\s*$', re.MULTILINE)
_TARGET_REFS = re.compile(r'^  targetRefs:\n((?:    .*\n)*)', re.MULTILINE)
_REF_NAME = re.compile(r'^\s+(?:- )?name:\s*(\S+)', re.MULTILINE)


def _documents():
    """Yield (filepath, kind, name, text) for each manifest in the models directory."""
    for filename in sorted(os.listdir(MODELS_DIR)):
        if not filename.endswith('.yaml'):
            continue
        filepath = os.path.join(MODELS_DIR, filename)
        for doc in _DOC_SEP.split(''.join(read_lines(filepath))):
            kind, name = _KIND.search(doc), _NAME.search(doc)
            if kind and name:
                yield filepath, kind.group(1), name.group(1), doc


def check_llm_agent_auth():
    """Return (filepath, route) for each chat HTTPRoute that llm-agent-auth doesn't target."""
    routes = []
    targets = set()
    for filepath, kind, name, doc in _documents():
        if kind == 'HTTPRoute' and _CHAT_PATH.search(doc):
            routes.append((filepath, name))
        elif kind == 'AgentgatewayPolicy' and name == _POLICY:
            refs = _TARGET_REFS.search(doc)
            targets.update(_REF_NAME.findall(refs.group(1)) if refs else [])
    return [(filepath, name) for filepath, name in routes if name not in targets]
