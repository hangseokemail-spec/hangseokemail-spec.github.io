# 옛 가판대 화면 (2026-12-24까지)

석스님이 12/24 12:54 새 첫 화면을 고르시기 전의 `index.html`과 `hub.js`입니다. 되돌리려면 저장소 맨 위에서 아래처럼 합니다.

```
cp tools/old/gapandae-20261224/index.html tools/old/gapandae-20261224/hub.js .
python3 tools/copy_tabs.py
```

`projects.json`의 `tile`·`dock` 칸은 옛 화면이 읽지 않으므로 그대로 두어도 됩니다. `tools/check.py`와 `core/runner/ui_probe.py`는 새 화면을 재는 것이라, 새 화면을 올린 커밋 바로 앞 것으로 함께 되돌립니다.
