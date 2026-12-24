#!/bin/bash
# Adds the new video to the "videos" branch. Keeps the newest $KEEP, as a single commit so the repo stays small.
set -euo pipefail
KEEP=${KEEP:-10}
SRC="$PWD/cloud_out/video"
URL=$(git remote get-url origin)

# keep every video in full quality in GitHub Releases (the watch page only keeps the newest few)
for f in "$PWD"/cloud_out/release/*.mp4; do
  [ -e "$f" ] || continue
  id=$(basename "$f" .mp4)
  gh release create "video-$id" "$f" --title "Video $id" --notes "Full quality video" --latest=false \
    || echo "::warning::Could not save the full-quality copy to Releases"
done
for attempt in 1 2 3 4 5; do
  rm -rf .store
  if git fetch -q --depth 1 origin videos 2>/dev/null; then
    OLD=$(git rev-parse FETCH_HEAD)
    git worktree prune; git worktree add -q --detach .store "$OLD"
  else
    OLD=""; git worktree prune; git worktree add -q --detach .store HEAD
    git -C .store rm -rqf . >/dev/null
  fi
  mkdir -p .store/videos
  cp -r "$SRC"/. .store/videos/
  ls -1 .store/videos | grep -v index.json | sort -r | tail -n +$((KEEP + 1)) | while read -r d; do rm -rf ".store/videos/$d"; done
  python3 - <<'PY'
import glob, json
items = sorted((json.load(open(p, encoding='utf-8')) for p in glob.glob('.store/videos/*/meta.json')), key=lambda m: m['id'], reverse=True)
json.dump(items, open('.store/videos/index.json', 'w', encoding='utf-8'), ensure_ascii=False)
PY
  git -C .store add -A
  TREE=$(git -C .store write-tree)
  NEW=$(git -c user.name=video-bot -c user.email=video-bot@users.noreply.github.com commit-tree "$TREE" -m "videos")
  # only overwrite if nobody else pushed since we fetched
  if git push -q --force-with-lease="refs/heads/videos:$OLD" origin "$NEW:refs/heads/videos"; then
    git worktree remove --force .store; echo "Published."; exit 0
  fi
  git worktree remove --force .store; echo "Another run published first, retrying ($attempt)"; sleep $((attempt * 5))
done
echo "Could not publish"; exit 1
