#!/usr/bin/env python3
"""
Self-update for the POSN Practice Judge (Python 3.7+, standard library only).

judge.py calls check() when it starts (at most once every 10 minutes). check() fetches manifest.json from the GitHub
repo over HTTPS, compares the SHA-256 of the files in Judge/ with it, downloads the changed files to a temp
folder, verifies every hash, test-runs the new judge.py, and only then swaps the files in with os.replace,
keeping the old version of each file in Judge/.backup/. Anything wrong (no network, slow network, a bad hash,
an odd path) means: keep the current version and say nothing. A failed update never stops the judge.

Rules
  - writes only inside Judge/ and only the files listed in the manifest; never deletes anything (a retired problem
    PDF, below, goes to Judge/.backup/_package/, it is not deleted)
  - never reads or writes student files (Mock_<set>/<problem>/<set>-<problem>.cpp, progress.json), except the moves
    below. Outside Judge/ it only handles "managed" files the students do not edit (the PDFs, Makefile and judge.bat
    of a set folder, README.txt, Guide.pdf, Progress.md, .vscode/) and "create-only" files (the empty code file of a problem, added
    only when missing). The old copy of every replaced file goes to Judge/.backup/ (package files under _package/)
  - updates only an installed package (Judge/judge.py and Judge/manifest.json exist), never the source repo
  - updates only to a strictly newer version (manifest "version", compared as numbers: 4.10 > 4.9, 4.1 = 4.1.0).
    An older release on GitHub never replaces a newer package, and the same version is left alone; a forced check
    (--update, python3 updater.py) of the same version only puts back missing or damaged files whose hash in the
    release is exactly the installed one (a build with other files keeps them)

Package layout (v7.2, one folder per problem; tools/layout.py in the repo):
  Mock_A01/Mock_A01.pdf, Makefile, judge.bat                           (sets A01 ... A14, B01 ... B08)
  Mock_A01/3/A01-3.cpp, 3_<English_Title>.pdf                          (a problem folder holds nothing else)

Speed: files are downloaded in parallel (each one retried), and a whole problem folder comes as one zip ("bundle")
when many of its files are needed, so a new set of problems takes a few requests instead of thousands. Every file
taken from a bundle is still checked against its own hash in the manifest.

Moves (a later release moves or replaces problems): the manifest lists, for the problems.json of an earlier
release, where each problem's code file goes ("moves": {sha256 of that problems.json: [[from, to], ...]}; the same
English title = the same problem). After an update this updater finds the hash of the problems.json it replaced
(Judge/.backup/) and moves the files once (Judge/.moves_done remembers it). A file moves only when the student
wrote something in it (an empty starter stays); a written file is never overwritten (on a clash the incoming file
goes to Mock_<set>/old/ under a free name and the clash is reported); the file of a replaced problem goes to
Mock_<set>/old/<n>_<OldTitle>.cpp; nothing is deleted; files the updater did not ship are never touched.
The moves wait until the update has finished (the installed manifest lists the installed problems.json,
moves_due): an update stopped half-way (a file open in another program) neither moves nor records anything, and
the run that finishes it drops a hash an older updater recorded half-way (forget_moves), so its moves still run.

Retired PDFs: a problem's PDF is named after its English title. When the title changes, the new manifest no longer
lists the old name; the old PDF is moved to Judge/.backup/_package/ only when its bytes are exactly what this
updater installed (the hash in the installed Judge/manifest.json) and the new manifest manages another PDF in the
same problem folder. A file with other bytes stays where it is.

Slow or broken networks (field bug 2026-12-13: students on 4.5.1 never got 4.6.1): the first request is a tiny one
(VERSION, PROBE_TIMEOUT), so an offline computer finds out at once and an up-to-date one downloads nothing more; the
manifest, bundles and files then get TIMEOUT per network operation and TRIES attempts. Files already downloaded and
verified stay in Judge/.update_tmp/ when a check fails or is interrupted, so the next try goes on from there. The
stamp (Judge/.update_check, at most one automatic check every 10 minutes) is written only after a check that finished,
so a failed or interrupted check never blocks the next run. A forced check (--update) trusts the hashes of the
installed manifest like the automatic one (it only adds missing files); --repair (and python3 updater.py) re-reads
every file. A file another program holds open (a PDF in a viewer, on Windows) is skipped: the update fails with its
name, everything else stays installed, and the next run tries again.

Recovery:  python3 ../Judge/updater.py      re-check every file and re-download changed or damaged ones
"""
import concurrent.futures
import hashlib
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile

