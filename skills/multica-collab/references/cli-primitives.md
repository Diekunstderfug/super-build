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
| Slice / squad coordination | `phase` (`string`), `output_language` (`string`, e.g. `zh-CN` / `en`), `candidate_sha` and `reviewed_sha` (`string`), `repair_cycles_used` (`number`), `canonical_doc_id` (`string`), `dispatch_comment_id` (`string`), `expected_returns` (`number`), `last_processed_comment_id` (`string`) |
| Advisor & RSI state | `advisor_severity` (`string`: `none\|nit\|concern\|blocker\|consumed`), `advisor_last_comment_id` (`string`), `advisor_recommend` (`string`), `advisor_notes` (`string`), `autonomy_mode` (`string`: `off\|observe\|auto`), `target_branch` (`string`), `cycle` (`number`), `auto_cycle_limit` (positive `number`, default 2), `landed_sha` (`string`), `key_node_required` (`bool`), `redline_paths` (`string` JSON array), `redline_digest` (`string` SHA-256) |

### Compare a repair

Take the last examined commit for this finding from its review record. A prior failed review may have no `reviewed_sha`, which is reserved for a pass. Capture the full ID by tool and compare it with the checked-out repair.

```bash
python3 -B "$helper" preflight --issue "$issue" --repo "$repo" --previous-candidate "$previous"
```

Confirm `repair.candidate_sha` is the intended version. The comparison covers committed content only. `same_commit` and `same_tree` distinguish a repeat from a new commit with identical content. `changed_files` counts affected paths with renames split into removal and addition. `paths` shows at most 20. Inspect the actual diff and closure evidence for the finding, including changes outside that sample. A different commit or a dirty worktree alone proves no repair.

If the comparison is unavailable, recover the versioned evidence before claiming a change. A new reproduction, corrected test input or newly available environment can warrant an independent check on unchanged code. Record what changed, the check and its outcome in the existing finding. Keep unchanged resubmissions and interrupted checks out of `repair_cycles_used`.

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

**Landing owner** — confirm the independent verdict, scope, checks and authority. The caller supplies the approved commit via `--expected-candidate-sha`. With an issue, read both pins together as below. Without one, take the ID from the versioned review record. The helper checks Git against that ID. The caller remains responsible for matching it to the verdict.

For RSI, include the [measurement arguments](iteration.md#measurements) on `land` so its ledger entry identifies the hypothesis and cycle.

For forward landings, `--verify-cmd` runs before acquiring the landing lock (so sibling worktrees are not blocked while tests run). Apply any agreed deadline in the verification command itself. A nonzero exit blocks the push and reports the tail of command output.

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

Use the [commit handoff](#commit-handoff) for an authorized development or integration branch. `land` serializes work via `<git-common-dir>/multica-land.lock`. An existing target must be able to fast-forward to the reviewed commit. The helper runs the supplied checks, rechecks the target and `HEAD`, pushes the fixed commit ID without force, verifies the remote and records both revisions in `<git-common-dir>/multica-rsi-ledger.tsv`.

If the target has moved, fetch it and assess the change against the agreement. If the target can still fast-forward to the approved commit and the evidence holds, reuse that approval. If integration is needed and allowed, prepare it on the task branch and submit the new commit for checks and independent review before retrying `land`. A target change alone establishes no gain or loss.

For authorized manual delivery, capture the prior target, confirm the fast-forward and push the full reviewed ID with `git push origin "${reviewed}^{commit}:refs/heads/$target"`. Compare the remote revision with `git ls-remote` and preserve both revisions and a recovery plan. Follow required branch review or an explicit MR request using the project's native review route. Never use a protected release target for delegated development work.

### Recovery

For an authorized revert, read `$landed` by tool from the unique record for the issue, cycle and branch. Run `land --issue "$issue" --repo "$repo" --target-branch "$target" --revert "$landed" --verify-cmd "$suite"` from a clean task worktree at the recorded landing with the same ledger. The helper checks both remote and local tips, restores the complete prior tree in a new commit, verifies tree equality and records the revert after remote readback. Escalate old, missing or ambiguous history, newly created branches or later changes for manual review. Never evaluate ledger text as shell commands.
