#!/usr/bin/env python3
"""Prepare local Multica instructions and validate UTF-8 skill sources; no network calls."""

import argparse
import hashlib
import json
from pathlib import Path
import re

from catalog import Catalog, COLLABORATION_SKILL, ROLES, SQUADS, SKILLS, SQUAD_HANDOFF_MODE, add_prefix_options

ROOT = Path(__file__).resolve().parents[1]

SQUAD_POLICY_COMMON = {
    profile: ("squads/research-common.md" if profile == "open-research" else "squads/common.md")
    for profile in SQUADS
}
RESOURCE_ALLOWLIST = {
    "references": {".md"},
    "templates": {".md"},
    "scripts": {".py", ".sh"},
    "assets": {".md", ".json", ".csv", ".svg"},
}
RESOURCE_DIRS = set(RESOURCE_ALLOWLIST)
SKILL_REPO_PATH_RE = re.compile(r"`((?:agents|squads|docs|integrations)/[^`\s]+)`")
MAX_SKILL_ENTRYPOINT_BYTES = 1_048_576
MAX_SKILL_FILES = 512
MAX_SKILL_TOTAL_BYTES = 8_388_608


def checked_path(root, relative):
    """Reject traversal and symlinks before reading sources or writing outputs."""
    relative = Path(relative)
    if relative.is_absolute() or ".." in relative.parts or "\\" in str(relative):
        raise ValueError(f"Refusing path outside the repository: {relative}")
    current = root
    for part in (None, *relative.parts):
        if part is not None:
            current = current / part
        if current.is_symlink():
            raise ValueError(f"Refusing symlink: {current}")
    return current


def read_text(root, relative):
    content = checked_path(root, relative).read_text(encoding="utf-8").strip()
    if not content:
        raise ValueError(f"Source is empty: {relative}")
    return content


def validate_utf8_nonempty(content, display):
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"Invalid UTF-8 in skill resource: {display}") from error
    if not text.strip():
        raise ValueError(f"Source is empty: {display}")
    return text


def parse_skill_frontmatter(text, display):
    normalized = text.replace("\r\n", "\n")
    if not normalized.startswith("---\n"):
        raise ValueError(f"Missing YAML frontmatter in skill entrypoint: {display}")
    end = normalized.find("\n---\n", 4)
    if end == -1:
        if normalized.endswith("\n---"):
            end = len(normalized) - 4
        else:
            raise ValueError(f"Unterminated YAML frontmatter in skill entrypoint: {display}")
    block = normalized[4:end].split("\n")
    fields = {}
    current_key = None
    block_style = None
    block_lines = []

    def flush_block():
        nonlocal current_key, block_style, block_lines
        if current_key is not None:
            sep = " " if block_style == ">" else "\n"
            fields[current_key] = sep.join(line.strip() for line in block_lines if line.strip()).strip()
            current_key = None
            block_style = None
            block_lines = []

    for raw_line in block:
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            if current_key is not None:
                block_lines.append("")
            continue
        if current_key is not None and (raw_line.startswith(" ") or raw_line.startswith("\t")):
            block_lines.append(raw_line)
            continue
        flush_block()
        if ":" not in raw_line or raw_line[0].isspace():
            raise ValueError(f"Invalid YAML frontmatter line in {display}: {raw_line!r}")
        key, raw_val = raw_line.split(":", 1)
        key = key.strip()
        val = raw_val.strip()
        # A quoted description can contain both a mapping separator and a literal #.
        if quoted := re.fullmatch(r"'((?:[^']|'')*)'(?:\s+#.*)?", val):
            fields[key] = quoted[1].replace("''", "'").strip()
            continue
        if quoted := re.fullmatch(r'"((?:[^"\\]|\\.)*)"(?:\s+#.*)?', val):
            fields[key] = re.sub(r'\\(["\\])', r'\1', quoted[1]).strip()
            continue
        val = re.split(r"(?:^|\s)#", val, maxsplit=1)[0].rstrip()
        if val in (">", ">-", "|", "|-"):
            current_key = key
            block_style = ">" if val.startswith(">") else "|"
            block_lines = []
        elif key in ("name", "description") and re.search(r":(?:[ \t]|$)", val):
            raise ValueError(f"Quote the {key} value containing a YAML mapping separator in {display}")
        else:
            fields[key] = val
    flush_block()

    name = fields.get("name", "").strip()
    description = fields.get("description", "").strip()
    if not name or not description:
        raise ValueError(f"Skill frontmatter requires non-empty name and description: {display}")
    return {"name": name, "description": description}


