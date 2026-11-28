#!/usr/bin/env python3
"""Prepare local Multica instructions and complete skill archives; no network calls."""

import hashlib
import io
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
from catalog import ROLES, SQUADS, SKILLS

SQUAD_POLICY_COMMON = {
    profile: ("squads/research-common.md" if profile == "open-research" else "squads/common.md")
    for profile in SQUADS
}
RESOURCE_ALLOWLIST = {
    "references": {".md"},
    "templates": {".md"},
    "scripts": {".py", ".sh"},
    "assets": {".md", ".json", ".csv", ".svg", ".png"},
}
RESOURCE_DIRS = set(RESOURCE_ALLOWLIST)
MAX_SKILL_ENTRYPOINT_BYTES = 1_048_576
MAX_SKILL_FILES = 512
MAX_SKILL_TOTAL_BYTES = 8_388_608
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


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


def check_allowed_skill_file(rel_root, relative):
    if any(part.startswith(".") or part == "__pycache__" for part in relative.parts):
        raise ValueError(f"Unexpected skill resource: {rel_root}")
    if relative == Path("SKILL.md"):
        return
    section = relative.parts[0] if len(relative.parts) > 1 else None
    if section not in RESOURCE_ALLOWLIST or relative.suffix not in RESOURCE_ALLOWLIST[section]:
        raise ValueError(f"Unexpected skill resource: {rel_root}")


def validate_skill_content(rel_root, relative, content):
    if relative == Path("SKILL.md"):
        validate_utf8_nonempty(content, rel_root)
        if len(content) > MAX_SKILL_ENTRYPOINT_BYTES:
            raise ValueError(
                f"Skill entrypoint exceeds {MAX_SKILL_ENTRYPOINT_BYTES} bytes: {rel_root}"
            )
        return
    if relative.suffix == ".png":
        if not content:
            raise ValueError(f"Source is empty: {rel_root}")
        if not content.startswith(PNG_MAGIC) or len(content) <= len(PNG_MAGIC):
            raise ValueError(f"Invalid PNG header in skill resource: {rel_root}")
        return
    validate_utf8_nonempty(content, rel_root)


def skill_files(root, name):
    base = checked_path(root, f"skills/{name}")
    # Allow only vetted Open Agent Skills layouts and formats. Fail closed on
    # unexpected content rather than omitting resources or shipping secrets/caches.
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
                validate_skill_content(rel_root, relative, content)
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


def make_archive(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in sorted(files.items()):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            mode = 0o100755 if Path(name).parts[0] == "scripts" else 0o100644
            entry.external_attr = mode << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, content)
    return buffer.getvalue()


def digest(content):
    return hashlib.sha256(content).hexdigest()


def prepare(root=ROOT):
    root = Path(root)
    # Prepare every byte before creating output directories. Missing, empty, or
    # unsafe sources must not leave a partly refreshed bundle.
    common = read_text(root, "agents/common.md")
    prompts = {}
    for role in ROLES:
        body = read_text(root, f"agents/{role}.md")
        prompts[f"agents/{role}.md"] = common + "\n\n" + body + "\n"
    for profile in SQUADS:
        squad_common = read_text(root, SQUAD_POLICY_COMMON[profile])
        prompts[f"squads/{profile}.md"] = (
            squad_common + "\n\n" + read_text(root, f"squads/{profile}.md") + "\n"
        )
    # Preserve the original default path for existing manual installation steps.
    prompts["squad.md"] = prompts["squads/research-engineering.md"]
    outputs = {name: content.encode("utf-8") for name, content in prompts.items()}
    manifest = {
        "format": "local-instruction-bundle-v3",
        "description": "Local file inventory; not a Multica import schema.",
        "squads": {
            profile: {**metadata, "instructions": f"squads/{profile}.md", "leader": "lead"}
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

    destination = checked_path(root, "build/multica")
    for name in outputs:
        output = checked_path(root, Path("build/multica") / name)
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
    print("Outputs: build/multica/. The manifest is a local inventory, not a Multica import schema.")
    print("No live agents, skills, squads, or issues were changed.")


if __name__ == "__main__":
    try:
        prepare()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Preparation failed: {error}") from error
