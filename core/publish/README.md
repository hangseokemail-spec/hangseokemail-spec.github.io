# 공개 허락 표시 `core/publish/ok/`
12/20 석스님 "올리기 전에 전략실 허락 받고 올려도 된다고 하면 올리는 걸로 해" — 규칙 원본 `core/projects/hq.md` 공통 규칙 '각 앱이 자기 것을 스스로 올리되, 올리기 전에 전략실 허락'.
- 앱이 `core/signal/hq/inbox/<YYYYMMDD-HHMM>-<앱>-공개요청.md`를 보낸다(공개 시각 30분 전까지).
- 전략실이 확인하고 `ok/<앱>-<판>.json` `{ok, by, at, note}`를 쓴다(고칠 것이 있으면 ok:false + note).
- 앱의 공개 코드는 이 파일이 `ok:true`일 때만 공개한다.
