#!/usr/bin/env bash
set -euo pipefail

COMP="${1:-BridgeShort}"
FRAMES="${2:-0-89}"
SCALE="${3:-1080x1920}"

REPO="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"
BRANCH="$(git branch --show-current)"
mkdir -p out

git add -A
if ! git diff --cached --quiet; then
  git commit -m "render trigger"
fi
git push -u origin "$BRANCH"

BEFORE_ID="$(gh run list --workflow render.yml --limit 1 --json databaseId --jq '.[0].databaseId // 0')"

gh workflow run render.yml \
  --ref "$BRANCH" \
  -f "composition=$COMP" \
  -f "frames=$FRAMES" \
  -f "scale=$SCALE"

RUN_ID=""
for _ in $(seq 1 30); do
  CANDIDATE="$(gh run list --workflow render.yml --limit 1 --json databaseId --jq '.[0].databaseId // 0')"
  if [ "$CANDIDATE" != "0" ] && [ "$CANDIDATE" != "$BEFORE_ID" ]; then
    RUN_ID="$CANDIDATE"
    break
  fi
  sleep 2
done

if [ -z "$RUN_ID" ]; then
  echo "Failed to locate triggered workflow run" >&2
  exit 1
fi

echo "Watching run $RUN_ID"
gh run watch "$RUN_ID" --exit-status

rm -f out/final.mp4
gh run download "$RUN_ID" -n final-video -D out

gh run view "$RUN_ID" --log 2>/dev/null | grep -E "nproc=|Mem:|Slice .* rendered in|falling back" || true

# Delete all remote artifacts and workflow runs so nothing lingers publicly
gh api "repos/$REPO/actions/artifacts" --paginate --jq '.artifacts[].id' | while read -r aid; do
  [ -n "$aid" ] && gh api -X DELETE "repos/$REPO/actions/artifacts/$aid" >/dev/null 2>&1 || true
done

gh api "repos/$REPO/actions/runs" --paginate --jq '.workflow_runs[].id' | while read -r rid; do
  [ -n "$rid" ] && gh run delete "$rid" >/dev/null 2>&1 || true
done

ls -lh out/final.mp4
