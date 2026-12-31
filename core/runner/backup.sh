#!/bin/bash
# Seoks 저장소 백업 (주문 O-hq-14, 2026-11-29) — 서버 실행기 작업 backup-repos(매일 03:00)·backup-drive(매주 일요일, 꺼 둠)가 부른다.
#
#   backup.sh daily [백업 뿌리]   저장소 전부 거울(mirror)을 최신으로 → <뿌리>/<날짜>/ 하드링크 스냅숏 → 7일 넘은 것 지움
#   backup.sh drive [백업 뿌리]   거울마다 git bundle 한 벌 → rclone으로 드라이브 'AI/Seoks App/백업/<날짜>/' (새 키 필요 — 아래)
#   backup.sh list                백업할 저장소 이름만 출력
#
# 멱등: 몇 번을 돌려도 같은 날짜 스냅숏 하나, 거울은 이어 받기만 한다.
# 하드링크 스냅숏: git은 팩·참조 파일을 고쳐 쓰지 않고 새 파일로 바꿔 끼우므로(잠금 파일 → 이름 바꾸기), 날짜 폴더는 그날 모습 그대로
#   남고 디스크는 거울 한 벌 + 날마다 새로 받은 몫만 든다. gc는 매달 3일에만(그날만 팩이 새로 써져 일주일 동안 두 벌).
# 토큰: 깃 인증은 서버 git-cred 도우미(비밀값 파일)가 하고, 저장소 목록 API에만 GITHUB_TOKEN을 쓴다 — 명령 줄·로그에 값이 안 나온다.
# 메모리: 팩 계산을 스레드 1개·창 64MB로 묶는다(1GB 서버, 21~13시 한도 750MB 안).
set -euo pipefail

MODE=${1:-daily}
B=${2:-${RUNNER_ROOT:-/srv/seoks}/backup}
KEEP=${BACKUP_KEEP_DAYS:-7}
DRIVE_KEEP=${BACKUP_DRIVE_KEEP:-4}
OWNER=hangseokemail-spec
M="$B/mirror"
D=$(TZ=Asia/Seoul date +%F)
# 작업표 secrets.example의 16개 + 그 밖에 아는 저장소(목록 API가 되면 거기서 더 찾는다)
DEFAULT_REPOS="hangseokemail-spec.github.io seoks-ledger seoks news-data news etf-tracker top100-work top100 guru13f bios nova bioinfo-manual ai-manual gyeol omok"
G=(git -c pack.threads=1 -c pack.windowMemory=64m -c pack.deltaCacheSize=32m -c core.packedGitLimit=128m
   -c core.packedGitWindowSize=32m -c core.bigFileThreshold=16m -c gc.auto=0 -c maintenance.auto=false
   -c fetch.writeCommitGraph=false)
export GIT_TERMINAL_PROMPT=0

