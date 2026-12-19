#!/usr/bin/env python3
"""Caddy basic_auth → seoks-auth(같은 기기 1년 기억) 바꾸기 — install.sh가 root로 부른다(2026-12-19).

  caddy_convert.py scan               읽기만: basic_auth가 있는 사이트·파일·사용자 수(해시는 안 보여 줌)
  caddy_convert.py apply --ba KW      바꾸기: 원본은 <파일>.bak.seoksauth.<시각>, 바꾼 파일 목록은 STATE/last_apply.json
  caddy_convert.py restore            last_apply.json의 백업으로 되돌림
  caddy_convert.py set-hash HOST HASH  비밀번호 바꾸기(그 사이트 사용자 모두 새 해시) → 다시 만들기

Caddy 파일만 진짜 원본: basic_auth 블록 자리에 '# seoks-auth-was: …'(사용자·해시) 주석과 forward_auth 세 줄을 둔다.
sites.json·check.caddy(127.0.0.1:8841 비밀번호 확인 블록)는 이 주석에서 매번 다시 만든다 → 다시 돌려도 안전.
앨범 같은 비공개 앱의 사이트 블록은 basic_auth 몇 줄 말고는 건드리지 않는다. 출력은 영어(Lightsail 웹 터미널).
"""
import glob, json, os, re, sys, time

CF = os.environ.get("SA_CADDYFILE", "/etc/caddy/Caddyfile")
STATE = os.environ.get("SA_STATE", "/etc/caddy/seoks-auth")
APORT, PWPORT = 8840, 8841
TITLES = {"research": "하루 1장 글로벌 리서치", "album": "성장 앨범", "travel": "여행 지도", "gugutop": "구구탑"}
WAS = "# seoks-auth-was:"
BA_RE = re.compile(r"^(\s*)(basic_auth|basicauth)\b(.*?)\{\s*$")


def files():
    """Caddyfile + 그 파일이 import 하는 파일(글롭). 우리 STATE 폴더는 뺀다."""
    out, base = [CF], os.path.dirname(CF)
    for line in open(CF, encoding="utf-8"):
        m = re.match(r"^\s*import\s+(\S+)", line)
        if not m or not re.search(r"[/*.]", m.group(1)):
            continue  # 스니펫 이름
        p = m.group(1) if os.path.isabs(m.group(1)) else os.path.join(base, m.group(1))
        for f in sorted(glob.glob(p)):
            if os.path.isfile(f) and not os.path.realpath(f).startswith(os.path.realpath(STATE)) and f not in out:
                out.append(f)
    return out


def hosts_of(label):
    hs = []
    for t in re.split(r"[,\s]+", label.strip().rstrip("{").strip()):
        t = re.sub(r"^https?://", "", t).split("/")[0]
        t = re.sub(r":\d+$", "", t)
        if t:
            hs.append(t.lower())
    return hs


def parse(path):
    """[(줄 번호 시작, 끝, 들여쓰기, 키워드, 인자, users, hosts, kind)] — kind: live(basic_auth) | was(바꾼 자리)."""
    lines = open(path, encoding="utf-8").read().split("\n")
    found, stack, i = [], [], 0
    while i < len(lines):
        s = lines[i].strip()
        site = stack[0] if stack else ""
        if s.startswith(WAS) and stack:
            rest = s[len(WAS):].strip()
            parts = [p.strip() for p in rest.split("|")]
            args = parts[0].split(None, 1)
            users = [p.split()[:2] for p in parts[1:] if len(p.split()) >= 2]
            found.append((i, i, "", args[0], args[1] if len(args) > 1 else "", users, hosts_of(site), "was", site))
            i += 1
            continue
        m = BA_RE.match(lines[i])
        if m and stack:
            depth, j, users = 1, i + 1, []
            while j < len(lines) and depth:
                t = lines[j].strip()
                if t.endswith("{"):
                    depth += 1
                elif t == "}":
                    depth -= 1
                elif t and not t.startswith("#") and depth == 1:
                    users.append(t.split()[:2])
                j += 1
            found.append((i, j - 1, m.group(1), m.group(2), m.group(3).strip(), users, hosts_of(site), "live", site))
            i = j
            continue
        if s.startswith("#") or not s:
            i += 1
            continue
        if s.endswith("{"):
            stack.append(s[:-1].strip())
        elif s.startswith("}") and stack:
            stack.pop()
        i += 1
    return found


