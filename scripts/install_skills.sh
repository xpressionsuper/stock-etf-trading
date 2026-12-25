#!/usr/bin/env bash
# 자동 실행에 쓸 스킬을 고정한 버전으로 ~/.claude/skills에 설치한다. 버전을 올릴 때는 내용을 읽어 보고 커밋 번호를 바꾼다.
set -euo pipefail
DEST="${1:-$HOME/.claude/skills}"; TMP=$(mktemp -d); mkdir -p "$DEST"
get() { # 저장소 커밋 스킬폴더...
  local repo=$1 sha=$2 d="$TMP/${1//\//_}"; shift 2
  git clone -q --filter=blob:none --no-checkout "https://github.com/$repo" "$d"
  git -C "$d" sparse-checkout set --no-cone "${@/%//}"
  git -C "$d" -c advice.detachedHead=false checkout -q "$sha"
  local p; for p in "$@"; do test -f "$d/$p/SKILL.md"; cp -r "$d/$p" "$DEST/"; done
}
W=plugins/wealth-management/skills
get tradermonty/claude-trading-skills c9b8419 skills/market-news-analyst &  A=$!
get himself65/finance-skills a0850786e72aa23b92862f9f1635b0de506fe206 plugins/market-analysis/skills/stock-correlation &  B=$!
get JoelLewis/finance_skills 90a62e205583062044697ad83d97fca1b12ad9b8 \
  $W/finance-psychology $W/fixed-income-sovereign $W/currencies-and-fx $W/commodities $W/volatility-modeling $W/historical-risk &  C=$!
wait $A; wait $B; wait $C
rm -rf "$TMP"; ls "$DEST"
