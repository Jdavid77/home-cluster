#!/usr/bin/env python3
import os
import sys

from checks.hr_order import check_helm_release_order
from checks.hr_spacing import check_helm_release_spacing
from checks.ks_order import check_ks_yaml_order
from checks.llm_agent_auth import check_llm_agent_auth
from checks.schema_comments import check_schema_comments, check_schema_urls
from repo import REPO_ROOT


def print_order_issues(title, issues):
    print(f"{title} — {len(issues)} violation(s):")
    for filepath, label, found, expected in issues:
        print(f"  {filepath} [{label}]")
        print(f"    found:    {', '.join(found)}")
        print(f"    expected: {', '.join(expected)}")


if __name__ == "__main__":
    # The checks walk k8s/ relative to the repo root
    os.chdir(REPO_ROOT)
    all_passed = True

    schema_issues = check_schema_comments()
    if schema_issues:
        all_passed = False
        print(f"[Check 1] Missing or misplaced yaml-language-server schema comment — {len(schema_issues)} file(s):")
        for f in schema_issues:
            print(f"  {f}")

    url_issues = check_schema_urls()
    if url_issues:
        all_passed = False
        print(f"[Check 1] Schema comment URL doesn't match the resource's apiVersion and kind — {len(url_issues)} document(s):")
        for filepath, found, expected in url_issues:
            print(f"  {filepath}")
            print(f"    found:    {found}")
            print(f"    expected: {expected}")

    ks_issues = check_ks_yaml_order()
    if ks_issues:
        all_passed = False
        print_order_issues("[Check 2] ks.yaml spec property order", ks_issues)

    hr_issues = check_helm_release_order()
    if hr_issues:
        all_passed = False
        print_order_issues("[Check 3] helm-release.yaml values order", hr_issues)

    auth_issues = check_llm_agent_auth()
    if auth_issues:
        all_passed = False
        print(f"[Check 4] Chat HTTPRoute missing from the llm-agent-auth targetRefs — {len(auth_issues)} route(s):")
        for filepath, route in auth_issues:
            print(f"  {filepath} [{route}]")

    spacing_issues = check_helm_release_spacing()
    if spacing_issues:
        all_passed = False
        print(f"[Check 5] helm-release.yaml blank lines between the top-level values keys — {len(spacing_issues)} file(s):")
        for filepath, keys in spacing_issues:
            print(f"  {filepath} [above: {', '.join(keys)}]")

    if all_passed:
        print("All checks passed.")
        sys.exit(0)
    else:
        sys.exit(1)
