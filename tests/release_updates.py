#!/usr/bin/env python3
"""Updates from every released version (git tags v7.2 on) to this build, with the old version's own judge and updater.

  python3 tests/release_updates.py [NEW_BUILD]    (also run by tests/run_regression.py)

NEW_BUILD is a copy of this repo (default: this repo, or $REGRESSION_NEW_BUILD). It is served over local HTTP as one
version above every release. For each release, the package of that version is built with that version's own
tools/build_dist.py, the student writes code in every problem file (each file different) and in a file the updater
never shipped, and one normal run of the old judge updates the package (the field bug of 2026-12-13: students must
reach a fixed updater with the updater they have).

Expected:
- the old judge installs the new build in one normal run and restarts, within BUDGET seconds;
- no written code is lost, and it follows its problem (the moves rules): a problem still in the new build (same
  English title, after RENAMED) has the code at its new slot; a problem that left goes to
  Mock_<set>/old/<n>_<OldTitle>.cpp (a clash: Mock_<set>/old/<name>_moved.cpp);
- no file is lost: every file that was there (outside Judge/) is still there, or its bytes are in the package or in
  Judge/.backup/ (a replaced or retired package file);
- the file the updater never shipped is untouched;
- a second run is quiet (no update, no move, nothing changes).
Every third code file is the untouched template with the student's function above main(): that is code too, so it
moves like any other and is never written over. An updater before 7.8.3 called such a file a starter (its test only
looked at the end of the file), so these files also show that the moves run in the new build's code (the restarted
judge), not in the old judge that downloaded it."""
import functools, hashlib, http.server, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, threading, time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "C2_Mock_Test"
FIRST = (7, 2)          # the first release students got (one folder per problem)
BUDGET = 180            # seconds for one old judge's update run over local HTTP (a few seconds on a normal machine)
CODE = re.compile(r"^Mock_[AB][0-9]{2}/[1-9]/[AB][0-9]{2}-[1-9]\.cpp$")
FAILED = []


def check(ok, name, detail=""):
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok or not detail else "\n        " + str(detail)[:2000]))
    if not ok:
        FAILED.append(name)


def vkey(v):
    k = [int(x) for x in v.strip().lstrip("v").split(".")]
    while len(k) > 1 and k[-1] == 0:
        k.pop()
    return tuple(k)


def git(*args, binary=False):
    p = subprocess.run(["git", "-C", REPO, *args], capture_output=True)
    return p.stdout if binary else p.stdout.decode("utf-8", "replace")


def sources():
    """[(label, tag)] of every release from FIRST on, oldest first."""
    if not os.path.exists(os.path.join(REPO, ".git")):      # a dir, or a file in a git worktree
        return []
    tags = [t for t in git("tag").split() if re.fullmatch(r"v[0-9]+(\.[0-9]+)*", t) and vkey(t) >= FIRST]
    return sorted(((t[1:], t) for t in tags), key=lambda lr: vkey(lr[0]))


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def snapshot(root, skip_judge=True):
    out = {}
    for dp, ds, fs in os.walk(root):
        if skip_judge and dp == root and "Judge" in ds:
            ds.remove("Judge")
        for n in fs:
            out[os.path.relpath(os.path.join(dp, n), root).replace(os.sep, "/")] = sha(os.path.join(dp, n))
    return out