REPO = "Petkub/C2_MOCK"
BASE_URL = "https://raw.githubusercontent.com/" + REPO + "/main/"      # the one place the hosting is set
TIMEOUT = 15.0                      # seconds per network operation (connect, each read) after the probe
PROBE_TIMEOUT = 3.0                 # the first request (VERSION, a few bytes): offline computers find out quickly
CHECK_INTERVAL = 600                # seconds between automatic checks (10 minutes)
MAX_MANIFEST = 8 * 1024 * 1024      # bytes
MAX_FILE = 64 * 1024 * 1024
MAX_BUNDLE = 64 * 1024 * 1024
TRIES = 3                           # attempts per download (manifest, bundle, file); the probe: one
WORKERS = 8                         # parallel downloads
BUNDLE_MIN = 8                      # fetch a folder's bundle when at least this many of its files are needed
NOTIFY_MIN = 20                     # say "Downloading ..." when an update needs at least this many files
TMP_DAYS = 7                        # a Judge/.update_tmp/ older than this (an abandoned try) is removed
STOP = threading.Event()            # set on Ctrl-C or a failed download: the other downloads end at their next read
ROOT = os.path.dirname(os.path.abspath(__file__))
STAMP = ".update_check"             # Judge/.update_check: time of the last check
BACKUP = ".backup"
TMP = ".update_tmp"
NEVER_UPDATE = {"manifest.json", "progress.json", "progress.json.tmp"}
SET_DIR = r"Mock_(?P<s>[AB][0-9]{2})"       # a set folder: Mock_A01 (Track A), Mock_B08 (Track B)
# create-only: a student's own file, Mock_<set>/<n>/<set>-<n>.cpp (the set and the number must agree)
SET_FILE = re.compile(r"^" + SET_DIR + r"/(?P<n>[1-9])/(?P=s)-(?P=n)\.cpp$")
OLD_FILE = re.compile(r"^Mock_[AB][0-9]{2}/old/[0-9A-Za-z_-]+\.cpp$")       # where a replaced problem's file goes
MOVES_DONE = ".moves_done"          # Judge/.moves_done: hashes of the old problems.json whose moves were applied
STARTER_BODY = "cin.tie(0);ios::sync_with_stdio(0);return0;}"
PDF_TITLE = r"[A-Za-z0-9_]{1,60}"
PROBLEM_PDF = re.compile(r"^Mock_[AB][0-9]{2}/(?P<n>[1-9])/(?P=n)_" + PDF_TITLE + r"\.pdf$")   # Mock_A01/3/3_<Title>.pdf
MANAGED_FILE = re.compile(                                  # replaced when they change
    r"^(?:" + SET_DIR + r"/(?:Makefile|judge\.bat|Mock_(?P=s)\.pdf)"
    r"|Guide\.pdf|README\.txt|Progress\.md|\.vscode/(?:tasks|settings)\.json)$")


class Result:
    def __init__(self, status, message, version="", files=()):
        self.status = status            # "updated", "current", "skipped", "failed"
        self.message = message
        self.version = version
        self.files = list(files)


class Locked(Exception):
    """Package files another program holds open (Windows: a PDF in a viewer); everything else was installed."""
    def __init__(self, paths):
        Exception.__init__(self, ", ".join(paths))
        self.paths = paths


class Meter:
    """Counts downloaded bytes and finished downloads and reports them through progress(text, done) now and then
    (from the download threads, one at a time)."""
    def __init__(self, progress, label, total):
        self.progress, self.label, self.total = progress, label, total
        self.bytes, self.done, self.shown = 0, 0, 0.0
        self.lock = threading.Lock()

    def add(self, n=0, finished=False):
        with self.lock:
            self.bytes += n
            self.done += 1 if finished else 0
            now = time.time()
            if self.progress is not None and (now - self.shown >= 0.2 or (finished and self.done == self.total)):
                self.shown = now
                self.progress(self.text(), finished and self.done == self.total)

    def text(self):
        return f"{self.label} {self.bytes / 1e6:.1f} MB ({self.done}/{self.total})"


# ----------------------------------------------------------------------------- helpers
def base_url():
    """BASE_URL, or JUDGE_UPDATE_URL (for testing: HTTPS, or plain HTTP to this computer only)."""
    url = os.environ.get("JUDGE_UPDATE_URL") or BASE_URL
    if not url.endswith("/"):
        url += "/"
    if not (url.startswith("https://") or url.startswith("http://127.0.0.1:") or url.startswith("http://localhost:")):
        raise ValueError("the update URL must use https")
    return url


def fetch(url, limit, fresh=False, tries=1, timeout=None, meter=None):
    """Download url (at most limit bytes), trying up to tries times, timeout seconds per network operation (default
    TIMEOUT). Raises on any problem. fresh: skip the CDN cache (GitHub raw keeps a file for up to 5 minutes), used by
    the forced check so --update sees a new version at once. meter: counts the bytes as they come."""
    if fresh:
        url += "?t=" + str(int(time.time()))
    req = urllib.request.Request(url, headers={"User-Agent": "posn-judge-updater"})
    for attempt in range(tries):
        got = 0
        try:
            parts = []
            if STOP.is_set():
                raise InterruptedError("stopped")
            with urllib.request.urlopen(req, timeout=timeout or TIMEOUT) as r:
                while got <= limit:
                    if STOP.is_set():
                        raise InterruptedError("stopped")
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    parts.append(chunk)
                    got += len(chunk)
                    if meter is not None:
                        meter.add(len(chunk))
            data = b"".join(parts)
            break
        except Exception as ex:
            if meter is not None:
                meter.add(-got)
            if attempt + 1 == tries or STOP.is_set():
                raise
            time.sleep(0.5 * (attempt + 1))
    if len(data) > limit:
        raise ValueError("file too big: " + url)
    if meter is not None:
        meter.add(finished=True)
    return data


