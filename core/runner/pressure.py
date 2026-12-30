#!/usr/bin/env python3
"""화면과 로그인이 먼저(12/30 석스님 "상황실 로그인이 잘 안되고 있음" — 큰 작업 하나가 서버 메모리를 다 써서 로그인이 20초씩 걸림).
서버에서 도는 작업이 무엇이든 셋을 지킨다. 값은 jobs.json server.guard.
  ① 시작 전: 로그인이 느리고 서버가 눌려 있거나 남은 메모리가 모자라면 큰 작업은 다음 1분에 다시 본다(최대 hold_min분).
  ② 도는 중: 로그인이 느려지면 그 작업을 pause_s초 세웠다가 run_s초 돌리기를 되풀이한다.
  ③ 작업 하나가 cap_mb(작업 칸 mem_cap_mb가 먼저)를 넘게 메모리를 쓰면 끊고 retry_at 뒤로 한 번 미룬다.
아침 발행 창(server.heavy_guard.windows)에는 셋 다 쉰다. 시험: python3 core/runner/test_pressure.py"""
import os
import signal
import socket
import ssl
import time

ADDR, HOST, PATH = ('127.0.0.1', 443), 'radar.3-34-169-45.sslip.io', '/api/radar/health'
PSI = '/proc/pressure'


def psi(kind, row='some', base=PSI):
    """최근 10초 동안 막힌 시간의 비율(%). 못 읽으면 0."""
    try:
        for line in open(os.path.join(base, kind)):
            if line.startswith(row + ' '):
                return float(line.split('avg10=')[1].split()[0])
    except (OSError, IndexError, ValueError):
        pass
    return 0.0


def slow(limit, addr=ADDR, host=HOST, path=PATH):
    """밖에서 여는 길(Caddy → 로그인 서버) 그대로, 이 서버 안에서 물어 limit초를 넘나. 꺼져 있으면(연결 거절) 작업 탓이 아니니 False."""
    t = time.monotonic()
    try:
        with socket.create_connection(addr, timeout=limit) as c:
            if host:
                c = ssl.create_default_context().wrap_socket(c, server_hostname=host)
            c.settimeout(max(0.05, limit - (time.monotonic() - t)))
            c.sendall(f'GET {path} HTTP/1.1\r\nHost: {host or "x"}\r\nConnection: close\r\n\r\n'.encode())
            c.recv(64)
    except OSError:
        pass
    return time.monotonic() - t >= limit * 0.9


def tight(g):
    """서버가 눌려 있고 그 탓에 로그인도 느린가. 아주 세게 눌렸으면 로그인을 재지 않아도 그렇다고 본다."""
    m = psi('memory')
    return m >= g.get('mem_hard_pct', 40) or ((m >= g.get('mem_pct', 10) or psi('io', 'full') >= g.get('io_pct', 30)) and slow(g.get('slow_s', 1.5)))


def used_mb(d):
    """묶음(cgroup v2)이 실제로 쥔 메모리 + 스왑(MB). 파일 캐시는 뺀다. 못 읽으면 0."""
    n = 0
    try:
        for line in open(os.path.join(d, 'memory.stat')):
            if line.startswith('anon '):
                n = int(line.split()[1])
                break
        n += int(open(os.path.join(d, 'memory.swap.current')).read())
    except (OSError, ValueError, TypeError):
        pass
    return n // 1048576


class Watch:
    """도는 작업 하나를 지켜본다. step()을 2초쯤마다 부른다."""

    def __init__(self, g, pgid, cg, cap_mb, tight_fn=tight, used_fn=used_mb, clock=time.monotonic):
        self.g, self.pgid, self.cg, self.cap = g, pgid, cg, cap_mb
        self.tight, self.used, self.clock = tight_fn, used_fn, clock
        self.stopped, self.until, self.next = [], 0, 0
        self.paused, self.times, self.over, self.peak = 0.0, 0, 0, 0

    def _pids(self):
        """실행기 자신을 뺀 이 작업의 프로세스. 실행기 서비스 묶음이 아니면(손으로 돌릴 때) 작업 묶음만."""
        if self.cg and os.path.basename(self.cg).startswith('seoks-runner@'):
            try:
                return [p for p in map(int, open(os.path.join(self.cg, 'cgroup.procs')).read().split()) if p != os.getpid()]
            except (OSError, ValueError):
                pass
        return [-self.pgid]

    def _kill(self, pids, sig):
        for p in pids:
            try:
                os.kill(p, sig)
            except OSError:
                pass

    def resume(self):
        if self.stopped:
            pids, self.stopped = self.stopped, []
            self._kill(pids, signal.SIGCONT)
            self.paused += self.clock() - self.t0

    def step(self):
        """'cap'이면 부른 쪽이 작업을 끊는다."""
        now = self.clock()
        if self.stopped:
            if now >= self.until:
                self.resume()
                self.next = now + self.g.get('run_s', 15)
            return None
        n = self.used(self.cg) if self.cg else 0
        self.peak = max(self.peak, n)
        self.over = self.over + 1 if self.cap and n > self.cap else 0
        if self.over >= 3:
            return 'cap'
        if now >= self.next and n >= self.g.get('pause_from_mb', 100) and self.paused < self.g.get('pause_max_s', 240):
            self.next = now + 5
            if self.tight(self.g):
                self.t0, self.stopped = self.clock(), self._pids()
                self.until = self.t0 + self.g.get('pause_s', 15)
                self.times += 1
                self._kill(self.stopped, signal.SIGSTOP)
        return None
