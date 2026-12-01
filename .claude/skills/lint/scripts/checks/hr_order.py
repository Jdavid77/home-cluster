import re

from blocks import child_line, children
from checks.ordering import get_order, order_issues

CANONICAL_VALUES_ORDER = get_order('hr_values')
CANONICAL_CONTROLLER_ORDER = get_order('hr_controller')
CANONICAL_CONTAINER_ORDER = get_order('hr_container')

# `values:` as a direct child of spec:
_VALUES_RE = re.compile(r'^  values:\s*$')


def release_sections(lines):
    """Return the sections of an app-template release, each before the ones inside it:
    values, then each controller, then each of its containers."""
    if not any('name: app-template' in line for line in lines):
        return []
    values_line = next((i for i, line in enumerate(lines) if _VALUES_RE.match(line)), -1)
    if values_line == -1:
        return []

    sections = [('values', values_line, 2, CANONICAL_VALUES_ORDER)]
    controllers_line = child_line(lines, values_line, 2, 'controllers')
    if controllers_line == -1:
        return sections

    for ctrl_name, ctrl_line, _ in children(lines, controllers_line, 4):
        sections.append((f'controllers.{ctrl_name}', ctrl_line, 6, CANONICAL_CONTROLLER_ORDER))
        containers_line = child_line(lines, ctrl_line, 6, 'containers')
        if containers_line == -1:
            continue
        for ctr_name, ctr_line, _ in children(lines, containers_line, 8):
            sections.append((f'controllers.{ctrl_name}.containers.{ctr_name}', ctr_line, 10, CANONICAL_CONTAINER_ORDER))
    return sections


def check_helm_release_order():
    return order_issues('helm-release.yaml', release_sections)