def probe(url, fresh):
    """The published version (the repo's VERSION file: a few bytes, PROBE_TIMEOUT, one try), or None when the
    server has no such file. Raises when the server cannot be reached, so an offline check ends at once."""
    try:
        text = fetch(url + "VERSION", 64, fresh, 1, PROBE_TIMEOUT).decode("utf-8", "replace").strip()
    except urllib.error.HTTPError:
        return None
    return text if version_key(text) is not None else None


def explain(ex, stage):
    """One plain line for a failed check: what went wrong (stage: "probe", "manifest", "download", "install")."""
    what = {"probe": "checking the version", "manifest": "reading the file list", "download": "downloading",
            "install": "installing"}.get(stage, stage)
    reason = getattr(ex, "reason", None)
    if isinstance(ex, Locked):
        n = len(ex.paths)
        return (f"Couldn't replace {n} file{'s' if n > 1 else ''} that another program has open (close the PDF "
                f"viewer): {', '.join(ex.paths[:3])}{' ...' if n > 3 else ''}")
    if isinstance(ex, urllib.error.HTTPError):
        return f"Couldn't reach GitHub: it answered HTTP {ex.code} while {what}"
    if isinstance(ex, (socket.timeout, TimeoutError)) or isinstance(reason, (socket.timeout, TimeoutError)):
        limit = PROBE_TIMEOUT if stage == "probe" else TIMEOUT
        return f"Couldn't reach GitHub: no answer for {limit:.0f} s while {what} (slow or no internet)"
    if isinstance(reason, socket.gaierror):
        return "Couldn't reach GitHub: no internet (its address could not be found)"
    if isinstance(ex, urllib.error.URLError):
        text = getattr(reason, "strerror", None) or str(reason)
        return f"Couldn't reach GitHub: {text[:1].lower() + text[1:]} while {what}"
    if isinstance(ex, (ConnectionError, EOFError)) or type(ex).__module__ == "http.client":
        return f"Couldn't reach GitHub: the connection broke while {what} ({type(ex).__name__})"
    if isinstance(ex, ValueError) and str(ex).startswith("hash mismatch"):
        return f"Couldn't update: {ex} (GitHub may be in the middle of a release: try again in 5 minutes)"
    if isinstance(ex, OSError):
        return f"Couldn't update: {type(ex).__name__}: {ex} while {what}"
    return f"Couldn't update: {type(ex).__name__}: {ex}"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    try:
        with open(path, "rb") as f:
            return sha256(f.read())
    except OSError:
        return None


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def judge_path(rel):
    """Path inside Judge/ for a manifest entry, or None when the entry is not allowed."""
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel or rel.startswith("/"):
        return None
    parts = rel.split("/")
    if any(p in ("", ".", "..") or p.startswith(".") or p == "__pycache__" for p in parts):
        return None
    if rel in NEVER_UPDATE:
        return None
    return os.path.join(*parts)


def set_path(rel):
    """Path (relative to the folder holding Judge/) of a create-only set-folder file, or None."""
    return os.path.join(*rel.split("/")) if isinstance(rel, str) and SET_FILE.match(rel) else None


def problem_pdf(rel):
    """True for a problem's own PDF (Mock_<set>/<n>/<n>_<Title>.pdf, the same number twice)."""
    return isinstance(rel, str) and bool(PROBLEM_PDF.match(rel))


def managed_path(rel):
    """Path (relative to the folder holding Judge/) of a managed package file, or None."""
    ok = isinstance(rel, str) and (MANAGED_FILE.match(rel) or problem_pdf(rel))
    return os.path.join(*rel.split("/")) if ok else None


def good_spec(spec):
    return (isinstance(spec, list) and len(spec) == 2 and is_hash(spec[0]) and isinstance(spec[1], str)
            and ".." not in spec[1])


def source_of(rel, sources):
    """Repo path of a Judge/ file: the longest matching prefix in the manifest's sources map."""
    best = None
    for prefix, repo_dir in sources.items():
        if rel.startswith(prefix) and (best is None or len(prefix) > len(best)):
            best = prefix
    if best is None:
        raise ValueError("no source for " + rel)
    return sources[best] + rel[len(best):]


def is_hash(s):
    return isinstance(s, str) and len(s) == 64 and all(c in "0123456789abcdef" for c in s)


