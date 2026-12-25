#!/usr/bin/env python3
"""일감 통로 한 회차 상한 시험(12/22) — python3 core/agents/tasks/test_start_cap.py → '통과 N'. 네트워크·CLI 안 씀."""
import os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R  # noqa: E402


def main():
    ran = []
    R.home_took = lambda *a: False
    R.own_gate = lambda *a: (True, None)
    R.own_end = lambda *a: None
    R.write_result = lambda req, *a: ran.append(req['id']) or 'ok'
    R.push_now = lambda *a: None

    def one(who, fn, req, tmo):
        R.T0 -= 400   # 일감 하나가 400초 걸린 셈
        return {'text': 'x'}
    R._run_one = one
    jobs = [{'id': f'j{i}'} for i in range(4)]
    with tempfile.TemporaryDirectory() as T:
        os.environ.update(RUNNER_ROOT=T, RUNNER_JOB='agent-tasks')
        q = os.path.join(T, 'state', 'queue', 'agent-tasks')
        R.START_S = 600
        R.lane('gemini', jobs)
        assert ran == ['j0', 'j1'], ran
        assert R.LATER == ['j2.gemini', 'j3.gemini'], R.LATER
        assert R.requeue() and os.path.exists(q)
        os.remove(q)
        R.LATER.clear()
        assert not R.requeue() and not os.path.exists(q)
        ran.clear()
        R.START_S = 0   # 끄면 예전대로
        R.T0 = R.time.time()
        R.lane('gemini', jobs[:3])
        assert len(ran) == 3 and not R.LATER
    print('통과 5')


if __name__ == '__main__':
    main()
