"""CI diagnostics: summarize a JUDGE_TRACE file (tests/trace_patch.py). Prints the runs of the accepted samples
(grid_ok / grid_warn, towers_ok / towers_warn and their copies) that did not exit 0 quickly with small memory, the slowest
runs overall, and the exit codes / signals seen. Usage: python tests/trace_summary.py trace.jsonl"""
import collections
import json
import sys

rows = []
with open(sys.argv[1]) as f:
    for line in f:
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
print(f"{len(rows)} judged runs")
codes = collections.Counter(str(r["code"]) for r in rows)
print("exit codes (None = killed at the hard limit, negative = signal):", dict(codes))
ACCEPTED = ("grid_ok", "grid_warn", "03-01", "second_try", "mine", "towers_ok", "towers_warn", "A07-3")
good = [r for r in rows if (r.get("src") or "").replace(".cpp", "") in ACCEPTED]
print(f"{len(good)} runs of the accepted samples; dt max {max((r['dt'] for r in good), default=0):.3f} s")
odd = [r for r in good if r["code"] != 0 or r["dt"] > 0.25 or (r["peak"] or 0) > 64 << 20 or r["overflow"]
       or (r.get("attempt") or 0) > 0]
print(f"odd runs of the accepted program: {len(odd)}")
for r in odd:
    print("  " + json.dumps(r))
print("slowest 12 runs overall:")
for r in sorted(rows, key=lambda r: -r["dt"])[:12]:
    print(f"  {r['dt']:7.3f} s  code {r['code']}  {r.get('problem')}  {r.get('src')}  test {r.get('test')}  "
          f"attempt {r.get('attempt')}")
