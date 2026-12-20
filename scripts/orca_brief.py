#!/usr/bin/env python3
"""Render a Super Build assignment for Orca from the shared role and squad sources."""

import argparse

import prepare
from catalog import COLLABORATION_SKILL, SPECS, SQUADS


def brief(role, squad=None, *, root=prepare.ROOT):
    if role not in SPECS or (squad is not None and squad not in SQUADS):
        raise ValueError('Unknown Super Build role or squad')
    label, skills, _ = SPECS[role]
    lines = [prepare.agent_instructions(root, role, 'orca-collab')]
    if squad is not None:
        team = SQUADS[squad]
        if role != 'lead' and role not in team['members']:
            raise ValueError(f'{label} is not a member of {team["name"]}')
        lines.append(f'小队流程 · {team["name"]}')
        lines.append(prepare.squad_instructions(root, squad))

    lines.append('## 本机方法\n\n按需读取原文，文中的相对路径以技能目录为准。')
    for skill in skills:
        base = root
        if skill == COLLABORATION_SKILL:
            base = root / 'integrations/orca'
            skill = 'orca-collab'
        files = prepare.skill_files(base, skill)
        entry = base / 'skills' / skill / 'SKILL.md'
        metadata = prepare.parse_skill_frontmatter(files['SKILL.md'].decode(), entry)
        lines.append(f'- {entry} · {metadata["description"]}')
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('role', choices=SPECS)
    parser.add_argument('--squad', choices=SQUADS)
    args = parser.parse_args()
    try:
        print(brief(args.role, args.squad))
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
