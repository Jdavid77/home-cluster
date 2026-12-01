from checks.ordering import get_order, order_issues

CANONICAL_SPEC_ORDER = get_order('ks_spec')


def spec_sections(lines):
    """Return the spec of each document in a ks.yaml. A document's spec ends at
    the next unindented line, which the `---` before the next document is."""
    sections = []
    document = 1
    in_document = False  # a leading `---` doesn't start a second document
    for i, line in enumerate(lines):
        text = line.strip()
        if text == '---':
            if in_document:
                document += 1
                in_document = False
        elif text and not text.startswith('#'):
            in_document = True
            if line.rstrip() == 'spec:':
                sections.append((f'document {document}', i, 0, CANONICAL_SPEC_ORDER))
    return sections


def check_ks_yaml_order():
    return order_issues('ks.yaml', spec_sections)
