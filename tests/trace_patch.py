"""CI diagnostics only (never shipped, never committed into core/): patch a judge.py so that every judged run
appends one JSON line to the file named by JUDGE_TRACE (exit code or -signal, seconds, peak memory, the raw
ru_maxrss of wait4 and the judge's own, the test name). Usage: python tests/trace_patch.py <path to judge.py>"""
import sys

HOOK = r'''
# ---- trace hook (tests/trace_patch.py; CI diagnostics) ----
import json as _trace_json
_TRACE_RU = [None, None]
_trace_exited_peak = exited_peak


def exited_peak(maxrss):
    try:
        import resource
        _TRACE_RU[:] = [maxrss, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss]
    except Exception:
        pass
    return _trace_exited_peak(maxrss)


_trace_run_program = run_program


def run_program(exe, data, hard_limit):
    _TRACE_RU[:] = [None, None]
    t_start = time.time()
    r = _trace_run_program(exe, data, hard_limit)
    path = os.environ.get("JUDGE_TRACE")
    if path:
        got, code, dt, overflow, peak, err = r
        caller = sys._getframe(1).f_locals
        src, f = None, sys._getframe(1)
        while f is not None and src is None:          # judge_one / judge_set hold the source file
            src, f = f.f_locals.get("src"), f.f_back
        prob = str(caller.get("pdir") or "").replace("\\", "/").rstrip("/").split("/")[-2:]
        row = {"t": round(t_start, 3), "judge_pid": os.getpid(), "argv": sys.argv[1:], "exe": os.path.basename(exe),
               "problem": "/".join(prob), "src": os.path.basename(str(src)) if src else None,
               "test": caller.get("name"), "attempt": caller.get("attempt"), "in_bytes": len(data),
               "out_bytes": len(got), "code": code, "dt": round(dt, 4), "hard": hard_limit, "overflow": overflow,
               "peak": peak, "ru_maxrss": _TRACE_RU[0], "own_maxrss": _TRACE_RU[1], "mem_limit_mb": MEM_LIMIT[0],
               "launch_error": LAUNCH_ERROR[0], "err": err[-300:].decode("utf-8", "replace")}
        try:
            with open(path, "a") as f:
                f.write(_trace_json.dumps(row) + "\n")
        except OSError:
            pass
    return r
# ---- end of trace hook ----

'''

path = sys.argv[1]
src = open(path, encoding="utf-8").read()
mark = '\nif __name__ == "__main__":'
assert src.count(mark) == 1 and "trace hook" not in src, path
open(path, "w", encoding="utf-8").write(src.replace(mark, "\n" + HOOK + mark.lstrip("\n")))
print("trace hook added to", path)
