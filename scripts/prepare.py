#!/usr/bin/env python3
"""Prepare local Multica instructions and complete skill archives; no network calls."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
from catalog import Catalog, ROLES, SQUADS, SKILLS, add_prefix_options

SQUAD_POLICY_COMMON = {
    profile: ("squads/research-common.md" if profile == "open-research" else "squads/common.md")
    for profile in SQUADS
}
RESOURCE_DIRS = {"references", "assets", "templates"}
# Workers receive their own prompts even when the squad policy stays with Lead.
SOFTWARE_HANDOFF = "skills/deliver-slice/references/software-handoff.md"
HANDOFF_ROLES = {"lead", "software-engineer", "test-code-review-engineer"}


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


def skill_files(root, name):
    base = checked_path(root, f"skills/{name}")
    # All current resources are Markdown. Fail on unexpected content rather than
    # silently omitting resources or shipping caches, credentials, or local files.
    read_text(root, f"skills/{name}/SKILL.md")
    files = {}

    def visit(directory):
        for path in sorted(directory.iterdir()):
            checked_path(root, path.relative_to(root))
            relative = path.relative_to(base)
            if path.is_dir():
                if relative.parts[0] not in RESOURCE_DIRS or any(
                    part.startswith(".") or part == "__pycache__" for part in relative.parts
                ):
                    raise ValueError(f"Unexpected skill directory: {path.relative_to(root)}")
                visit(path)
            elif path.is_file() and (
                relative == Path("SKILL.md")
                or len(relative.parts) > 1
                and relative.parts[0] in RESOURCE_DIRS
                and path.suffix == ".md"
                and not any(part.startswith(".") for part in relative.parts)
            ):
                files[relative.as_posix()] = path.read_bytes()
            else:
                raise ValueError(f"Unexpected skill resource: {path.relative_to(root)}")

    visit(base)
    return dict(sorted(files.items()))


def make_archive(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, content)
    return buffer.getvalue()


def digest(content):
    return hashlib.sha256(content).hexdigest()


def installation_files(root, key, catalog):
    """Import uses SKILL.md for identity. Keep it in sync with the archive name."""
    files = skill_files(root, key)
    header = f"---\nname: {key}\n".encode()
    if not files["SKILL.md"].startswith(header):
        raise ValueError(f"Expected skill name {key} at the start of SKILL.md")
    if catalog.prefix:
        files["SKILL.md"] = files["SKILL.md"].replace(
            header, f"---\nname: {catalog.skills[key]}\n".encode(), 1
        )
        files = {path: catalog.skill_references(data.decode()).encode() for path, data in files.items()}
    return files


def prepare(root=ROOT, catalog=None):
    root = Path(root)
    catalog = catalog or Catalog()
    # Prepare every byte before creating output directories. Missing, empty, or
    # unsafe sources must not leave a partly refreshed bundle.
    common = read_text(root, "agents/common.md")
    handoff = read_text(root, SOFTWARE_HANDOFF)
    prompts = {}
    for role in ROLES:
        body = read_text(root, f"agents/{role}.md")
        if role in HANDOFF_ROLES:
            body += "\n\n" + handoff
        prompts[f"agents/{role}.md"] = catalog.prompt(common + "\n\n" + body + "\n")
    for profile in SQUADS:
        squad_common = read_text(root, SQUAD_POLICY_COMMON[profile])
        prompts[f"squads/{profile}.md"] = catalog.prompt(
            squad_common + "\n\n" + read_text(root, f"squads/{profile}.md") + "\n", squad=True
        )
    # Preserve the original default path for existing manual installation steps.
    prompts["squad.md"] = prompts["squads/research-engineering.md"]
    outputs = {name: content.encode("utf-8") for name, content in prompts.items()}
    manifest = {
        "format": "local-instruction-bundle-v3",
        "description": "Local file inventory; not a Multica import schema.",
        "squads": {
            profile: {**metadata, "name": catalog.squad_name(profile),
                      "instructions": f"squads/{profile}.md", "leader": "lead"}
            for profile, metadata in SQUADS.items()
        },
        "files": {
            name: {"sha256": digest(outputs[name]), "words": len(content.split())}
            for name, content in prompts.items()
        },
        "skills": {},
    }
    for key, name in catalog.skills.items():
        files = installation_files(root, key, catalog)
        archive_name = f"skills/{name}.zip"
        outputs[archive_name] = make_archive(files)
        manifest["skills"][name] = {
            "archive": archive_name,
            "sha256": digest(outputs[archive_name]),
            "entrypoint": "SKILL.md",
            "files": {
                path: {"sha256": digest(content), "bytes": len(content)}
                for path, content in files.items()
            },
        }
    outputs["bundle.json"] = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")

    destination = checked_path(root, catalog.output)
    for name in outputs:
        output = checked_path(root, catalog.output / name)
        if output.exists() and not output.is_file():
            raise ValueError(f"Output is not a regular file: {output}")
        for parent in output.parents:
            if parent == root:
                break
            if parent.exists() and not parent.is_dir():
                raise ValueError(f"Output parent is not a directory: {parent}")

    for name, content in outputs.items():
        output = destination / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(content)
    print(f"Prepared {len(ROLES)} reusable agent instructions, {len(SQUADS)} squad policies, and {len(SKILLS)} complete skill archives.")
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
