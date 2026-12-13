"""CI diagnostics (the same file in C2_PRACTICE and C2_MOCK): run the whole-folder `make` of the regression (the
accepted sample as the code of one problem, the other problems empty) N times in one student package whose judge.py
has the trace hook (tests/trace_patch.py), and report every run that does not score exactly that one problem, with
its full output and the trace rows of its judged runs.
Usage: python tests/stress_topic.py N [--direct]   (--direct: python Judge/judge.py <code> instead of make)"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = {
    "C2_PRACTICE": {"package": "C2_Practice", "folder": "03_Prefix_Sums_and_Two_Pointers", "code": "01/03-01.cpp",
                    "sample": "grid_ok.cpp", "total": " 100 / 2000"},
    "C2_MOCK": {"package": "C2_Mock_Test", "folder": "Mock_A07", "code": "3/A07-3.cpp", "sample": "towers_ok.cpp",
                "total": " 100 / 600"},
}["C2_MOCK" if os.path.isfile(os.path.join(REPO, "samples", "batch", "towers_ok.cpp")) else "C2_PRACTICE"]


def main():
    n = int(sys.argv[1])
    direct = "--direct" in sys.argv
    pkg = tempfile.mkdtemp(prefix="stress_")
    subprocess.run([sys.executable, os.path.join(REPO, "tools", "build_dist.py"), "--out", pkg, "--no-zip"],
                   check=True, stdout=subprocess.DEVNULL)
    root = os.path.join(pkg, CONFIG["package"])
    subprocess.run([sys.executable, os.path.join(REPO, "tests", "trace_patch.py"), os.path.join(root, "Judge", "judge.py")],
                   check=True)
    set1 = os.path.join(root, CONFIG["folder"])
    code_dir, code_name = os.path.split(os.path.join(set1, *CONFIG["code"].split("/")))
    shutil.copy(os.path.join(REPO, "samples", "batch", CONFIG["sample"]), os.path.join(code_dir, code_name))
    trace = os.path.join(pkg, "trace.jsonl")
    env = dict(os.environ, PYTHON=sys.executable, NO_COLOR="1", JUDGE_NO_UPDATE="1", JUDGE_REPORT_URL="off",
               STUPIDGRADER_HOME=tempfile.mkdtemp(prefix="login_"), JUDGE_TRACE=trace)
    bad, times = [], []
    for i in range(1, n + 1):
        before = os.path.getsize(trace) if os.path.exists(trace) else 0
        t0 = time.time()
        if direct:
            cmd, cwd = [sys.executable, os.path.join(root, "Judge", "judge.py"), code_name, "--no-color"], code_dir
        else:
            cmd, cwd = ["make"], set1
        r = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        dt = time.time() - t0
        times.append(dt)
        out = r.stdout.decode("utf-8", "replace")
        ok = r.returncode == 0 and ((CONFIG["total"] in out) if not direct else ("ACCEPTED" in out))
        with open(trace) as f:
            f.seek(before)
            rows = [json.loads(x) for x in f]
        odd = [x for x in rows if x["code"] != 0 or x["dt"] > 0.3 or (x["peak"] or 0) > 64 << 20 or x["overflow"]
               or (x["attempt"] or 0) > 0]
        print(f"run {i:3}: exit {r.returncode}, {dt:5.1f} s, {len(rows)} judged runs, max dt "
              f"{max((x['dt'] for x in rows), default=0):.3f} s, max peak "
              f"{max((x['peak'] or 0 for x in rows), default=0) / 2**20:.1f} MB" + ("" if ok else "   <-- FAILED"),
              flush=True)
        for x in odd:
            print("      odd run: " + json.dumps(x), flush=True)
        if not ok:
            bad.append(i)
            print("----- full output of run", i)
            print(out.encode("ascii", "backslashreplace").decode("ascii"))
            print("----- end")
    times.sort()
    print(f"\n{len(bad)} of {n} runs failed {bad}; run time median {times[len(times) // 2]:.1f} s, max {times[-1]:.1f} s")
    shutil.copy(trace, os.path.join(REPO, "trace_stress.jsonl"))
    shutil.rmtree(pkg, ignore_errors=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