def plan_bundles(remote):
    """{repo path of a zip: (sha256, Judge/ folder prefix)} from the manifest. Raises ValueError when not acceptable."""
    out = {}
    for name, spec in (remote.get("bundles") or {}).items():
        if (not isinstance(name, str) or ".." in name or name.startswith("/") or "\\" in name
                or not isinstance(spec, dict) or not is_hash(spec.get("sha256"))
                or not isinstance(spec.get("prefix"), str) or judge_path(spec["prefix"].rstrip("/")) is None):
            raise ValueError("bad bundle: " + str(name))
        out[name] = (spec["sha256"], spec["prefix"])
    return out


# ----------------------------------------------------------------------------- planning
def listing(base):
    """Every file under base as a "/" path (one directory read per folder instead of one stat per file: fast on
    Windows and on WSL's /mnt/c). Dot folders (.backup, .update_tmp, .build, .git) are skipped, except .vscode."""
    out = set()
    for dp, ds, fs in os.walk(base):
        ds[:] = [d for d in ds if not d.startswith(".") or d == ".vscode"]
        rel = os.path.relpath(dp, base).replace(os.sep, "/")
        prefix = "" if rel == "." else rel + "/"
        out.update(prefix + f for f in fs)
    return out


def plan(judge_dir, remote, local, rehash, progress=None):
    """Lists of (path, repo path, sha): Judge/ files to update, managed package files to replace, create-only
    set files to add. A file whose hash in the release is the one of the installed manifest is trusted without
    reading it (only a missing one is fetched again); rehash (--repair) re-reads every file. progress(text, done)
    hears "Comparing files ... n/N". Raises ValueError when the manifest is not acceptable."""
    files, sources = remote.get("files"), remote.get("sources")
    if not isinstance(files, dict) or not isinstance(sources, dict) or not isinstance(remote.get("version"), str):
        raise ValueError("bad manifest")
    if not all(isinstance(k, str) and isinstance(v, str) and ".." not in k and ".." not in v for k, v in sources.items()):
        raise ValueError("bad sources")
    base = os.path.dirname(judge_dir)
    jrel = os.path.relpath(judge_dir, base).replace(os.sep, "/") + "/"
    have = listing(base)
    total = len(files) + len(remote.get("managed") or {}) + len(remote.get("create_only") or {})
    count = [0, 0.0]

    def tick():
        count[0] += 1
        now = time.time()
        if progress is not None and now - count[1] >= 0.2:
            count[1] = now
            progress(f"Comparing files ... {count[0]}/{total}", False)

    def exists(rel, full):
        return rel in have or os.path.exists(full)      # the second test: another letter case (Windows, macOS)

    def differs(rel, full, sha, trusted):
        tick()
        if not exists(rel, full):
            return True
        if rehash or not trusted:
            return file_sha(full) != sha
        return False             # same hash as the installed manifest: trust it, do not re-read the file

    known = local.get("files", {}) if isinstance(local, dict) else {}
    updates = []
    for rel, sha in files.items():
        p = judge_path(rel)
        if p is None or not is_hash(sha):
            raise ValueError("bad path in manifest: " + str(rel))
        if differs(jrel + rel, os.path.join(judge_dir, p), sha, known.get(rel) == sha):
            updates.append((p, source_of(rel, sources), sha))
    known_managed = local.get("managed", {}) if isinstance(local, dict) else {}
    managed = []
    for rel, spec in (remote.get("managed") or {}).items():
        p = managed_path(rel)
        if p is None or not good_spec(spec):
            raise ValueError("bad managed entry: " + str(rel))
        if differs(rel, os.path.join(base, p), spec[0], known_managed.get(rel) == spec):
            managed.append((p, spec[1], spec[0]))
    creates = []
    for rel, spec in (remote.get("create_only") or {}).items():
        p = set_path(rel)
        if p is None or not good_spec(spec):
            raise ValueError("bad create-only entry: " + str(rel))
        tick()
        if not exists(rel, os.path.join(base, p)):
            creates.append((p, spec[1], spec[0]))
    if progress is not None:
        progress(f"Comparing files ... {total}/{total}", True)
    return updates, managed, creates


def plan_retired(judge_dir, remote, local):
    """Problem PDFs to move to Judge/.backup/_package/: [path]. A PDF that the installed manifest manages and the
    new one does not (the problem's title changed), only when its bytes are still the ones this updater installed
    and the new manifest manages another PDF in the same problem folder."""
    new = remote.get("managed") or {}
    old = local.get("managed") if isinstance(local, dict) else None
    if not isinstance(old, dict):
        return []
    folders = {rel.rsplit("/", 1)[0] for rel in new if problem_pdf(rel)}
    base = os.path.dirname(judge_dir)
    out = []
    for rel, spec in old.items():
        if rel in new or not problem_pdf(rel) or not good_spec(spec) or rel.rsplit("/", 1)[0] not in folders:
            continue
        p = os.path.join(*rel.split("/"))
        if os.path.isfile(os.path.join(base, p)) and file_sha(os.path.join(base, p)) == spec[0]:
            out.append(p)
    return out