def check_allowed_skill_file(rel_root, relative):
    if any(part.startswith(".") or part == "__pycache__" for part in relative.parts):
        raise ValueError(f"Unexpected skill resource: {rel_root}")
    if relative == Path("SKILL.md"):
        return
    section = relative.parts[0] if len(relative.parts) > 1 else None
    if section not in RESOURCE_ALLOWLIST or relative.suffix not in RESOURCE_ALLOWLIST[section]:
        raise ValueError(f"Unexpected skill resource: {rel_root}")


def validate_skill_content(rel_root, relative, content, expected_name=None):
    text = validate_utf8_nonempty(content, rel_root)
    if relative == Path("SKILL.md"):
        if len(content) > MAX_SKILL_ENTRYPOINT_BYTES:
            raise ValueError(
                f"Skill entrypoint exceeds {MAX_SKILL_ENTRYPOINT_BYTES} bytes: {rel_root}"
            )
        frontmatter = parse_skill_frontmatter(text, rel_root)
        if expected_name is not None and frontmatter["name"] != expected_name:
            raise ValueError(
                f"Skill frontmatter name {frontmatter['name']!r} does not match {expected_name!r}: {rel_root}"
            )
    if relative.suffix == ".md":
        match = SKILL_REPO_PATH_RE.search(text)
        if match:
            raise ValueError(f"Skill references repo-only path {match.group(0)} in {rel_root}")


def skill_files(root, name):
    base = checked_path(root, f"skills/{name}")
    # Allow only vetted Open Agent Skills UTF-8 text layouts. Fail closed on
    # unexpected or binary content rather than omitting resources or shipping secrets/caches.
    read_text(root, f"skills/{name}/SKILL.md")
    files = {}

    def visit(directory):
        for path in sorted(directory.iterdir()):
            rel_root = path.relative_to(root)
            checked_path(root, rel_root)
            relative = path.relative_to(base)
            if path.is_dir():
                if relative.parts[0] not in RESOURCE_DIRS or any(
                    part.startswith(".") or part == "__pycache__" for part in relative.parts
                ):
                    raise ValueError(f"Unexpected skill directory: {rel_root}")
                visit(path)
            elif path.is_file():
                check_allowed_skill_file(rel_root, relative)
                content = path.read_bytes()
                validate_skill_content(rel_root, relative, content, expected_name=name)
                files[relative.as_posix()] = content
            else:
                raise ValueError(f"Unexpected skill resource: {rel_root}")

    visit(base)
    if len(files) > MAX_SKILL_FILES:
        raise ValueError(
            f"Skill {name} exceeds {MAX_SKILL_FILES} files ({len(files)})"
        )
    total_bytes = sum(len(content) for content in files.values())
    if total_bytes > MAX_SKILL_TOTAL_BYTES:
        raise ValueError(
            f"Skill {name} exceeds {MAX_SKILL_TOTAL_BYTES} uncompressed bytes ({total_bytes})"
        )
    return dict(sorted(files.items()))


def digest(content):
    return hashlib.sha256(content).hexdigest()


def agent_instructions(root, role, collaboration_skill):
    common = read_text(root, "agents/common.md")
    body = read_text(root, f"agents/{role}.md")
    return f"{common}\n\nUse `{collaboration_skill}` for platform coordination.\n\n{body}\n"


def squad_instructions(root, profile):
    common = read_text(root, SQUAD_POLICY_COMMON[profile])
    return common + "\n\n" + read_text(root, f"squads/{profile}.md") + "\n"


