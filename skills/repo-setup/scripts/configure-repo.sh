#!/usr/bin/env bash
# Inspect one GitHub repository. Only patch explicitly managed fields.
set -euo pipefail

usage() {
    echo "Usage: $0 [--dry-run | --apply] [OWNER/REPO]" >&2
    exit 2
}

mode=
repo=
for arg in "$@"; do
    case "$arg" in
        --apply|--dry-run) [[ -z $mode ]] || usage; mode=$arg ;;
        -*) usage ;;
        *)
            [[ -z $repo && $arg =~ ^[A-Za-z0-9_][A-Za-z0-9_-]*/[A-Za-z0-9_.-]+$ ]] || usage
            repo=$arg ;;
    esac
done
command -v gh >/dev/null || { echo "Install GitHub CLI and authenticate with gh auth login." >&2; exit 1; }
if [[ -z $repo ]]; then
    url=$(gh repo view --json url --jq .url)
    location=${url#https://}
    export GH_HOST=${location%%/*}
    repo=${location#*/}
fi
endpoint="repos/$repo"
query='[.full_name, .default_branch, .allow_squash_merge, .delete_branch_on_merge, .permissions.admin, .allow_merge_commit, .allow_rebase_merge] | map(tostring) | @tsv'
if ! info=$(gh api --method GET "$endpoint" --jq "$query"); then
    echo "Cannot inspect $repo. Check the host, authentication and repository access." >&2
    exit 1
fi
read -r target branch squash delete admin merge rebase <<< "$info"
echo "${GH_HOST:-github.com}/$target (default branch $branch)"
fields=()
propose() {
    case "$2" in
        true|false) ;;
        *) echo "$1 unavailable or hidden. Check permissions and server support." >&2; exit 1 ;;
    esac
    if [[ $2 == "$3" ]]; then
        echo "$1 already $3"
    else
        echo "Propose $1=$3"
        fields+=(-F "$1=$3")
    fi
}
propose allow_squash_merge "$squash" true
propose delete_branch_on_merge "$delete" true
propose allow_merge_commit "$merge" false
propose allow_rebase_merge "$rebase" false
echo "Check owner-only merge permissions and PR rules separately."
if [[ ${#fields[@]} == 0 ]]; then
    echo "No changes needed."
elif [[ $mode != --apply ]]; then
    echo "Dry run. Use --apply after review."
elif [[ $admin == false ]]; then
    echo "Repository admin access required." >&2
    exit 1
elif gh api --method PATCH "$endpoint" "${fields[@]}" --jq "$query" > /dev/null; then
    result=$(gh api --method GET "$endpoint" --jq "$query")
    read -r target branch squash delete admin merge rebase <<< "$result"
    echo "After apply on $target: allow_squash_merge=$squash delete_branch_on_merge=$delete"
    echo "allow_merge_commit=$merge allow_rebase_merge=$rebase"
    [[ $squash == true && $delete == true &&
        $merge == false && $rebase == false ]] || {
        echo "Settings not confirmed. Check organization policy and feature support." >&2
        exit 1
    }
else
    echo "Update failed. Check admin permissions, organization ownership and feature support. Inspect again." >&2
    exit 1
fi