def retire(judge_dir, paths):
    """Move each retired PDF to Judge/.backup/_package/ (after the new files are in place). Never raises."""
    base = os.path.dirname(judge_dir)
    for p in paths:
        try:
            bak = os.path.join(judge_dir, BACKUP, "_package", p)
            os.makedirs(os.path.dirname(bak), exist_ok=True)
            os.replace(os.path.join(base, p), bak)
        except OSError:
            pass


def cached(tmp, item):
    """True when an earlier, failed or interrupted try already downloaded and verified this file into tmp."""
    return file_sha(os.path.join(tmp, item[0])) == item[2]


def choose_bundles(items, bundles):
    """[(repo path of a zip, its sha256, {Judge/ path: sha256} of the items it holds)]: a folder's bundle is worth it
    when it holds at least BUNDLE_MIN of the needed files."""
    wanted = {p.replace(os.sep, "/"): sha for p, _, sha in items}
    out = []
    for name, (sha, prefix) in sorted((bundles or {}).items()):
        mine = {rel: s for rel, s in wanted.items() if rel.startswith(prefix)}
        if len(mine) >= BUNDLE_MIN:
            out.append((name, sha, mine))
    return out


def requests_for(items, chosen):
    """How many downloads items need: the chosen bundles plus one per other repo file."""
    inside = {rel for _, _, mine in chosen for rel in mine}
    return len(chosen) + len({src for p, src, _ in items if p.replace(os.sep, "/") not in inside})


def each_done(jobs):
    """The jobs as they finish. Waits in short steps, so Ctrl-C works on Windows too (a plain wait ignores it)."""
    pending = set(jobs)
    while pending:
        done, pending = concurrent.futures.wait(pending, timeout=0.5,
                                                return_when=concurrent.futures.FIRST_COMPLETED)
        for job in done:
            yield job


def from_bundles(chosen, tmp, url, fresh, pool, meter=None):
    """Save into tmp the items that come in the chosen bundles, each bundle as soon as it is in (so an interrupted
    try keeps it); returns their Judge/ paths. A member is taken only when its hash is the one in the manifest;
    whatever a bundle lacks is downloaded on its own afterwards."""
    jobs = {pool.submit(fetch, url + name, MAX_BUNDLE, fresh, TRIES, None, meter): (name, sha, mine)
            for name, sha, mine in chosen}
    got = set()
    for job in each_done(jobs):
        name, sha, mine = jobs[job]
        data = job.result()
        if sha256(data) != sha:
            raise ValueError("hash mismatch: " + name)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            sizes = {i.filename: i.file_size for i in z.infolist()}
            for rel, s in mine.items():
                if sizes.get(rel, MAX_FILE + 1) <= MAX_FILE:
                    member = z.read(rel)
                    if sha256(member) == s:
                        save(member, os.path.join(*rel.split("/")), tmp)
                        got.add(rel)
    return got


def save(data, p, tmp):
    dest = os.path.join(tmp, p)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(data)
    if p.endswith(".py"):
        compile(data.decode("utf-8"), p, "exec")       # a syntax error must never reach Judge/


def download(items, tmp, url, fresh, pool, chosen=(), meter=None):
    """Download every item into tmp (same relative paths), in parallel, from the chosen bundles where that saves
    requests, and verify its hash. Each file is saved as soon as its download is checked, so a later try keeps it.
    Raises on any mismatch or failed download."""
    got = from_bundles(chosen, tmp, url, fresh, pool, meter) if chosen else set()
    rest = [item for item in items if item[0].replace(os.sep, "/") not in got]
    by_src = {}
    for item in rest:                                   # e.g. one template.cpp for all the N.cpp files
        by_src.setdefault(item[1], []).append(item)
    jobs = {pool.submit(fetch, url + src.replace(os.sep, "/"), MAX_FILE, fresh, TRIES, None, meter): src
            for src in sorted(by_src)}
    for job in each_done(jobs):
        data = job.result()
        for p, _, sha in by_src[jobs[job]]:
            if sha256(data) != sha:
                raise ValueError("hash mismatch: " + p)
            save(data, p, tmp)


def test_new_judge(tmp):
    """The downloaded judge.py must at least start and print its help."""
    j = os.path.join(tmp, "judge.py")
    if not os.path.isfile(j):
        return
    env = dict(os.environ, JUDGE_NO_UPDATE="1")
    r = subprocess.run([sys.executable, j, "--help"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       env=env, timeout=30)
    if r.returncode != 0:
        raise ValueError("the new judge.py does not run")


def move(src, dest):
    """os.replace, tried again for a moment when Windows says a file is in use (a virus scanner reading a new file)."""
    for attempt in range(5):
        try:
            return os.replace(src, dest)
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.2)


