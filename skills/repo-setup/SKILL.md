---
name: repo-setup
description: Start a new project, set up a repository, create a GitHub repo with personal defaults, or bring an existing repository in line with development standards. Skip routine feature work.
---

# Set up one repository

1. Confirm the intended directory, project purpose and scope. Inspect existing files (including hidden configuration), instructions, Git root, status, branches, remotes, manifests, build commands, tests and CI. Avoid nesting a repo by accident. Preserve existing work, history, tooling and conventions.
2. For a new project choose the smallest suitable structure and toolchain. Use `git init -b main` only if Git is needed and absent. Extend .gitignore for actual build output, local state and secrets. Write a README with purpose, prerequisites, first working example and validation. Add project AGENTS.md only for useful contributor guidance such as non-obvious commands or boundaries. Keep personal defaults global. Identify licensing needs and ask before choosing a license.
3. Add CI only for useful repeatable checks. Prefer a single short Ubuntu job with `permissions: { contents: read }`, pull requests and pushes limited to the default branch for the push trigger. Check upstream releases and supported runtimes before selecting action versions. Avoid redundant builds, services and extra runners. Test locally first.

## GitHub

Keep local work local unless publication is authorized. Confirm owner and name. Ask **public or private** if unspecified. Check staged files and history for sensitive material before publishing. Use `gh repo create OWNER/REPO --public` or `--private` as agreed. Obtain authorization for pushes separately if outside scope.

For **every new public or private GitHub repository** created through this skill, require squash-only merging and automatic head branch deletion after merge in the authorized setup. Immediately after creation, preview the exact repository, then apply any missing defaults. Verify `allow_squash_merge` and `delete_branch_on_merge` are true and `allow_merge_commit` and `allow_rebase_merge` are false. If permissions or organization policy block any setting, report setup as incomplete and identify what remains.

Run [configure-repo.sh](scripts/configure-repo.sh) relative to this skill's directory, keeping the target checkout as the working directory. Use authenticated gh on the intended host. Confirm the target and preview first.

```sh
"$skill_dir/scripts/configure-repo.sh" --dry-run OWNER/REPO
"$skill_dir/scripts/configure-repo.sh" --apply OWNER/REPO
```

Set `skill_dir` to the absolute directory containing this SKILL.md. Target only the reviewed repository. For existing repositories, preserve visibility, discuss long-lived head branches and obtain authorization before applying changes.

## Personal approval before merging

For every PR, including contributions from public forks, present the exact PR, head SHA, diff summary and checks. Wait for the user's explicit merge approval in the conversation for that revision. Recheck CI and use only `gh pr merge PR --squash --match-head-commit SHA`. Stop on changes or conflicting requirements. Never approve for the user, bypass checks or schedule auto-merge.

Check GitHub enforcement separately, especially before accepting public contributions. Inspect the default branch's effective rules, collaborators, apps, workflows and auto-merge settings. Identify the intended maintainer and verify who can merge. The settings script only manages merge methods and head deletion.

- With authorization and plan support, require PRs, linear history and protection against force pushes and deletion. Require only stable checks. Preserve existing protections.
- To limit merging to the maintainer, use a separate active **Restrict updates** ruleset on the default branch with **For pull requests only** bypass limited to that maintainer. Use the admin role only if the maintainer is the sole admin, or an eligible single-person team. Keep CI and PR rules separate without this exception. Verify effective access and flag any other merge-capable accounts or automation.
- Authors cannot approve their own PRs on GitHub. For solo projects use the maintainer's explicit merge decision without requiring a second reviewer. Where independent reviews are feasible, discuss required code owner review and stale approval dismissal. Never substitute an arbitrary reviewer for the user's approval.
- If unsupported or unverified, report the gap and avoid claiming GitHub enforces personal approval. Never weaken protections or lock out the maintainer.

Report configured items, validation, skipped work and remaining decisions.
