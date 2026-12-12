#!/usr/bin/env python3
"""
Write manifest.json: the version (file VERSION) and the SHA-256 of every file the student package gets inside
Judge/, the managed package files outside Judge/ (the PDFs, Makefile, judge.bat, README.txt, Guide.pdf,
Progress.md, .vscode/: replaced on the students' computers when they change) and the create-only files (the empty
code file of every problem: added only when missing, never replaced).
Judge/updater.py on the students' computers compares this file with what they have.

  python3 tools/build_manifest.py            write manifest.json (run after changing core/, problems/, student/)
  python3 tools/build_manifest.py --check    exit 1 if manifest.json or a bundle is stale (used by CI)

It also writes bundles/<folder>.zip: every shipped file of one set (problems/batch/<folder>/), so the updater
fetches a new set of problems in a few requests. A bundle is rewritten only when its content changes.

The package layout (one folder per problem) is in tools/layout.py.

Format:
  {"version": "7.2",
   "sources": {"problems/": "problems/", "": "core/"},        Judge/ path prefix -> repo folder
   "files": {"judge.py": "<sha256>", "problems/batch/Mock_A01/1/01.in": "<sha256>", ...},
   "managed": {"Mock_A01/Mock_A01.pdf": ["<sha256>", "student/Mock_A01/Mock_A01.pdf"],
               "Mock_A01/3/3_<Title>.pdf": ["<sha256>", "student/Mock_A01/3/3_<Title>.pdf"],
               "Mock_A01/Makefile": ["<sha256>", "student/set_files/Makefile"], ...},
   "create_only": {"Mock_A01/3/A01-3.cpp": ["<sha256>", "student/set_files/template.cpp"], ...},
   "bundles": {"bundles/Mock_A01.zip": {"sha256": "<sha256>", "prefix": "problems/batch/Mock_A01/"}, ...},
   "moves": {"<sha256 of an earlier release's problems.json>": [["Mock_A01/3/A01-3.cpp", "Mock_A02/5/A02-5.cpp"], ...]}}

"moves" (for releases after 7.2, the first one students get): tools/moves/problems_<v>.json is the problems.json of
release <v> (exact bytes; save it there when a later release moves, replaces or re-titles problems). A problem is
the same problem when its English title is the same (RENAMED maps an old title to a new one), so its code file goes
to the problem's new folder; a problem that is no longer in the sets (replaced by a new problem) goes to
<its old set folder>/old/<n>_<Title>.cpp. Judge/updater.py follow_moves() applies them once.
A re-titled problem's old PDF needs no list: the updater retires a managed PDF that the new manifest dropped when
its bytes are still the installed ones.
"""
import hashlib
import json
import re
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout  # noqa: E402
import bot_index  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(REPO, "manifest.json")
SOURCES = {"problems/": "problems/", "": "core/"}
SKIP_NAMES = {"__pycache__", ".DS_Store", "progress.json", "progress.json.tmp", ".update_check"}
SKIP_SUFFIXES = (".pyc",)
BUNDLES = "bundles"
STALE = []                                  # bundles that --check found out of date


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def version():
    with open(os.path.join(REPO, "VERSION"), encoding="utf-8") as f:
        return f.read().strip()