def replace_file(src, dest, bak):
    """Move src over dest; the old dest (if any) is kept at bak (and put back when src cannot be moved in)."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    kept = os.path.exists(dest)
    if kept:
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        move(dest, bak)
    try:
        move(src, dest)
    except BaseException:
        if kept and not os.path.exists(dest):
            os.replace(bak, dest)
        raise


def apply(judge_dir, updates, managed, creates, tmp):
    """Swap the verified files in: data first, judge.py last; keep the old file in Judge/.backup/. A package file
    that another program holds open (PermissionError) is skipped; returns their package paths."""
    order = sorted(updates, key=lambda u: (u[0].endswith(".py"), u[0] == "judge.py"))
    for p, _, _ in order:
        replace_file(os.path.join(tmp, p), os.path.join(judge_dir, p), os.path.join(judge_dir, BACKUP, p))
    base = os.path.dirname(judge_dir)
    locked = []
    for p, _, _ in managed:
        try:
            replace_file(os.path.join(tmp, "_managed", p), os.path.join(base, p),
                         os.path.join(judge_dir, BACKUP, "_package", p))
        except PermissionError:
            locked.append(p.replace(os.sep, "/"))
    for p, _, _ in creates:
        dest = os.path.join(base, p)
        if not os.path.exists(dest):                # create only, never overwrite a student's file
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            move(os.path.join(tmp, "_sets", p), dest)
    return locked


def touch_stamp(judge_dir):
    try:
        with open(os.path.join(judge_dir, STAMP), "w") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n")
    except OSError:
        pass


def checked_recently(judge_dir):
    try:
        return time.time() - os.path.getmtime(os.path.join(judge_dir, STAMP)) < CHECK_INTERVAL
    except OSError:
        return False


# ----------------------------------------------------------------------------- moves (student files follow problems)
def is_starter(path):
    """True for an empty file or the untouched template: besides the template's own `#include <bits/stdc++.h>` and
    `using namespace std;` lines (exactly, nothing after them), nothing but the template's main() (int or int32_t;
    whitespace, CRLF and a BOM do not count). A file with the student's comments or functions above an untouched
    main() is the student's code: apply_moves moves it with its problem and never writes over it (the old "ends with
    main()" test called it a starter; found in C1's old-folder tidy, 2026-12-17)."""
    try:
        with open(path, "rb") as f:
            data = f.read(65537)
    except OSError:
        return False
    if len(data) > 65536:
        return False
    lines = data.decode("utf-8", "replace").lstrip("\ufeff").splitlines()
    rest = [l for l in (x.strip() for x in lines)            # the template's own lines, exactly (no comment after them)
            if l and "".join(l.split()) not in ("#include<bits/stdc++.h>", "usingnamespacestd;")]
    text = "".join("".join(rest).split())
    return not text or text in ("intmain(){" + STARTER_BODY, "int32_tmain(){" + STARTER_BODY)


def good_moves(pairs):
    return (isinstance(pairs, list) and all(isinstance(m, list) and len(m) == 2 and isinstance(m[0], str)
            and isinstance(m[1], str) and SET_FILE.match(m[0]) and (SET_FILE.match(m[1]) or OLD_FILE.match(m[1]))
            for m in pairs))


def free_name(path):
    """path, or path with -2, -3 ... before .cpp when it is taken."""
    stem, i = path[:-4], 2
    while os.path.exists(path):
        path, i = f"{stem}-{i}.cpp", i + 1
    return path


def apply_moves(base, pairs):
    """Move each written code file to its destination; returns [(from, to, clash)] as package paths. clash: the
    planned place held written code, so the incoming file went to Mock_<set>/old/ instead (nothing is overwritten)."""
    held = []
    for src, dst in pairs:                       # 1. every file that moves goes to a hidden name first (swaps)
        s = os.path.join(base, *src.split("/"))
        t = os.path.join(os.path.dirname(s), ".moving_" + os.path.basename(s))
        if os.path.exists(t):                    # an earlier run stopped half-way
            held.append((src, dst, t))
        elif os.path.isfile(s) and not is_starter(s):
            os.replace(s, t)
            held.append((src, dst, t))
    done = []
    for src, dst, t in held:                     # 2. into place; never over written code
        d = os.path.join(base, *dst.split("/"))
        clash = False
        if os.path.exists(d) and not (os.path.isfile(d) and is_starter(d)):
            if OLD_FILE.match(dst):              # that name in old/ is taken: the next free one
                d = free_name(d)
            else:                                # the place holds written code: the incoming file goes to old/
                d = free_name(os.path.join(base, dst.split("/")[0], "old", src.split("/")[-1][:-4] + "_moved.cpp"))
                clash = True
        os.makedirs(os.path.dirname(d), exist_ok=True)
        os.replace(t, d)
        done.append((src, os.path.relpath(d, base).replace(os.sep, "/"), clash))
    return done


def refill_starters(base, manifest, vacated):
    """Put an empty starter back where a file moved away (the slot now holds another problem)."""
    empty = sha256(b"")
    for rel in vacated:
        spec = (manifest.get("create_only") or {}).get(rel)
        p = os.path.join(base, *rel.split("/"))
        if good_spec(spec) and spec[0] == empty and not os.path.exists(p):
            open(p, "wb").close()


PROBLEMS_JSON = "problems/batch/problems.json"   # Judge/-relative; earlier releases' moves are keyed by its sha256


