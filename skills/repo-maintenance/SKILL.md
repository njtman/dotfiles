---
name: repo-maintenance
description: Clean up a repository, review repository health, wrap up a project, find branches safe to delete, or handle housekeeping after a merged PR. Use for targeted or comprehensive maintenance.
---

# Maintain one repository

Match the request. Questions get recommendations only. After a merge, limit work to that PR, its linked issues and branch housekeeping. Do a broader review only when requested. Preserve work and obtain authorization before deletion or external changes.

## Branches

1. Read project instructions. Inspect `git status --short --branch`, `git branch -avv`, remotes, upstreams and `git worktree list --porcelain`. Confirm the GitHub owner/repo, remote and actual default branch with gh repo view. Check fetch refspecs. Fetch the relevant remote with `git fetch --no-prune REMOTE` before judging merges. Use `git remote prune --dry-run REMOTE` for stale tracking refs. If access, history or identity is uncertain, keep affected branches.
2. Protect default, backup, release, long-lived and other worktree branches. Leave dirty trees and in-progress operations alone. When safe and in scope, switch a clean current checkout to the default branch if free. If equal or behind, run `git merge --ff-only refs/remotes/REMOTE/DEFAULT`. Stop on divergence or unexpected local commits.
3. Find merged PRs with `gh pr list --state merged --head BRANCH` and inspect the exact PR, source repository, base, merged time and commits. Confirm the final PR commit **at merge** and merge result on the fetched default history. Compare local and live remote tips independently to the original PR head SHA. Check for branch reuse, later pushes, open dependent PRs and unique work. A squash or rebase changes commit IDs on main. Use PR evidence and inspect the resulting diff, never just `git branch --merged`. Without a PR require direct ancestry and verified integration.
4. For a same-repo PR, run [check-branch.sh](scripts/check-branch.sh) via its absolute path from this skill, with arguments `PR_NUMBER REMOTE DEFAULT_BRANCH` in the target checkout. It screens local candidates only. Confirm gh and Git refer to the same repository. Recheck worktrees, status and tips immediately before acting.
5. With deletion authorized, use `git branch -d -- BRANCH` for verified ancestor branches. For verified squash/rebase integration with exact tip evidence and explicit deletion approval, use `git update-ref -d refs/heads/BRANCH VERIFIED_SHA` only after confirming no worktree uses it. Never force cleanup to bypass uncertainty or a failed safety check. For remote cleanup check `git ls-remote --heads REMOTE refs/heads/BRANCH` and skip absent or changed heads. With approval delete only the verified head using `git push --force-with-lease=refs/heads/BRANCH:VERIFIED_SHA REMOTE :refs/heads/BRANCH` (conditional deletion only, requires explicit approval for the lease operation). Prune reviewed stale tracking refs with `git remote prune REMOTE` when authorized. Verify the result.

## Issues and repository health

- Review open issues and PRs, including activity, linked work and checks. Flag abandoned PRs and obsolete, overlapping or duplicate issues. Recommend consolidation. Verify acceptance criteria against merged code and tests before proposing closure. Never publish, merge or close without authorization.
- Look for retired features, unused scripts, redundant or outdated tests, inaccurate docs, unnecessary dependencies and tracked secrets or generated output. Report sensitive paths without exposing contents. Check workflow triggers, permissions, duplicated runs, runner costs and action versions against supported upstream releases.
- Run the sibling skill's [settings utility](../repo-setup/scripts/configure-repo.sh) with `--dry-run OWNER/REPO`. Review default branch rules separately using repo-setup. Prioritize practical findings and avoid unsolicited refactoring.

Summarize current state, actions taken, recommended cleanup, deliberately preserved items and reasons, risks and outstanding decisions.
