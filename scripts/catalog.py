"""Single registry for generated roles, skill bindings and squad membership."""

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
