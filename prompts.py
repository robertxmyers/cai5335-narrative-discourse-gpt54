ARC_LABELS = [
    'Rags to Riches',
    'Riches to Rags',
    'Man in Hole',
    'Icarus',
    'Double Man in Hole',
    'Cinderella',
    'Oedipus',
]

ARC_DESCRIPTIONS = {
    'Rags to Riches': 'The protagonist starts in a disadvantaged state and ends much better off.',
    'Riches to Rags': 'The protagonist starts high and ends in a much worse condition.',
    'Man in Hole': 'The protagonist falls into trouble and climbs back out, ending better than the low point.',
    'Icarus': 'The protagonist rises, then suffers a major downfall.',
    'Double Man in Hole': 'The protagonist goes through two fall and recovery cycles.',
    'Cinderella': 'The protagonist rises, suffers a setback, then ends even higher.',
    'Oedipus': 'The protagonist falls, recovers, then suffers another serious downfall.',
}

TP_DEFINITIONS = {
    'tp1': 'Opportunity: introductory event that follows the initial setup and background.',
    'tp2': 'Change of Plans: event where the main goal becomes clear and the action begins to escalate.',
    'tp3': 'Point of No Return: event that fully commits the protagonist to the goal.',
    'tp4': 'Major Setback: event where everything temporarily or permanently falls apart.',
    'tp5': 'Climax: final major event of the main story and the central resolution.',
}


def format_synopsis_lines(sentences):
    return '\n'.join(f'{idx + 1}. {sent}' for idx, sent in enumerate(sentences))


def tp_system_prompt() -> str:
    return (
        'You are an expert narrative analyst. '
        'Read a numbered movie synopsis and identify exactly one sentence number for each of the five canonical turning points. '
        'Return valid JSON only with integer values and no extra commentary.'
    )


def tp_user_prompt(title: str, sentences: list[str], arc_label: str | None = None) -> str:
    defs = '\n'.join(f'{key}: {val}' for key, val in TP_DEFINITIONS.items())
    arc_block = ''
    if arc_label is not None:
        arc_block = (
            f'Known story arc: {arc_label}. '\
            f'{ARC_DESCRIPTIONS[arc_label]}\n\n'
        )
    return (
        f'Title: {title}\n\n'
        f'{arc_block}'
        'Choose sentence numbers for the five turning points below.\n'
        f'{defs}\n\n'
        'Rules:\n'
        '1. Choose exactly one sentence number for each turning point.\n'
        '2. Sentence numbers must be strictly increasing from tp1 through tp5.\n'
        '3. Return JSON only in this exact schema:\n'
        '{"tp1": <int>, "tp2": <int>, "tp3": <int>, "tp4": <int>, "tp5": <int>}\n\n'
        'Synopsis:\n'
        f'{format_synopsis_lines(sentences)}'
    )


def arc_system_prompt() -> str:
    labels = ', '.join(ARC_LABELS)
    return (
        'You are an expert narrative analyst. '
        'Classify the synopsis into exactly one of the seven canonical story arcs. '
        f'Allowed labels: {labels}. '
        'Return valid JSON only with the key "arc" and one allowed label as the value.'
    )


def arc_user_prompt(title: str, sentences: list[str]) -> str:
    desc = '\n'.join(f'{k}: {v}' for k, v in ARC_DESCRIPTIONS.items())
    return (
        f'Title: {title}\n\n'
        'Choose exactly one story arc label from the list below.\n'
        f'{desc}\n\n'
        'Return JSON only in this exact schema:\n'
        '{"arc": "<one allowed label>"}\n\n'
        'Synopsis:\n'
        f'{format_synopsis_lines(sentences)}'
    )
