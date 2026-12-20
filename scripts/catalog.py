"""Single registry for generated roles, skill bindings and squad membership."""

from pathlib import Path
import re

COLLABORATION_SKILL = 'multica-collab'
SHARED_SKILLS = (COLLABORATION_SKILL, 'team-memory', 'check-host-resources')

SPECS = {
    'lead': ('Lead', ['frame-problem', 'plan-work', 'rsi-cycle', *SHARED_SKILLS], 'Coordinates specialist work and human decisions'),
    'scout': ('Scout', ['investigate-question', 'frame-problem', *SHARED_SKILLS], 'Explores questions and evidence'),
    'paper-reviewer': ('Paper Reviewer', ['review-paper', 'extract-paper-pdf', 'investigate-question', *SHARED_SKILLS], 'Reviews papers and literature'),
    'analyst': ('Analyst', ['analyze-data', 'run-experiment', 'frame-problem', 'ub-coding', 'rsi-cycle', *SHARED_SKILLS], 'Owns analysis and measurement contracts'),
    'systems-engineer': ('Systems Engineer', ['design-solution', 'frame-problem', 'ub-design', 'rsi-cycle', *SHARED_SKILLS], 'Owns domain models, architecture and system contracts'),
    'software-engineer': ('Software Engineer', ['deliver-slice', 'run-experiment', 'ub-coding', *SHARED_SKILLS], 'Implements authorized software and developer tests'),
    'test-code-review-engineer': ('Test & Code Review Engineer', ['deliver-slice', 'ub-review', *SHARED_SKILLS], 'Independently reviews software and test effectiveness'),
    'verifier': ('Verifier', ['run-experiment', 'design-solution', *SHARED_SKILLS], 'Independently assesses scientific, measurement and design evidence'),
    'product-manager': ('Product Manager', ['frame-problem', 'explain-work', *SHARED_SKILLS], 'Clarifies stakeholder needs, requirements and success measures'),
    'advisor': ('Advisor', ['frame-problem', 'plan-work', 'rsi-cycle', *SHARED_SKILLS], 'Independent second opinion on hypotheses, plans and stop-or-continue ROI'),
}
ROLES = tuple(SPECS)
SQUAD_HANDOFF_MODE = 'direct'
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
        'members': ('systems-engineer', 'product-manager', 'verifier', 'software-engineer', 'test-code-review-engineer', 'advisor'),
        'optional_members': ('product-manager', 'software-engineer', 'test-code-review-engineer', 'advisor'),
    },
    'rsi-loop': {
        'name': 'RSI Iteration Squad',
        'members': ('scout', 'paper-reviewer', 'analyst', 'systems-engineer', 'software-engineer', 'test-code-review-engineer', 'verifier', 'product-manager', 'advisor'),
        'optional_members': ('scout', 'paper-reviewer', 'analyst', 'systems-engineer', 'verifier', 'product-manager', 'advisor'),
    },
}
SKILLS = ('frame-problem', 'plan-work', 'investigate-question', 'review-paper', 'extract-paper-pdf', 'analyze-data',
          'run-experiment', 'deliver-slice', 'explain-work', 'design-solution',
          'ub-coding', 'ub-review', 'ub-design', 'rsi-cycle', *SHARED_SKILLS)


def add_prefix_options(parser, *, from_config=False):
    parser.add_argument('--prefix', default=None if from_config else '',
                        help='Prefix for agents. Squads inherit it unless configured separately.')
    parser.add_argument('--squad-prefix', help='Override the squad prefix only. Pass an empty string for unprefixed squads.')


def normalize_prefix(value, field):
    if not isinstance(value, str) or (value and not re.fullmatch(r'[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-?', value)):
        raise ValueError(f'{field} must use letters, digits and single hyphens, for example team-a')
    return value.removesuffix('-')


class Catalog:
    """Resolve installation names once. Local role and profile keys stay stable."""

    def __init__(self, prefix='', squad_prefix=None):
        self.prefix = normalize_prefix(prefix, 'Prefix')
        self.squad_prefix = (self.prefix if squad_prefix is None
                             else normalize_prefix(squad_prefix, 'Squad prefix'))
        self.label = self.prefix + '-' if self.prefix else ''
        self.squad_label = self.squad_prefix + '-' if self.squad_prefix else ''
        self.agents = {
            key: (self.label + name, skills, description)
            for key, (name, skills, description) in SPECS.items()
        }
        # Dots and underscores cannot occur in a prefix. Keep existing paths and
        # pilot identities for unprefixed and single-prefix installations.
        self.installation_key = self.prefix
        if self.prefix != self.squad_prefix:
            self.installation_key = f'{self.prefix or "_"}.{self.squad_prefix or "_"}'
        self.output = Path('build/multica')
        if self.installation_key:
            self.output /= Path('prefixes') / self.installation_key

    def squad_name(self, key, custom=None):
        name = SQUADS[key]['name'] if custom is None else custom
        if not name.strip():
            raise ValueError('Squad name must be nonempty')
        return self.squad_label + name

    def prompt(self, text, *, squad=False):
        # A shared agent can serve squads with different display prefixes.
        # Keep the squad naming rule in the squad's instructions.
        if not self.prefix and not (squad and self.squad_prefix):
            return text
        roles = f'the exact prefix `{self.label}`' if self.label else 'no prefix'
        if squad:
            squads = f'the exact prefix `{self.squad_label}`' if self.squad_label else 'no prefix'
            route = f'Use {squads} for squad names. '
        else:
            route = 'When assigned to a squad, use its actual name. Squad names may have a different prefix. '
        return (route + f'Use {roles} for role names, including `{self.agents["lead"][0]}` '
                f'and `{self.agents["test-code-review-engineer"][0]}`. Use the verified roster for routing. '
                'Use the shared skill names as written.\n\n'
                + text)