def skip(site, hosts):
    if site.startswith("("):
        return "snippet (imported by name) - convert by hand"
    if not hosts or any(h.startswith(("127.", "localhost", ":")) for h in hosts):
        return "local block"
    return ""


def split_matcher(args):
    """basic_auth [matcher] [hash_alg [realm]] → (matcher, 나머지)."""
    toks = args.split()
    if toks and (toks[0].startswith(("/", "@")) or toks[0] == "*"):
        return toks[0], " ".join(toks[1:])
    return "", " ".join(toks)


def site_id(host, used):
    base = re.sub(r"[^a-z0-9]", "", host.split(".")[0]) or "site"
    sid, n = base, 2
    while sid in used and used[sid] != host:
        sid, n = f"{base}{n}", n + 1
    used[sid] = host
    return sid


def collect():
    """사이트 블록마다 하나(같은 블록의 주소들은 같은 id·같은 비밀번호). 돌려줌: 보고 줄, {host: entry}."""
    rep, blocks, used = [], {}, {}
    for f in files():
        for (a, b, ind, kw, args, users, hosts, kind, site) in parse(f):
            why = skip(site, hosts)
            rep.append({"file": f, "line": a + 1, "hosts": hosts, "kind": kind, "users": len(users), "skip": why})
            if why:
                continue
            _m, rest = split_matcher(args)
            s = blocks.setdefault(tuple(hosts), {"users": [], "alg": rest})
            for u in users:
                if u not in s["users"]:
                    s["users"].append(u)
    sites = {}
    for hosts in sorted(blocks):
        s = blocks[hosts]
        s["id"] = site_id(hosts[0], used)
        s["title"] = TITLES.get(re.sub(r"\d+$", "", s["id"]), hosts[0])
        for h in hosts:
            sites[h] = s
    return rep, sites