def moves_due(judge_dir, manifest, old):
    """True when the installed manifest came with the installed problems.json and that is not the old one (old: the
    hash of the problems.json in Judge/.backup/): only then are its moves for old the right ones, and only then may
    old be recorded in Judge/.moves_done. An update that stopped after the Judge files went in (a package file another
    program holds open, e.g. a PDF on Windows) leaves the previous release's manifest, which lists the old
    problems.json itself and has no moves for it: before 2026-12-18 old was recorded then, so the finished update
    skipped its moves for good."""
    files = manifest.get("files") if isinstance(manifest, dict) else None
    want = files.get(PROBLEMS_JSON) if isinstance(files, dict) else None
    return is_hash(want) and want != old and file_sha(os.path.join(judge_dir, *PROBLEMS_JSON.split("/"))) == want


def forget_moves(judge_dir, local):
    """Just before a new manifest is installed (local: the installed one): when the problems.json in Judge/.backup/
    is the one local lists, this update is the one that replaced it, so its moves have not run on this layout yet (a
    release that reuses an older problems.json byte for byte needs its moves again too). An updater before this fix
    recorded it in Judge/.moves_done anyway when this update stopped half-way: drop it, so follow_moves runs them. An
    unreadable or undecodable file is left alone; an OSError while rewriting it fails the update (the next run tries
    again)."""
    old = file_sha(os.path.join(judge_dir, BACKUP, *PROBLEMS_JSON.split("/")))
    files = local.get("files") if isinstance(local, dict) else None
    if old is None or not isinstance(files, dict) or files.get(PROBLEMS_JSON) != old:
        return
    marker = os.path.join(judge_dir, MOVES_DONE)
    try:
        with open(marker, encoding="utf-8") as f:
            done = f.read().split()
    except (OSError, ValueError):            # missing, a folder, or not UTF-8: never block the update
        return
    if old in done:
        with open(marker + ".tmp", "w", encoding="utf-8") as f:
            f.write("".join(h + "\n" for h in done if h != old))
        os.replace(marker + ".tmp", marker)


def follow_moves(judge_dir=ROOT):
    """Once after an update that moved or replaced problems: move the student's written files to their problems'
    new places. Returns [(from, to, clash)]; never raises (a failure leaves the files where they are)."""
    try:
        old = file_sha(os.path.join(judge_dir, BACKUP, "problems", "batch", "problems.json"))
        if old is None:
            return []
        marker = os.path.join(judge_dir, MOVES_DONE)
        try:
            with open(marker, encoding="utf-8") as f:
                if old in f.read().split():
                    return []
        except OSError:
            pass
        manifest = load_json(os.path.join(judge_dir, "manifest.json"))
        if not moves_due(judge_dir, manifest, old):     # the update has not finished: neither move nor record yet
            return []
        pairs = ((manifest or {}).get("moves") or {}).get(old)
        done = []
        if good_moves(pairs):
            base = os.path.dirname(judge_dir)
            done = apply_moves(base, pairs)
            refill_starters(base, manifest, [src for src, _, _ in done])
        with open(marker, "a", encoding="utf-8") as f:
            f.write(old + "\n")
        return done
    except Exception:
        return []


# ----------------------------------------------------------------------------- versions
def version_key(v):
    """(4, 1) for "4.1.0" and "4.1" (trailing zeros dropped, so they are equal), or None when v is not a version."""
    s = str(v).strip()
    if not re.fullmatch(r"[0-9]+(\.[0-9]+)*", s):
        return None
    key = [int(x) for x in s.split(".")]
    while len(key) > 1 and key[-1] == 0:
        key.pop()
    return tuple(key)


def installed_view(remote, local):
    """The part of the release manifest that is exactly what is installed (the same hash in both): a forced check of
    the same version repairs only these files, so nothing the installed version does not have comes in or goes."""
    view = dict(remote)
    for key in ("files", "managed", "create_only"):
        mine = local.get(key) or {}
        view[key] = {k: v for k, v in (remote.get(key) or {}).items() if mine.get(k) == v}
    view.pop("bundles", None)
    return view


# ----------------------------------------------------------------------------- main entry
def drop_stale_tmp(tmp):
    """Remove Judge/.update_tmp/ when it is older than TMP_DAYS (a try nobody finished)."""
    try:
        if time.time() - os.path.getmtime(tmp) > TMP_DAYS * 86400:
            shutil.rmtree(tmp, ignore_errors=True)
    except OSError:
        pass


