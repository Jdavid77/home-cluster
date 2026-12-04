---
name: lint
description: Lint the home-cluster GitOps repository. Checks that CRD YAML files start with a yaml-language-server schema comment whose URL matches the resource, the property order of ks.yaml files and app-template helm-release.yaml values, the blank lines between the top-level helm-release.yaml values keys, and that every chat model route is covered by llm-agent-auth. Use when the user types /lint or asks to lint the repo.
---

# Lint

Run the lint script and report its output verbatim:

```bash
python3 .claude/skills/lint/scripts/lint.py
```

- Exit code 0 → all checks passed, tell the user.
- Exit code 1 → report each violation. Do not auto-fix — warn only.

| # | Check | Convention | Fix |
|---|---|---|---|
| 1 | Schema comments on CRD YAML files, and their URL matching the resource's `apiVersion` and `kind` | `schema-comments.md` | `fixes/schema_urls.py` (URLs only) |
| 2 | `ks.yaml` spec property order | `ordering.yaml` → `ks_spec` | `fixes/ks_order.py` |
| 3 | `helm-release.yaml` values order (app-template only) | `ordering.yaml` → `hr_values/hr_controller/hr_container` | `fixes/hr_order.py` |
| 4 | Chat `HTTPRoute`s covered by `llm-agent-auth` | `../ai/models.md` | — |
| 5 | Blank lines between the top-level `helm-release.yaml` values keys | `helm-release.md` → Rules | `fixes/hr_spacing.py` |

A fix script never moves a block above the anchor its aliases point to. It skips that section instead, lists it, and exits 1, so it has to be fixed by hand.

New check: add a module under `scripts/checks/`, import in `scripts/lint.py`. New fix: add a script under `scripts/fixes/`.

An order check is a `sections(lines)` function in its `checks/` module, listing the mappings to order and their canonical order. The check passes it to `checks/ordering.order_issues`, and the fix to `fixes/reorder.run`, so both read the file the same way.
