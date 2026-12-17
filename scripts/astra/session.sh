#!/usr/bin/env bash
# Read-only GitHub review. No checkout, merge, GPU access or batch analysis.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
repo=mpoliks/agentworld
git status -sb
git fetch origin
git rev-list --left-right --count HEAD...origin/main
git log -5 --oneline origin/main
git for-each-ref --sort=-committerdate --count=10 --format='%(refname:short) %(objectname:short) %(subject)' refs/remotes/origin
git show origin/main:docs/plans/test_plan.md | grep -Ei 'running|launched|queued' || true
gh issue list -R "$repo" --limit 100
gh pr list -R "$repo" --limit 100
for endpoint in comments issues/comments pulls/comments; do
  gh api --paginate "repos/$repo/$endpoint?per_page=100" --jq '.[] | [.updated_at,.user.login,.html_url,.body] | @json'
done
gh api --paginate "repos/$repo/pulls?state=all&per_page=100" --jq '.[].number' |
while read -r number; do
  gh api --paginate "repos/$repo/pulls/$number/reviews?per_page=100" --jq '.[] | [.submitted_at,.user.login,.html_url,.state,.body] | @json'
done