def prepare(root=ROOT, catalog=None):
    root = Path(root)
    catalog = catalog or Catalog()
    # Prepare every byte before creating output directories. Missing, empty, or
    # unsafe sources must not leave a partly refreshed bundle.
    prompts = {}
    for role in ROLES:
        prompts[f"agents/{role}.md"] = catalog.prompt(agent_instructions(root, role, COLLABORATION_SKILL))
    for profile in SQUADS:
        prompts[f"squads/{profile}.md"] = catalog.prompt(squad_instructions(root, profile), squad=True)
    # Preserve the original default path for existing manual installation steps.
    prompts["squad.md"] = prompts["squads/research-engineering.md"]
    outputs = {name: content.encode("utf-8") for name, content in prompts.items()}
    manifest = {
        "format": "local-instruction-bundle-v3",
        "description": "Local file inventory; not a Multica import schema.",
        "squads": {
            profile: {
                **metadata,
                "name": catalog.squad_name(profile),
                "instructions": f"squads/{profile}.md",
                "leader": "lead",
                "handoff_mode": SQUAD_HANDOFF_MODE,
            }
            for profile, metadata in SQUADS.items()
        },
        "files": {
            name: {"sha256": digest(outputs[name]), "words": len(content.split())}
            for name, content in prompts.items()
        },
        "skills": {},
    }
    for name in SKILLS:
        files = skill_files(root, name)
        frontmatter = parse_skill_frontmatter(
            files["SKILL.md"].decode("utf-8"), f"skills/{name}/SKILL.md"
        )
        manifest["skills"][name] = {
            "description": frontmatter["description"],
            "entrypoint": "SKILL.md",
            "files": {
                path: {"sha256": digest(content), "bytes": len(content)}
                for path, content in files.items()
            },
        }
    outputs["bundle.json"] = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")

    destination = checked_path(root, catalog.output)
    for parent in (destination, *destination.parents):
        if parent == root:
            break
        if parent.exists() and not parent.is_dir():
            raise ValueError(f"Output parent is not a directory: {parent}")

    existing_files = []
    existing_dirs = []

    def scan_existing(directory):
        for entry in sorted(directory.iterdir()):
            if entry.is_symlink():
                raise ValueError(f"Refusing symlink: {entry}")
            if entry.is_dir():
                # Each prefixed installation manages its own stale outputs.
                if not catalog.installation_key and entry == destination / "prefixes":
                    continue
                scan_existing(entry)
                existing_dirs.append(entry)
            elif entry.is_file():
                existing_files.append(entry)
            else:
                raise ValueError(f"Output is not a regular file: {entry}")

    if destination.exists():
        scan_existing(destination)

    for name in outputs:
        output = checked_path(root, catalog.output / name)
        if output.exists() and not output.is_file():
            raise ValueError(f"Output is not a regular file: {output}")
        for parent in output.parents:
            if parent in (destination, root):
                break
            if parent.exists() and not parent.is_dir():
                raise ValueError(f"Output parent is not a directory: {parent}")

    for name, content in outputs.items():
        output = destination / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(content)

    expected_paths = {destination / name for name in outputs}
    for stale in existing_files:
        if stale not in expected_paths:
            stale.unlink()
    for directory in existing_dirs:
        if directory.exists() and not any(directory.iterdir()):
            directory.rmdir()

    print(f"Prepared {len(ROLES)} reusable agent instructions, {len(SQUADS)} squad policies, and {len(SKILLS)} validated UTF-8 skill inventories.")
    print(f"Outputs: {catalog.output}/. The manifest is a local inventory, not a Multica import schema.")
    print("No live agents, skills, squads, or issues were changed.")
    return manifest


if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        add_prefix_options(parser)
        args = parser.parse_args()
        prepare(catalog=Catalog(args.prefix, args.squad_prefix))
    except (OSError, ValueError) as error:
        raise SystemExit(f"Preparation failed: {error}") from error
