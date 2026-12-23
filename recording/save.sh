#!/bin/bash
# commits the clips recorded so far to the recording branch; several machines do this at once, so it retries
B=claude/project-thread-pmstm3
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add recording/out && { git diff --cached --quiet || git commit -q -m "Recorded voices ($1)"; }
for i in $(seq 12); do
  git pull -q --rebase --autostash -X theirs origin $B && { [ -z "$(git log origin/$B..HEAD --oneline)" ] || git push -q origin HEAD:$B; } && exit 0
  git rebase --abort 2>/dev/null; sleep $((RANDOM % 20 + 5))
done
exit 1
