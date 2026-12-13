# Multica helper and CLI reference

Use the installed `multica-platform` references and command help for native options. See [coordination](coordination.md) for handoffs and [iteration](iteration.md) for Advisor and RSI. The [helper](../scripts/multica_collab.py) uses only the Python standard library.

## Issue state

- Use `--output json` in scripts. Keep diagnostic stderr separate from stdout to avoid misreading a successful write as a failure. Retry transient reads only. After uncertain delivery reconcile the current state first.
- Run `python3 -B "$helper" state-get --issue <id>` for the metadata object or add `--key <key>` for one value with its type. Native `issue metadata get` returns a bare scalar. `issue metadata list` returns a flat map.
- Write through `state-set --issue <id> --set key=value`. Repeat `--set` for more fields or force `key:string=value` for numeric-looking identifiers. The helper passes an explicit type to avoid converting a hexadecimal commit ID to a number. Use `--dry-run` for a preview. A sequence of metadata writes can partially succeed, so reconcile before retrying.
- Use `preflight` to check overlap. `issue runs --siblings` uses `task_id`, covers the active issue family and caps the response at 20 rows. Truncation on stderr means visibility is incomplete. It does not reserve files.

### Standard Super-Build Metadata Keys

| Domain | Keys & explicit `--type` |
| --- | --- |
| Slice / squad coordination | `phase` (`string`), `output_language` (`string`, e.g. `zh-CN` / `en`, inherited by child issues), `candidate_sha` and `reviewed_sha` (`string`), `repair_cycles_used` (`number`), `canonical_doc_id` (`string`), `dispatch_comment_id` (`string`), `expected_returns` (`number`), `last_processed_comment_id` (`string`), `last_verdict_comment_id` (`string`) |
| RSI Mandate & loop state | `autonomy_mode` (`string`: `off\|observe\|auto`), `target_branch` (`string`), `cycle` and `last_settled_cycle` (`number`), `auto_cycle_limit` (positive `number`, default 2), `consecutive_autonomy_cycles` (`number`), `consecutive_no_gain` (`number`), `landed_sha` and `last_gain_sha` (`string`), `key_node_required` (`bool`), `last_transition` (`string`), `last_human_steer_comment_id` and `key_node_after_comment_id` (`string`), `last_steer_via` (`member` or `personal-project`, records the verification route), `redline_paths` (`string` JSON array), `redline_digest` (`string` SHA-256) |

### Commit handoff

Use the delivery issue for one candidate at a time. The examples assume Bash, authorized issue metadata access and `$helper` pointing to `multica_collab.py`. Otherwise use the corresponding versioned evidence files. Keep values in the shell or a scoped file across tool calls. Cite the issue, review and ledger location. Never retype a digest.

**Author** — after committing and sharing the candidate, publish its ID directly from Git.

```bash
candidate=$(git -C "$repo" rev-parse --verify 'HEAD^{commit}') &&
python3 -B "$helper" state-set --issue "$issue" --set "candidate_sha=$candidate" >/dev/null
```

**Reviewer** — pin the commit before inspection and compare it to the author's record.

```bash
reviewed=$(git -C "$repo" rev-parse --verify 'HEAD^{commit}') &&
candidate=$(python3 -B "$helper" state-get --issue "$issue" --key candidate_sha |
  python3 -c 'import json, sys; print(json.load(sys.stdin)["value"])') &&
test "$candidate" = "$reviewed"
```

Stop on any mismatch. Only after an independent `PASS`, save the original reviewed value alongside the verdict. If the shell changed, reload that value from the saved evidence.

```bash
test -n "$reviewed" && test "$reviewed" = "$(git -C "$repo" rev-parse --verify HEAD)" &&
python3 -B "$helper" state-set --issue "$issue" --set "reviewed_sha=$reviewed" >/dev/null
```

**Landing owner** — confirm the current independent verdict, scope, checks and landing authorization separately. Metadata alone grants no approval. Read both pins together and stop on a missing or changed candidate. Capture the verified landing result for Lead before advancing the cycle.