def write_state(sites, ba):
    os.makedirs(STATE, exist_ok=True)
    js = {"note": "made by hub core/server/auth/caddy_convert.py - do not edit", "sites": {
        h: {"id": s["id"], "title": s["title"], "users": s["users"]} for h, s in sites.items()}}
    blocks = []
    seen = set()
    for h, s in sorted(sites.items(), key=lambda x: x[1]["id"]):
        if s["id"] in seen:
            continue
        seen.add(s["id"])
        us = "\n".join(f"\t\t\t{u} {p}" for u, p in s["users"])
        alg = (" " + s["alg"]) if s["alg"] else ""
        blocks.append(f"\thandle /{s['id']} {{\n\t\t{ba}{alg} {{\n{us}\n\t\t}}\n\t\trespond 204\n\t}}")
    check = ("# seoks-auth password check (localhost only) - made by hub core/server/auth/caddy_convert.py\n"
             f"http://127.0.0.1:{PWPORT} {{\n\tbind 127.0.0.1\n" + "\n".join(blocks) + "\n\trespond 404\n}\n")
    for name, body in (("sites.json", json.dumps(js, ensure_ascii=False, indent=1)), ("check.caddy", check)):
        tmp = os.path.join(STATE, name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(body)
        os.chmod(tmp, 0o640)
        try:
            import grp
            os.chown(tmp, 0, grp.getgrnam("caddy").gr_gid)
        except (KeyError, PermissionError, ImportError):
            pass
        os.replace(tmp, os.path.join(STATE, name))


def convert_file(f):
    lines = open(f, encoding="utf-8").read().split("\n")
    changed = False
    for (a, b, ind, kw, args, users, hosts, kind, site) in sorted(parse(f), reverse=True):
        if kind != "live" or skip(site, hosts):
            continue
        matcher, rest = split_matcher(args)
        was = f"{ind}{WAS} {kw} {rest}".rstrip() + "".join(f" | {u} {p}" for u, p in users)
        fa = [was, f"{ind}forward_auth {matcher + ' ' if matcher else ''}127.0.0.1:{APORT} {{", f"{ind}\turi /check", f"{ind}}}"]
        lines[a:b + 1] = fa
        changed = True
    return "\n".join(lines) if changed else None


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "scan"
    if cmd == "scan":
        rep, sites = collect()
        for r in rep:
            st = r["skip"] or ("already converted" if r["kind"] == "was" else "WILL CONVERT")
            print(f"  {','.join(r['hosts']) or '?'}  {r['file']}:{r['line']}  users={r['users']}  {st}")
        print(f"sites: {len(sites)} -> " + ", ".join(f"{h} (cookie sa_{s['id']})" for h, s in sorted(sites.items())))
        return 0 if sites else 2
    if cmd == "apply":
        ba = sys.argv[sys.argv.index("--ba") + 1] if "--ba" in sys.argv else "basic_auth"
        stamp, done = time.strftime("%m%d-%H%M%S"), []
        os.makedirs(STATE, exist_ok=True)
        cf_txt = open(CF, encoding="utf-8").read()
        imp = f"import {STATE}/check.caddy"
        for f in files():
            new = convert_file(f)
            if f == CF and imp not in (new or cf_txt):
                new = (new or cf_txt).rstrip("\n") + f"\n\n# seoks-auth (remember device 1 year) - hub core/server/auth\n{imp}\n"
            if new is not None:
                bak = f"{f}.bak.seoksauth.{stamp}"
                os.system(f"cp -a '{f}' '{bak}'")
                st = os.stat(f)
                tmp = f + ".seoksauth.tmp"
                with open(tmp, "w", encoding="utf-8") as fh:
                    fh.write(new)
                os.chmod(tmp, st.st_mode & 0o7777)
                os.chown(tmp, st.st_uid, st.st_gid)
                os.replace(tmp, f)
                done.append([f, bak])
        if done:  # 바꾼 게 없으면 앞 회차의 되돌림 정보를 지우지 않는다
            with open(os.path.join(STATE, "last_apply.json"), "w") as fh:
                json.dump(done, fh)
        rep, sites = collect()
        write_state(sites, ba)
        print(f"changed files: {len(done)}; sites: " + ", ".join(sorted(sites)))
        return 0 if sites else 2
    if cmd == "restore":
        p = os.path.join(STATE, "last_apply.json")
        done = json.load(open(p)) if os.path.exists(p) else []
        for f, bak in done:
            os.system(f"cp -a '{bak}' '{f}'")
            print(f"restored {f}")
        os.replace(p, p + ".restored") if done else None
        return 0
    if cmd == "set-hash":
        host, new = sys.argv[2].lower(), sys.argv[3]
        if not new.startswith("$"):
            print("bad hash"); return 1
        n = 0
        for f in files():
            lines = open(f, encoding="utf-8").read().split("\n")
            for (a, b, ind, kw, args, users, hosts, kind, site) in parse(f):
                if kind == "was" and host in hosts:
                    head = lines[a].split("|")[0].rstrip()
                    lines[a] = head + "".join(f" | {u} {new}" for u, _p in users)
                    n += 1
            if n:
                st = os.stat(f)
                os.system(f"cp -a '{f}' '{f}.bak.seoksauth.{time.strftime('%m%d-%H%M%S')}'")
                with open(f, "w", encoding="utf-8") as fh:
                    fh.write("\n".join(lines))
                os.chown(f, st.st_uid, st.st_gid)
        if not n:
            print(f"{host}: no converted block found"); return 1
        ba = sys.argv[sys.argv.index("--ba") + 1] if "--ba" in sys.argv else "basic_auth"
        _rep, sites = collect()
        write_state(sites, ba)
        print(f"{host}: password changed - every device logs in again"); return 0
    print(__doc__); return 1


if __name__ == "__main__":
    sys.exit(main())