def shipped(dirpath, names):
    """Names in dirpath that go into the package: not the big tests gen.py rebuilds on the student's computer
    (manifest.json of the problem: in_file / out_file false), which judging in the repo may have created."""
    skip = set()
    p = os.path.join(dirpath, "manifest.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            for t in json.load(f)["tests"]:
                if not t["in_file"]:
                    skip.add(t["name"] + ".in")
                if not t["out_file"]:
                    skip.add(t["name"] + ".out")
    return [n for n in names if n not in SKIP_NAMES and n not in skip and not n.endswith(SKIP_SUFFIXES)
            and not n.startswith(".")]


def judge_files():
    """Every file of Judge/ as (Judge-relative path, repo-relative path), both with '/' separators."""
    out = []
    for prefix, repo_dir in SOURCES.items():
        top = os.path.join(REPO, repo_dir)
        for dirpath, dirnames, filenames in os.walk(top):
            dirnames[:] = sorted(shipped(dirpath, dirnames))
            for name in sorted(shipped(dirpath, filenames)):
                rel = os.path.relpath(os.path.join(dirpath, name), top).replace(os.sep, "/")
                out.append((prefix + rel, repo_dir + rel))
    return sorted(out)


def load_sets():
    with open(os.path.join(REPO, "problems", "batch", "sets.json"), encoding="utf-8") as f:
        return json.load(f)


def load_problems():
    with open(os.path.join(REPO, "problems", "batch", "problems.json"), encoding="utf-8") as f:
        return json.load(f)


def set_files():
    """Create-only files (the empty code file of every problem) as (package path, repo-relative source path)."""
    return [(layout.code_path(s, i), "student/set_files/template.cpp")
            for s in load_sets() for i in range(1, len(s["problems"]) + 1)]


def problem_pdfs():
    """Every problem's own PDF as (package path, repo-relative source path); it must exist in student/."""
    meta = load_problems()
    out = []
    for s in load_sets():
        for i, pid in enumerate(s["problems"], 1):
            rel = layout.pdf_path(s, i, layout.file_title(meta[str(pid)]))
            if not os.path.exists(os.path.join(REPO, "student", *rel.split("/"))):
                raise SystemExit(f"missing student/{rel}: run C2_MOCK_SRC build.py all (it writes the problem PDFs)")
            out.append((rel, "student/" + rel))
    return out


def managed_files():
    """Managed package files outside Judge/ as (package path, repo-relative source path). A problem folder holds
    exactly its code file and its PDF: Makefile and judge.bat are in the set folders only."""
    out = []
    for name in ("README.txt", "Guide.pdf", "Progress.md", ".vscode/tasks.json", ".vscode/settings.json"):
        if os.path.exists(os.path.join(REPO, "student", *name.split("/"))):
            out.append((name, "student/" + name))
    for s in load_sets():
        d = layout.set_dir(s)
        n = len(s["problems"])
        out.append((f"{d}/Makefile", "student/set_files/Makefile" + ("" if n == 6 else f"_{n}")))
        out.append((f"{d}/judge.bat", "student/set_files/judge.bat"))
        if os.path.exists(os.path.join(REPO, "student", d, f"{d}.pdf")):
            out.append((f"{d}/{d}.pdf", f"student/{d}/{d}.pdf"))
    return out + problem_pdfs()


def with_hashes(pairs):
    return {rel: [sha256_file(os.path.join(REPO, src)), src] for rel, src in pairs}


def zip_members(path):
    """{member name: sha256} of a zip, or None when it is missing or broken."""
    try:
        with zipfile.ZipFile(path) as z:
            return {i.filename: hashlib.sha256(z.read(i)).hexdigest() for i in z.infolist()}
    except (OSError, zipfile.BadZipFile):
        return None


def write_zip(path, members):
    """Deterministic zip of (Judge/ path, repo path) pairs: fixed dates and modes, sorted names."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel, src in sorted(members):
            info = zipfile.ZipInfo(rel, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(os.path.join(REPO, src), "rb") as f:
                z.writestr(info, f.read())
    os.replace(tmp, path)


def bundles(pairs, files, write):
    """One bundle per problem folder problems/batch/<folder>/, rewritten only when its content changed."""
    groups = {}
    for rel, src in pairs:
        parts = rel.split("/")
        if len(parts) >= 4 and parts[0] == "problems" and parts[1] == "batch":
            groups.setdefault(parts[2], []).append((rel, src))
    out = {}
    for folder, members in sorted(groups.items()):
        name = f"{BUNDLES}/{folder}.zip"
        path = os.path.join(REPO, BUNDLES, folder + ".zip")
        if zip_members(path) != {rel: files[rel] for rel, _ in members}:
            if not write:
                STALE.append(name)
                continue
            write_zip(path, members)
        out[name] = {"sha256": sha256_file(path), "prefix": f"problems/batch/{folder}/"}
    return out


MOVES = os.path.join(REPO, "tools", "moves")
RENAMED = {                         # old English title -> new title, if a problem is renamed between releases
    # 7.3 story pass (C2_MOCK_SRC plans/STORY_ALL.md): technique words out of titles, chuuni titles in Track B
    'Two Stacks of Boxes': 'Two Piles of Textbooks',                         # A2/4 (round 2: was 'Two Piles by the Conveyor')
    'Every Window Has Variety': 'Mixed-Flavour Snack Packs',                  # A6/3 (round 2: was 'Variety in Every Snack Pack')
    "One Card to Fix": "The Magician's Number Cards",                           # B2/5 (7.3 'Sealed Combo of the Handmade Deck')
    "Ice Rink With Brakes": "Queen of the Rink, Brakes Sold Separately",        # B3/2
    "Fireballs and Demons": "The Barrel Fire Contest",                          # B4/6 (7.3 'Fireball Sage of Nine Thousand Deaths')
    "Nonogram Count": "The AI Swore There Was Only One Answer",                 # B5/1
    "Vanishing Card Pairs": "Seal of the Twin Cards",                           # B6/5
    "Camp Tents": "The Unchosen of the Campsite",                               # B7/5
    "Zone Passes": "The Cursed Tickets of the Theme Park",                      # B8/4
    # C2 review round 2 (2026-11-30, REVIEW_ROUND2_APPLY.md): new stories and titles
    'Ramping Up Production': 'Yarn Keychains',    # A01/2
    'Tunnels of the Gem Mine': 'The Gem Mine Campaign',    # A01/3
    'Free Tasting Stalls': 'Free Tasting Booths',    # A01/4
    'Delivery Robot With a Battery': 'Please Take This',    # A01/5
    'Review Rounds': 'Voting on Lunch Spots',    # A01/6
    'Rescheduling the Take-offs': 'The Flight Home',    # A02/3
    'Two Piles by the Conveyor': 'Two Piles of Textbooks',    # A02/4
    'Skateboarding on the Hillside': 'Skateboarding Live',    # A02/5
    'Reassigning Shifts': 'Who Chipped the Sword?',    # A03/1
    'Balloon Pumps': 'The Valentine Balloon Booth',    # A03/2
    'Spare Drone Batteries': 'Power Banks at the DnD Table',    # A03/3
    'Ruler With Few Marks': 'Minimal Rulers',    # A03/4
    'Diamond Sprinklers': 'Watered by at Least T Sprinklers',    # A03/5 (7.5 'The Wettest Spot in Line'; 7.8 A14/4)
    'Dishes That Cool Down': 'The Cooking Exam',    # A03/6
    'Free Stalls Around the Market': 'Side-by-Side Stalls',    # A04/2
    'Placing the Health Stations': 'The Mini-Marathon First-Aid Point',    # A04/3
    'Three Heirs': 'Splitting the Prize',    # A04/4
    'Colourful Districts': 'The Door One Shade Off',    # A04/5
    'The Last Seats': 'The Shuttle After the Concert',    # A04/6
    'Blown Into the Traps': "The Dark Lord's Wind Spell",    # A05/1
    'Compressed Strings': 'The File Nobody Edited',    # A05/2
    'Repeated Chant': 'How Many Times?',    # A05/3
    'Switching Boat Companies': 'Boat Hopping to the Floating Market',    # A05/4
    'Not Too Big a Team': 'Bubble Tea for Teammates',    # A05/5
    'Repair Convoys': 'Whose Road Gets Fixed First',    # A05/6
    'The Floor-Mopping Robot': 'The Mopping Slime',    # A06/1
    'Allergy-Free Menu': 'Steak, No Veggies',    # A06/2
    'Variety in Every Snack Pack': 'Mixed-Flavour Snack Packs',    # A06/3
    'Keyword Highlighter': "Pet's Summary Sheets",    # A06/4
    'Fighting Through to the Boss': 'Healing Just One',    # A06/5
    'Festival Shows': 'The Band at the New Year Fair',    # A06/6
    'The Marble Prize Board': 'The Prophecy Cups',    # A07/1
    'Robot Stop Log': 'Candy by the DM Screen',    # A07/2
    'A Team for Three Subjects': 'Passing Answers Along',    # A07/3
    'Signal Towers': 'Wi-Fi by the Staff Room',    # A07/4
    'Robot With Few Turns': 'That Glass of Pink Milk',    # A07/5
    'The Apprentice Mechanic': "The Dark Lord's Apprenticeship",    # A08/1
    'Pipe Cutting Shop': 'The Shoe Rack Outside Class',    # A08/2
    'Discount Coupons': 'A Birthday Gift for Pet',    # A08/3
    'One Extra Cable Car': 'The Extra Songthaew',    # A08/4
    'The Four-Station Rally': 'The Bug Hunt Rally',    # A08/5
    'One-Way Bike Lanes': 'The Weekend Ride',    # A08/6
    'On the Edge': "The Goddess's Game",    # A09/1
    'Parking Lot Logs': "The Guard's Logbook",    # A09/2
    'Wages and Homework': 'Part-Time at the Bubble Tea Shop',    # A09/3
    'Robots Into Order': 'Line Up Before the Anthem',    # A09/4
    'The Shelf Beside the Kiln': "Cups for Teachers' Day",    # A09/6
    'Course Plan': "The Dark Lord's Skill Tree",    # A10/1
    'Keyboard Slips': 'A Message for Nat',    # A10/2
    'Mountain Descent With One Long Jump': 'The Mountain Descent Campaign',    # A10/3
    'Every K-th Day Free': 'The Pool Pass',    # A10/4
    'Drawing From the Pile': 'Cards in a Free Period',    # A10/5
    'Cards There and Back': 'The Signed Card',    # A10/6
    'Village Land Claims': 'Drawing Borders After the Truce',    # A11/1
    'Seedlings From Three Nurseries': 'The Herb Garden Before Graduation',    # A11/2
    'Choosing Committees': 'The Class Committee',    # A11/3
    'Fixing a Message': 'Asking About the Second Concert',    # A11/4
    'Spreadsheet With Loops': "The Blue Team's Budget",    # A11/5
    'Lanterns Along the Canal': 'The Brightest Lantern',    # A11/6
    'Lucky Wheels': 'The Last Wheel',    # A12/1
    'Mango or Longan': "Kee's Family Orchard",    # A12/2
    'Sports Day Photo Line': 'The Last Sports Day Photo',    # A12/3
    'Walks of Exact Length': 'One Last Walk Around School',    # A12/4
    'Cutting the Pearl Necklace': 'Pearl Bracelets Before the Farewell',    # A12/5
    'Print Shop': 'The Print Shop Rush',    # A12/6 (7.5 'The Friendship Books'; 7.8 A12/3)
    # round 3 (2026-12-03, review/round3): Track B has no school setting, no game world, no robots
    'Two Trips of the School Van': 'Two Trips of the Senior Centre Van',              # B01/4
    'Sealed Combo of the Handmade Deck': "The Magician's Number Cards",              # B02/5
    'Splitting the Kingdom': 'Bird Flu Roadblocks',                                  # B03/4
    'Fireball Sage of Nine Thousand Deaths': 'The Barrel Fire Contest',              # B04/6
    'Sports Day Colours': 'Red or Blue',                                             # B08/1
    'Tea-Picking Robots': 'Tea Pickers',                                             # B08/2
    # 7.8.0 MOCK_A_FIX (C2_MOCK_SRC plans/MOCK_A_FIX.md): same problems, new titles
    'The Wettest Spot in Line': 'Watered by at Least T Sprinklers',    # id 69, A14/5 -> A14/4
    'The Friendship Books': 'The Print Shop Rush',    # id 4, A12/6 -> A12/3
}


def moves(now=None, folder=MOVES):
    """{sha256 of an earlier problems.json: [[from, to], ...]} for every file in tools/moves/ (code file paths)."""
    if now is None:
        now = load_problems()
    here = {e["en"]: layout.entry_code_path(e) for e in now.values()}
    out = {}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        path = os.path.join(folder, name)
        with open(path, encoding="utf-8") as f:
            old = json.load(f)
        pairs = []
        for e in sorted(old.values(), key=lambda e: e["dir"]):
            src, title = layout.entry_code_path(e), RENAMED.get(e["en"], e["en"])
            n = int(e["dir"].split("/")[1])
            if title in here:
                if here[title] != src:
                    pairs.append([src, here[title]])
            else:                                   # replaced by a new problem: park it in its set's old/
                pairs.append([src, f"{e['dir'].split('/')[0]}/old/{layout.old_name(n, e['en'])}"])
        out[sha256_file(path)] = pairs
    return out


def build(write=True):
    pairs = judge_files()
    files = {rel: sha256_file(os.path.join(REPO, src)) for rel, src in pairs}
    return {"version": version(), "sources": SOURCES, "files": files, "managed": with_hashes(managed_files()),
            "create_only": with_hashes(set_files()), "bundles": bundles(pairs, files, write), "moves": moves()}


def installed(manifest):
    """The part of a manifest that the updater installs (and writes as Judge/manifest.json): all of it."""
    return manifest


def dumps(manifest):
    return json.dumps(manifest, indent=0, sort_keys=True) + "\n"


def main():
    check = "--check" in sys.argv[1:]
    manifest = build(write=not check)
    text = dumps(manifest)
    if check:
        if STALE:
            print("bundles are stale (" + ", ".join(STALE[:3]) + "): run  python3 tools/build_manifest.py  and commit.")
            return 1
        try:
            with open(MANIFEST, encoding="utf-8") as f:
                current = f.read()
        except OSError:
            current = ""
        if current != text:
            print("manifest.json is stale: run  python3 tools/build_manifest.py  and commit it.")
            return 1
        full = installed(manifest)
        print(f"manifest.json is up to date (v{full['version']}, {len(full['files'])} files).")
        if bot_index.stale():                   # the bot's problem list (bot_index.json, not in the manifest)
            print("bot_index.json is stale: run  python3 tools/build_manifest.py  and commit it.")
            return 1
        return 0
    with open(MANIFEST, "w", encoding="utf-8") as f:
        f.write(text)
    full = installed(manifest)
    print(f"Wrote manifest.json: v{full['version']}, {len(full['files'])} files in Judge/, "
          f"{len(full['managed'])} managed and {len(full['create_only'])} create-only package files, "
          f"{len(full['bundles'])} bundles, moves from {len(full['moves'])} earlier releases.")
    bot_index.write()                           # the bot's problem list, with this VERSION (tools/bot_index.py)
    print("bot_index.json: up to date for v" + full["version"] + ".")
    print("Bot: problem list updates by itself; run `npm run after-release` in C2_BOT for statement pictures.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