The helper checks for pending feedback again before a forward push. If it stops, resolve affected evidence and confirm the candidate before retrying. For RSI, include the [measurement arguments](iteration.md#measurements) on `land` so its ledger entry identifies the hypothesis and cycle.

The helper holds the landing lock until `--verify-cmd` finishes. Apply any agreed deadline in the verification command itself. A nonzero exit, including a timeout, blocks the push. Redirect the command’s output to a file outside the worktree if you need a log.

```bash
reviewed=$(python3 -B "$helper" state-get --issue "$issue" | python3 -c '
import json, re, sys
m = json.load(sys.stdin)["metadata"]
pin = m["reviewed_sha"]
if pin != m["candidate_sha"] or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", pin):
    sys.exit("Review and candidate do not match")
print(pin)') &&
test -n "$suite" &&
receipt=$(python3 -B "$helper" land --issue "$issue" --repo "$repo" --target-branch "$target" \
  --expected-candidate-sha "$reviewed" --verify-cmd "$suite") &&
landed=$(printf '%s\n' "$receipt" | python3 -c 'import json, sys; print(json.load(sys.stdin)["landed_sha"])') &&
python3 -B "$helper" state-set --issue "$issue" --landed-sha "$landed" >/dev/null
```

If metadata publication fails after the push, reconcile the ledger and remote before retrying any step. For a later rollback, select the exact landing by issue, cycle and target in the ledger, check the record is unique, and pass its full ID as a quoted variable. Keep commands in records as evidence only.

## Managed checkouts

Use the assigned project resource from the runtime. A `local_directory` in worktree mode gives each run an isolated task branch. Keep `HEAD` on that branch with its initial commit in the ancestry. Never switch branches, detach, rewrite past the base or use the shared stash. Commit and share needed artifacts before the run ends. For a registered repo use `multica repo checkout <url> [--ref <ref>]` and work inside the returned directory. Never use `--fresh` over needed edits or unpushed commits.

On 0.15.0+ a checkout may contain only selected directories. Before claiming a missing test, dependency or redline, check the checkout scope. Expand an existing sparse tree with `git -C "$repo" sparse-checkout add <dir>` when authorized. A new checkout accepts `--sparse-paths` or `--no-sparse`. Verify the entire required scope before review or landing. Missing access or inputs block that check.

The target repo may declare ignored dependency paths in `.multica/worktree.toml`. Prefer `cow` for mutable dependencies. `shared` links to the same files across worktrees, so reserve it for safe shared data. Project defaults, host hooks and autopilot configuration belong to operators.

### Verified delivery

Use the [commit handoff](#commit-handoff) to publish the candidate, record the independent verdict and pass the reviewed revision to `land`. Keep the exact review, checks and authority separate. For an authorized development or integration branch, the helper serializes landings via `<git-common-dir>/multica-land.lock`, fetches and merges the target on the task branch, runs `--verify-cmd` and the redline check, pushes without force and verifies the remote. It records prior and new target revisions in `<git-common-dir>/multica-rsi-ledger.tsv`.

If manual delivery is authorized, capture the prior target revision by tool. Fetch and integrate the target cleanly on the task branch, verify the integrated tree and gates, push via `git push origin HEAD:<target_branch>` and compare remote HEAD with `git ls-remote`. Preserve both target revisions and a recovery plan. Follow required branch review or an explicit MR request using the project's native review route. Never use a protected release target for delegated development work.

### Recovery

For an authorized revert, read `$landed` by tool from the unique record for the issue, cycle and branch. Run `land --issue "$issue" --repo "$repo" --target-branch "$target" --revert "$landed" --verify-cmd "$suite"` from a clean task worktree at the recorded landing with the same ledger. The helper checks both remote and local tips, restores the complete prior tree in a new commit, verifies tree equality and records the revert after remote readback. Escalate old, missing or ambiguous history, newly created branches or later changes for manual review. Never evaluate ledger text as shell commands.

### Guardrails

On authorized hosts, `install-git-hooks --repo <dir>` installs a self-contained `pre-push` hook and helper in the Git common directory. It refuses conflicting hook paths. `install-git-hooks --global` is an explicit host-wide operator choice for future checkouts. `pre-push-check` guards protected targets, non-fast-forward updates and locked redlines. For supported runtimes `guard-hook` accepts PreToolUse JSON on stdin, with `--repo`, `--issue`, `--worktree`, `--allow-dir` and `--redline-path` as applicable. A denial exits 2. Never bypass a guard.