def serve(folder):
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=folder))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def run_judge(root, args, url):
    env = dict(os.environ, JUDGE_UPDATE_URL=url, JUDGE_REPORT_URL="off")
    env.pop("JUDGE_NO_UPDATE", None)
    p = subprocess.run([sys.executable, os.path.join("Judge", "judge.py"), *args], cwd=root, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def build_package(ref, tmp):
    """The student package of a git ref, built by that ref's own tools/build_dist.py."""
    src = os.path.join(tmp, "src")
    shutil.rmtree(src, ignore_errors=True)
    os.makedirs(src)
    with tarfile.open(fileobj=io.BytesIO(git("archive", ref, binary=True))) as t:
        t.extractall(src)
    out = os.path.join(tmp, "pkg")
    shutil.rmtree(out, ignore_errors=True)
    subprocess.run([sys.executable, os.path.join(src, "tools", "build_dist.py"), "--out", out, "--no-zip"], cwd=src,
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    shutil.rmtree(src, ignore_errors=True)
    return os.path.join(out, NAME)


def new_release(new_build, tmp, above):
    """A copy of the new build with a VERSION above every release, its manifest rebuilt."""
    repo2 = os.path.join(tmp, "repo2")
    shutil.copytree(new_build, repo2, ignore=shutil.ignore_patterns(".git", "dist", "__pycache__"))
    v = ".".join(str(x) for x in above[:-1] + (above[-1] + 1,)) if len(above) > 1 else f"{above[0]}.0.1"
    with open(os.path.join(repo2, "VERSION"), "w") as f:
        f.write(v + "\n")
    subprocess.run([sys.executable, os.path.join(repo2, "tools", "build_manifest.py")], check=True,
                   stdout=subprocess.DEVNULL)
    return repo2, v


def load_layout(repo):
    sys.path.insert(0, os.path.join(repo, "tools"))
    try:
        import layout
        return layout
    finally:
        sys.path.pop(0)


def renamed_map(repo):
    """RENAMED of the new build's tools/build_manifest.py (old English title -> new English title)."""
    text = open(os.path.join(repo, "tools", "build_manifest.py"), encoding="utf-8").read()
    i = text.index("\nRENAMED = {") + len("\nRENAMED = ")
    depth, j = 0, i
    while True:
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        j += 1
        if depth == 0:
            break
    import ast
    return ast.literal_eval(text[i:j])


def expected_places(old_problems, new_problems, layout, renamed):
    """{old code path: (new code path, or the old/ path when the problem left)} by English title."""
    here = {e["en"]: e for e in new_problems.values()}
    out = {}
    for e in old_problems.values():
        src = layout.entry_code_path(e)
        t = renamed.get(e["en"], e["en"])
        if t in here:
            out[src] = layout.entry_code_path(here[t])
        else:
            out[src] = f"{e['dir'].split('/')[0]}/old/{layout.old_name(int(e['dir'].split('/')[1]), e['en'])}"
    return out


def one_update(label, ref, tmp, url, version, new_build):
    root = build_package(ref, tmp)
    print(f"From {label}")
    old_problems = json.loads(git("show", f"{ref}:problems/batch/problems.json"))
    new_problems = json.load(open(os.path.join(new_build, "problems", "batch", "problems.json"), encoding="utf-8"))
    places = expected_places(old_problems, new_problems, load_layout(new_build), renamed_map(new_build))
    written = {}
    for i, rel in enumerate(r for r in sorted(snapshot(root)) if CODE.match(r)):
        text = f"// {label}: my code for {rel}\nint main() {{ return 0; }}\n"
        if i % 3 == 1:          # a function above an untouched template main() (no comment): code, not a starter
            text = (f"#include <bits/stdc++.h>\nusing namespace std;\n\nint helper_{i}(int x) {{ return 2 * x; }}\n\n"
                    "int32_t main() {\n    cin.tie(0); ios::sync_with_stdio(0);\n\n    return 0;\n}\n")
        with open(os.path.join(root, *rel.split("/")), "w", encoding="utf-8", newline="") as f:
            f.write(text)       # newline="": the bytes hashed below, also on Windows (no \r\n)
        written[rel] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    notes = os.path.join(root, "my_notes.txt")                 # a file the updater never shipped
    with open(notes, "w", encoding="utf-8") as f:
        f.write("my notes\n")
    before = snapshot(root)
    t0 = time.time()
    rc, out = run_judge(root, ["--help", "--no-color"], url)
    dt = time.time() - t0
    m = json.load(open(os.path.join(root, "Judge", "manifest.json"), encoding="utf-8"))
    check(rc == 0 and "restarting" in out and m.get("version") == version,
          f"{label}: one normal run of the old judge installs {version}", out[-1500:])
    check(dt < BUDGET, f"{label}: the update run took {dt:.1f} s (budget {BUDGET} s)")
    after = snapshot(root)
    found = set(after.values())
    lost_code = [rel for rel, h in written.items() if h not in found]
    check(not lost_code, f"{label}: all {len(written)} written code files are still in the package", lost_code[:10])
    wrong = []
    for rel, h in written.items():
        want = places.get(rel)
        if want is None or after.get(want) == h:
            continue
        clash = [p for p, x in after.items() if x == h and re.fullmatch(r"Mock_[AB][0-9]{2}/old/.+_moved(-[0-9]+)?\.cpp", p)]
        if not clash:
            wrong.append(f"{rel} -> want {want}, is at {[p for p, x in after.items() if x == h]}")
    moved = sum(1 for rel in written if places.get(rel, rel) != rel)
    check(not wrong, f"{label}: the code follows its problem ({moved} moved or to old/, "
          f"{len(written) - moved} stay)", wrong[:8])
    kept = found | set(snapshot(os.path.join(root, "Judge", ".backup"), False).values())
    lost = [p for p, h in before.items() if p not in after and h not in kept]
    check(not lost and after.get("my_notes.txt") == before["my_notes.txt"],
          f"{label}: no file lost ({len(before)} files before); a file the updater never shipped untouched", lost[:10])
    rc, out2 = run_judge(root, ["--help", "--no-color"], url)
    check(rc == 0 and "restarting" not in out2 and "Problems changed in this update" not in out2 and snapshot(root) == after,
          f"{label}: the second run is quiet and changes nothing", out2[-800:])
    shutil.rmtree(os.path.dirname(root), ignore_errors=True)


def main(new_build=None):
    new_build = os.path.abspath(new_build or os.environ.get("REGRESSION_NEW_BUILD") or REPO)
    srcs = sources()
    if not srcs:
        print("Release updates: no git tags here: skipped")
        return 0
    top = max([vkey(v) for v, _ in srcs] + [vkey(open(os.path.join(new_build, "VERSION")).read())])
    tmp = tempfile.mkdtemp(prefix="judge_release_updates_")
    try:
        repo2, v = new_release(new_build, tmp, top)
        print(f"Release updates: every release -> this build ({new_build}) served as {v}")
        srv, url = serve(repo2)
        for label, ref in srcs:
            one_update(label, ref, tmp, url, v, new_build)
        srv.shutdown()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 1 if FAILED else 0


if __name__ == "__main__":
    rc = main(sys.argv[1] if len(sys.argv) > 1 else None)
    print("All release-update checks passed." if not rc else f"{len(FAILED)} FAILED: " + ", ".join(FAILED))
    sys.exit(rc)
