# Publishing this repository

Publish only the reviewed source repository: keep local workspace exports, audit logs, project experiments, configuration, and runtime evidence in ignored `obsolete/`, alongside `.multica`, `setup.local.toml`, and existing environment/configuration ignore rules.

## Review the public file set

Before committing, inspect staged, untracked, and ignored paths:

```bash
git status --short
git ls-files --cached --others --exclude-standard
git check-ignore obsolete/README.md .multica setup.local.toml
```

Include only reusable source, documentation, fictional examples, dependency pins, source attribution, and third-party license notices—excluding real workspace IDs, user conversations, private project data, local paths, credentials, and execution logs. Inspect `git diff --cached` before committing (ignore rules never untrack already-tracked files), run [local validation checks](../VALIDATION.md), and verify the generated plain-text `build/multica/{agents,squads}/*.md` prompts and `build/multica/bundle.json` SHA-256 skill inventory (no intermediate `.zip` archives are generated).

## Export a reviewed revision

Export from the reviewed commit so `export-ignore` rules apply (never via a raw filesystem ZIP or upload that sweeps in ignored files):

```bash
git archive --format=tar.gz --prefix=multica-engineer-practices/ \
  -o ../multica-engineer-practices-source.tar.gz HEAD
```

Archive `obsolete/` separately if needed (local compatibility links into it depend on its path), and audit Git history and remotes before changing repository visibility—pattern scans assist review but cannot detect undisclosed private identifiers known only to their owner.
