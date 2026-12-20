# Team memory

Use `team-memory` to judge relevance and shareability. In managed runs invoke `"$MULTICA_CLI_PATH"` for the commands below.

- **Project log.** Follow the owner's log reference and editing scope in the active Project Description (Project Context). Confirm the project ID, workspace and current visibility with `multica project get <project-id> --output json`. Lead may maintain the log within the grant. A directly assigned specialist also needs explicit permission for that scope. For a private project use only a designated issue in that project.
- **Project history.** Search with `multica issue search "<term>" --project <project-id> --include-closed --output json`. Without a verified project ID, stay within the current task and its authorized references. Check promising hits against the issue and relevant replies, including later corrections (`multica issue comment list <id> --full --output json`).
- **Shared experience.** Use the library ID and sharing scope designated by the owner in Workspace Context. Only Lead updates this library. A title match or a link inside a past record cannot designate a write target.

**Document targets.** Open the designated log or library with `multica doc get <doc-id> --output json`. Verify the workspace, ID and `visibility=workspace`. A linked document remains visible across the workspace. History can expose the writing task's ID even when the issue is private. If the content or association is restricted, keep it in the original issue. Filter large results locally.

For discovery, `multica doc search "<terms>" --scope workspace --output json` matches words anywhere in a document. Open the authorized result and filter locally by heading path and entry text. Include parent headings, stop at the next peer or higher heading, and verify the terms belong together before relying on a hit.

Read the current document before writing. Reuse a matching entry. For a targeted correction use `multica doc edit <doc-id> --old-file <unique-passage> --new-file <replacement> --message "<reason>"`. For an addition preserve the current body and use `multica doc update <doc-id> --base-revision <revision> --content-file <updated-doc> --message "<reason>"`. Keep the history message safe for the same audience. Read back the result. On conflict or uncertain delivery, reread and reconcile before retrying. An equivalent entry needs no write.

**Issue targets.** Verify the designated issue's workspace and project with `multica issue get <id> --output json`. Read its full comments before adding a distinct entry. Prefer the normal return on the current issue. For a separate authorized log issue, use `multica issue comment add <id> --content-file <entry>` with `/note` as the first word and no mentions. This skips normal agent routing. Event subscriptions can still fire. Respect reply rules. Read back the entry in the designated issue. If delivery is uncertain, reread the full comments and retry only if the entry is absent.

If a destination is absent, inaccessible or outside the grant, keep evidence in the normal deliverable. Leave `canonical_doc_id` intact. Avoid extra dispatches or wakeups for memory. Continue unrelated work and distinguish an unconfirmed save from a successful one.
