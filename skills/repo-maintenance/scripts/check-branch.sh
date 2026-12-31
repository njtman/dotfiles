#!/usr/bin/env bash
# Read-only local candidate check after fetching and verifying the PR's repository.
set -euo pipefail
[[ $# == 3 && $1 =~ ^[0-9]+$ ]] || {
    echo "Usage: $0 PR_NUMBER REMOTE DEFAULT_BRANCH" >&2
    exit 2
}
keep() { echo "Preserve: $*" >&2; exit 1; }
remote=$2
base=$3
query='[.state, .isCrossRepository, .baseRefName, .headRefName, .headRefOid, .mergeCommit.oid] | map(tostring) | @tsv'
pr=$(gh pr view "$1" --json state,isCrossRepository,baseRefName,headRefName,headRefOid,mergeCommit --jq "$query")
read -r state fork target branch head merged <<< "$pr"
[[ $state == MERGED && $fork == false && $target == "$base" ]] || keep "check PR state, fork or base"
[[ $branch != "$base" && $branch != main && $branch != master ]] || keep "protected name"
case "$branch" in
    *[Bb][Aa][Cc][Kk][Uu][Pp]*) keep "backup" ;;
    feature/*|fix/*|chore/*|docs/*) ;;
    *) keep "review branch purpose" ;;
esac
ref="refs/heads/$branch"
tip=$(git rev-parse --verify "$ref") || keep "no local branch"
[[ $tip == "$head" ]] || keep "local tip differs from merged PR head"
git merge-base --is-ancestor "$merged" "refs/remotes/$remote/$base" || keep "merge result missing from default branch"
trees=$(git worktree list --porcelain)
if grep -Fxq "branch $ref" <<< "$trees"; then
    keep "checked out in a worktree"
fi
echo "Local candidate $ref at $tip for merged PR #$1. Review and authorize before deletion."
