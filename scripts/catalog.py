"""Single registry for generated roles, skill bindings and squad membership."""

from pathlib import Path
import re

SPECS = {
    'lead': ('Lead', ['frame-problem'], 'Coordinates specialist work and human decisions'),
    'scout': ('Scout', ['investigate-question', 'frame-problem'], 'Explores questions and evidence'),
    'paper-reviewer': ('Paper Reviewer', ['review-paper', 'extract-paper-pdf', 'investigate-question'], 'Reviews papers and literature'),
    'analyst': ('Analyst', ['analyze-data', 'run-experiment', 'frame-problem', 'ub-coding'], 'Owns analysis and measurement contracts'),
    'systems-engineer': ('Systems Engineer', ['design-solution', 'frame-problem', 'ub-design'], 'Owns domain models, architecture and system contracts'),
    'software-engineer': ('Software Engineer', ['deliver-slice', 'run-experiment', 'ub-coding'], 'Implements authorized software and developer tests'),
    'test-code-review-engineer': ('Test & Code Review Engineer', ['deliver-slice', 'ub-review'], 'Independently reviews software and test effectiveness'),
    'verifier': ('Verifier', ['run-experiment', 'design-solution'], 'Independently assesses scientific, measurement and design evidence'),
    'product-manager': ('Product Manager', ['frame-problem', 'explain-work'], 'Clarifies stakeholder needs, requirements and success measures'),
}
ROLES = tuple(SPECS)
SQUADS = {
    'research-engineering': {
        'name': 'Engineering Practice Squad',
        'members': tuple(role for role in ROLES if role != 'lead'),
        'optional_members': tuple(role for role in ROLES if role != 'lead'),
    },
    'open-research': {
        'name': 'Open Research Squad',
        'members': ('scout', 'paper-reviewer', 'analyst', 'verifier'),
    },
    'analytics-engineering': {
        'name': 'Analytics Engineering Squad',
        'members': ('analyst', 'software-engineer', 'test-code-review-engineer', 'verifier', 'systems-engineer'),
        'optional_members': ('systems-engineer',),
    },
    'software-delivery': {
        'name': 'Software Delivery Squad',
        'members': ('software-engineer', 'test-code-review-engineer', 'systems-engineer', 'product-manager', 'verifier'),
        'optional_members': ('systems-engineer', 'product-manager', 'verifier'),
    },
    'engineering-design': {
        'name': 'Engineering Design Squad',
        'members': ('systems-engineer', 'product-manager', 'verifier', 'software-engineer', 'test-code-review-engineer'),
        'optional_members': ('product-manager', 'software-engineer', 'test-code-review-engineer'),
    },
}
SKILLS = ('frame-problem', 'investigate-question', 'review-paper', 'extract-paper-pdf', 'analyze-data',
          'run-experiment', 'deliver-slice', 'explain-work', 'design-solution',
          'ub-coding', 'ub-review', 'ub-design')


class Catalog:
    """Resolve installation names once. Local role and profile keys stay stable."""

    def __init__(self, prefix=''):
        if not isinstance(prefix, str) or (prefix and not re.fullmatch(r'[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-?', prefix)):
            raise ValueError('Prefix must use letters, digits and single hyphens, for example team-a')
        self.prefix = prefix.removesuffix('-')
        self.label = self.prefix + '-' if self.prefix else ''
        self.skills = {key: self.label.lower() + key for key in SKILLS}
        if any(len(name) > 64 for name in self.skills.values()):
            raise ValueError('Prefix makes a skill name longer than 64 characters')
        self.agents = {
            key: (self.label + name, [self.skills[skill] for skill in skills], description)
            for key, (name, skills, description) in SPECS.items()
        }
        self.output = Path('build/multica')
        if self.prefix:
            self.output /= Path('prefixes') / self.prefix

    def squad_name(self, key, custom=None):
        name = SQUADS[key]['name'] if custom is None else custom
        if not name.strip():
            raise ValueError('Squad name must be nonempty')
        return self.label + name

    def skill_references(self, text):
        """Rewrite method references without changing linked filenames or prose."""
        if not self.prefix:
            return text
        return re.sub(r'`([a-z0-9-]+)`', lambda m: f'`{self.skills.get(m[1], m[1])}`', text)

    def prompt(self, text):
        if not self.prefix:
            return text
        return (f'In this workspace resolve role and squad names only with the exact prefix '
                f'`{self.label}`. For example, use `{self.agents["test-code-review-engineer"][0]}` '
                'for independent software review. Never fall back to another team.\n\n'
                + self.skill_references(text))