list_repos() {
  if [ -n "${BACKUP_REPOS:-}" ]; then echo "$BACKUP_REPOS"; return; fi
  local got=""
  if [ -n "${GITHUB_TOKEN:-}" ]; then
    # printf는 셸 안 명령이라 토큰이 프로세스 목록에 안 나온다
    got=$(curl -fsS --max-time 30 -K <(printf 'header = "Authorization: Bearer %s"\n' "$GITHUB_TOKEN") \
            -H 'Accept: application/vnd.github+json' "https://api.github.com/user/repos?per_page=100&affiliation=owner" 2>/dev/null |
          python3 -c 'import json,sys
try:
    print(" ".join(r["name"] for r in json.load(sys.stdin) if r.get("owner",{}).get("login")=="hangseokemail-spec"))
except Exception:
    pass' 2>/dev/null || true)
  fi
  echo "$DEFAULT_REPOS $got" | tr ' ' '\n' | grep -v '^$' | sort -u | tr '\n' ' '
}

mirror_all() {
  mkdir -p "$M"
  local ok=0 bad=0 badlist=""
  for r in $(list_repos); do
    local dst="$M/$r.git"
    if [ -d "$dst" ]; then
      if timeout 900 "${G[@]}" -C "$dst" remote update --prune >/dev/null 2>&1; then ok=$((ok+1)); else bad=$((bad+1)); badlist="$badlist $r"; fi
    else
      rm -rf "$dst.tmp"
      if timeout 1500 "${G[@]}" clone -q --mirror "https://github.com/$OWNER/$r.git" "$dst.tmp" >/dev/null 2>&1; then
        mv "$dst.tmp" "$dst"; ok=$((ok+1))
      else
        rm -rf "$dst.tmp"; bad=$((bad+1)); badlist="$badlist $r"
      fi
    fi
    rm -f "$dst/FETCH_HEAD"   # 제자리에서 고쳐 쓰이는 유일한 파일 — 스냅숏에 안 남긴다
    # 12/31: 1일 → 3일(1/1 아침 새 신문과 겹치지 않게), 디스크가 막혀 있으면(최근 5분 50% 이상) 이번 달은 거름
    # gc는 팩을 새로 써 하드링크 스냅숏과 한동안 두 벌이 된다 — 그 거울 크기의 1.2배+2GB 여유가 있을 때만
    if [ -d "$dst" ] && [ "$(TZ=Asia/Seoul date +%d)" = 03 ] && ! grep -Eq '^full .*avg300=([5-9][0-9]|100)' /proc/pressure/io 2>/dev/null && [ "$(df -Pm "$B" | awk 'NR==2{print $4}')" -gt $(( $(du -sm "$dst" | cut -f1) * 12 / 10 + 2048 )) ]; then
      timeout 1200 "${G[@]}" -C "$dst" gc --quiet >/dev/null 2>&1 || echo "gc 실패(건너뜀): $r"
    fi
  done
  echo "거울: 성공 $ok · 실패 $bad${badlist:+ ($badlist )}"
  [ "$ok" -gt 0 ] || return 1
}

snapshot() {
  local s="$B/$D"
  rm -rf "$s.tmp"
  mkdir -p "$s.tmp"
  cp -al "$M/." "$s.tmp/"
  rm -rf "$s"; mv "$s.tmp" "$s"
  # 오래된 날짜 폴더 지우기(KEEP개만 남김)
  local n=0
  for old in $(ls -1d "$B"/20[0-9][0-9]-[0-9][0-9]-[0-9][0-9] 2>/dev/null | sort -r); do
    n=$((n+1)); [ "$n" -le "$KEEP" ] || rm -rf "$old"
  done
}

report() {
  local mir snaps disk
  mir=$(du -sm "$M" 2>/dev/null | cut -f1)
  snaps=$(du -smc "$B"/20[0-9][0-9]-* 2>/dev/null | tail -1 | cut -f1)
  disk=$(df -Pm "$B" | awk 'NR==2{printf "%d/%dMB(%s)", $3, $2, $5}')
  echo "백업 $D · 거울 ${mir:-0}MB · 백업 폴더 전체(하드링크 한 번만 셈) $(du -sm "$B" | cut -f1)MB · 디스크 $disk"
  printf '{"date":"%s","mirror_mb":%s,"total_mb":%s,"disk":"%s","keep":%s}\n' "$D" "${mir:-0}" "$(du -sm "$B" | cut -f1)" "$disk" "$KEEP" > "$B/last.json"
}

drive() {
  command -v rclone >/dev/null || { echo "rclone이 서버에 없음 — bootstrap에 'apt-get install -y rclone' 한 줄이 필요(O-hq-14 남은 일)"; exit 1; }
  # 드라이브 연결: rclone 원격 seoks-drive:(12/1 선생님이 seoks 사용자 설정에 넣음)가 있으면 그것, 없으면 GDRIVE_RCLONE_TOKEN
  local RM="gdrive:"
  if rclone listremotes 2>/dev/null | grep -qx 'seoks-drive:'; then RM="seoks-drive:"
  else [ -n "${GDRIVE_RCLONE_TOKEN:-}" ] || { echo "드라이브 연결 없음(seoks-drive 원격·GDRIVE_RCLONE_TOKEN 둘 다 없음)"; exit 1; }; fi
  [ -d "$M" ] || { echo "거울이 아직 없음 — backup-repos가 먼저 돌아야 함"; exit 1; }
  local W="$B/drive-$D" path="${GDRIVE_BACKUP_PATH:-AI/Seoks App/백업}"
  # 지난 회차가 시간 초과로 끊기면 묶음(수 GB)이 남는다 — 시작할 때 날짜와 상관없이 모두 지운다(12/22 디스크 87%)
  rm -rf "$B"/drive-20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]; mkdir -p "$W"
  # rclone 설정은 환경 변수로만(설정 파일에 토큰을 쓰지 않음). 범위 drive — 선생님이 만든 'AI' 폴더를 보려면 drive.file로는 안 됨
  [ "$RM" = "gdrive:" ] && export RCLONE_CONFIG_GDRIVE_TYPE=drive RCLONE_CONFIG_GDRIVE_SCOPE=drive RCLONE_CONFIG_GDRIVE_TOKEN="$GDRIVE_RCLONE_TOKEN"
  [ "$RM" = "gdrive:" ] && [ -n "${GDRIVE_CLIENT_ID:-}" ] && export RCLONE_CONFIG_GDRIVE_CLIENT_ID="$GDRIVE_CLIENT_ID" RCLONE_CONFIG_GDRIVE_CLIENT_SECRET="${GDRIVE_CLIENT_SECRET:-}"
  # 저장소 하나씩 묶고 → 올리고 → 바로 지운다: 임시로 드는 디스크가 '전부 한 벌'에서 '가장 큰 것 하나'로
  local up=0 mb=0 bad=0 g r
  for g in "$M"/*.git; do
    r=$(basename "$g" .git)
    [ -n "$(git -C "$g" for-each-ref --count=1 2>/dev/null)" ] || { echo "빈 저장소 건너뜀: $r"; continue; }   # 빈 저장소는 묶음을 못 만든다
    if "${G[@]}" -C "$g" bundle create "$W/$r.bundle" --all >/dev/null 2>&1 && git bundle verify -q "$W/$r.bundle" >/dev/null 2>&1; then
      if rclone copy "$W/$r.bundle" "${RM}$path/$D" --drive-chunk-size 8M --low-level-retries 5 -q; then up=$((up+1)); mb=$((mb+$(du -sm "$W/$r.bundle" | cut -f1)))
      else echo "올리기 실패: $r"; bad=$((bad+1)); fi
    else echo "묶음 실패: $r"; bad=$((bad+1)); fi
    rm -f "$W/$r.bundle"
  done
  rm -rf "$W"
  echo "드라이브: $path/$D 에 ${up}개 · ${mb}MB · 실패 $bad"
  [ "$bad" -eq 0 ] && printf '{"date":"%s","repos":%s,"mb":%s}\n' "$D" "$up" "$mb" > "$B/drive_last.json"
  [ "$bad" -eq 0 ] || { echo "실패가 있어 옛 벌은 지우지 않음"; return 1; }
  # 드라이브에는 '끝까지 올린' 벌(.done 있음) DRIVE_KEEP개만. 끊긴 반쪽 폴더를 한 벌로 세면 온전한 옛 벌이 밀려 지워진다(12/22)
  echo "$D $up" | rclone rcat "${RM}$path/$D/.done" || { echo "끝 표시 못 씀 — 옛 벌은 지우지 않음"; return 1; }
  local n=0 dones; dones=$(rclone lsf --max-depth 2 --include '/20*/.done' "${RM}$path" -R 2>/dev/null || true)
  for old in $(rclone lsf --dirs-only "${RM}$path" 2>/dev/null | grep -E '^20[0-9]{2}-[0-9]{2}-[0-9]{2}/$' | sort -r); do
    if [ "$n" -lt "$DRIVE_KEEP" ]; then case "$dones" in *"${old}.done"*) n=$((n+1)) ;; esac; continue; fi
    rclone purge "${RM}$path/$old" -q || true
  done
}

case "$MODE" in
  daily) mkdir -p "$B"; mirror_all; snapshot; report ;;
  drive) drive ;;
  list) list_repos; echo ;;
  *) echo "backup.sh daily|drive|list [백업 뿌리]"; exit 2 ;;
esac
