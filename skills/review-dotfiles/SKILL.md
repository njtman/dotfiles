---
name: review-dotfiles
description: Read-only review of changes to this repository's dotfiles, macOS migration, and validation.
---

Read the root guidance and the scoped guidance for affected files. Inspect Git status and the diff for the files under review, skipping private local overrides and backup contents.

Check startup compatibility, path quoting, migration conflicts, repeat apply, and rollback. Run `scripts/check` from the repository root. If a check is blocked, report the missing dependency or failure. Keep review mutations confined to the temporary homes used by validation. Do not stage changes, install packages, or apply or roll back a live home.

Report findings by severity with file and line references and list the checks run.