def check(judge_dir=ROOT, force=False, notify=None, progress=None, repair=False):
    """Update Judge/ if the repo has a strictly newer version (same version + force: repair only; an older
    release: nothing). Returns a Result; never raises (Ctrl-C excepted: the next run goes on from where it stopped).
    force: check now (--update); repair: also re-read every installed file (--repair). notify(text) is called once
    before a big download (NOTIFY_MIN files or more), so the student knows why the judge waits; progress(text, done),
    when given, hears "Comparing files ... n/N" and "Downloading ... MB (n/N)" as they change (done: the last one).
    The stamp of the 10-minute interval is written only when the check finished (updated or current)."""
    local = load_json(os.path.join(judge_dir, "manifest.json"))
    if not os.path.isfile(os.path.join(judge_dir, "judge.py")) or local is None:
        return Result("skipped", "not an installed Judge package (no manifest.json next to judge.py)")
    if not force and checked_recently(judge_dir):
        return Result("skipped", "checked recently")
    force = force or repair
    version = str(local.get("version", "?"))
    tmp = os.path.join(judge_dir, TMP)
    drop_stale_tmp(tmp)
    stage = "probe"

    def finished(result):
        touch_stamp(judge_dir)
        shutil.rmtree(tmp, ignore_errors=True)
        return result

    try:
        url = base_url()
        old = version_key(version)
        published = probe(url, force)
        if not force and published is not None and old is not None and version_key(published) <= old:
            return finished(Result("current", f"Judge v{version} is up to date", version))  # nothing more to fetch
        stage = "manifest"
        data = fetch(url + "manifest.json", MAX_MANIFEST, force, TRIES)
        remote = json.loads(data.decode("utf-8"))
        if not isinstance(remote, dict):
            raise ValueError("bad manifest")
        new = version_key(remote.get("version"))
        if new is None:
            raise ValueError("bad version in manifest")
        if old is not None and new < old:      # e.g. a newer build than the last release: never go back
            return finished(Result("current", f"Judge v{version} is newer than the published v{remote['version']}: "
                                              "kept", version))
        same = old is not None and new == old
        if same and not force:
            return finished(Result("current", f"Judge v{version} is up to date", version))
        if same:
            remote = installed_view(remote, local)      # repair what is installed, change nothing else
        updates, managed, creates = plan(judge_dir, remote, local, repair, progress if force else None)
        bundles = plan_bundles(remote)
        retired = [] if same else plan_retired(judge_dir, remote, local)
        if not updates and not managed and not creates and not retired:
            if same or remote["version"] == version:
                return finished(Result("current", f"Judge v{version} is up to date", version))
        stage = "download"
        count = len(updates) + len(managed) + len(creates)
        if notify is not None and progress is None and count >= NOTIFY_MIN:
            notify(f"Downloading Judge v{remote['version']} ({count} files) ...")
        os.makedirs(tmp, exist_ok=True)
        lists = [(updates, tmp, True), (managed, os.path.join(tmp, "_managed"), False),
                 (creates, os.path.join(tmp, "_sets"), False)]
        todo = [([it for it in items if not cached(dest, it)], dest, use) for items, dest, use in lists]
        todo = [(items, dest, choose_bundles(items, bundles) if use else []) for items, dest, use in todo]
        total = sum(requests_for(items, chosen) for items, _, chosen in todo)
        meter = Meter(progress if (force or count >= NOTIFY_MIN) else None,
                      f"Downloading Judge v{remote['version']} ...", total)
        if total:
            STOP.clear()
            with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
                try:
                    for items, dest, chosen in todo:
                        download(items, dest, url, force, pool, chosen, meter)
                except BaseException:       # Ctrl-C or a failed download: stop the others at once
                    STOP.set()
                    raise
        stage = "install"
        test_new_judge(tmp)
        locked = apply(judge_dir, updates, managed, creates, tmp)
        retire(judge_dir, retired)
        if locked:                                      # the rest is in; the next run tries these again
            raise Locked(locked)
        names = [p.replace(os.sep, "/") for p, _, _ in updates + managed + creates]
        if same:                                        # the installed manifest stays as it is
            return finished(Result("updated", f"repaired {len(names)} files of v{version}", version, names))
        forget_moves(judge_dir, local)                  # its moves may have been marked done half-way
        with open(os.path.join(tmp, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(remote, f, indent=0, sort_keys=True)      # what is installed now
            f.write("\n")
        os.replace(os.path.join(tmp, "manifest.json"), os.path.join(judge_dir, "manifest.json"))
        names += [p.replace(os.sep, "/") + " (old title, moved to Judge/.backup/_package/)" for p in retired]
        return finished(Result("updated", f"updated to v{remote['version']} ({len(names)} files)", remote["version"],
                               names))
    except Exception as ex:          # network, hash, bad manifest, locked or read-only file, ...: keep what we have
        return Result("failed", explain(ex, stage), version)  # verified downloads stay in tmp for the next try


def main(argv=None):
    """python3 updater.py: re-check every installed file now (the recovery when judge.py itself is broken)."""
    def progress(text, done):
        if sys.stdout.isatty():
            print("\r" + text, end="\n" if done else "", flush=True)
        elif done:
            print(text, flush=True)
    print("Checking for a new version (and every installed file) ...", flush=True)
    r = check(force=True, repair=True, progress=progress)
    print(r.message)
    for name in r.files[:20]:
        print("  " + name)
    if len(r.files) > 20:
        print(f"  ... {len(r.files) - 20} more")
    return 0 if r.status in ("updated", "current") else 1


if __name__ == "__main__":
    sys.exit(main())
