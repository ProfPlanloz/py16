#!/usr/bin/env python3
"""Export and smoke-test the code examples from the PY16 wiki.

Every full example in the wiki has a marker line directly above its code block:

    Datei: [examples/wiki/pong.py](https://github.com/.../examples/wiki/pong.py)
    File: [examples/wiki/pong.py](...)

Commands
--------
  export WIKI_DIR OUT_DIR        write all marked examples to OUT_DIR
  check  WIKI_DIR OUT_DIR        fail if OUT_DIR differs from the wiki
  smoke  PATH [PATH ...]         run games headless and fail on errors

`smoke` starts each game with the real engine and no window
(SDL_VIDEODRIVER=dummy), presses random keys and runs it for --frames frames.
It fails if init/update/draw raise an exception or if draw is never called
(for example because the console switched to the BIOS). Files without a
py16.run(...) call (plugins, tools, tests) are skipped.

Examples
--------
  python tools/wiki_examples.py export ../py16.wiki examples/wiki
  python tools/wiki_examples.py check  ../py16.wiki examples/wiki
  python tools/wiki_examples.py smoke  examples/wiki
  python tools/wiki_examples.py smoke  my_game.py --frames 600 --screenshots shots/
"""
import argparse
import filecmp
import json
import os
import re
import subprocess
import sys
import tempfile

MARKER = re.compile(r"examples/wiki/([\w.-]+\.py)\]\(")
FENCE = re.compile(r"^```python\n(.*?)^```", re.S | re.M)
RUN_CALL = re.compile(r"\b(?:py16|p)\.run\(")


# ---------------------------------------------------------------- export
def collect(wiki_dir):
    """Return {filename: {lang: (page, code)}} for all marked code blocks."""
    found = {}
    for name in sorted(os.listdir(wiki_dir)):
        if not name.endswith(".md") or name[:3] not in ("DE-", "EN-"):
            continue
        lang = name[:2]
        text = open(os.path.join(wiki_dir, name), encoding="utf-8").read()
        for m in FENCE.finditer(text):
            before = text[:m.start()].rstrip("\n").rsplit("\n", 1)[-1]
            mk = MARKER.search(before)
            if not mk:
                continue
            fname = mk.group(1)
            if lang in found.setdefault(fname, {}):
                raise SystemExit(f"{name}: {fname} is marked twice in {lang}")
            found[fname][lang] = (name, m.group(1))
    return found


def export(wiki_dir, out_dir):
    found = collect(wiki_dir)
    problems = []
    os.makedirs(out_dir, exist_ok=True)
    for fname, langs in sorted(found.items()):
        if set(langs) != {"DE", "EN"}:
            problems.append(f"{fname}: only in {', '.join(langs)}")
        codes = {code for _, code in langs.values()}
        if len(codes) > 1:
            pages = ", ".join(p for p, _ in langs.values())
            problems.append(f"{fname}: code differs between {pages}")
        page, code = langs.get("EN", langs.get("DE"))
        with open(os.path.join(out_dir, fname), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(code)
    return sorted(found), problems


def cmd_export(args):
    names, problems = export(args.wiki_dir, args.out_dir)
    print(f"exported {len(names)} files to {args.out_dir}")
    for p in problems:
        print("WARNING:", p)
    return 1 if problems else 0


def cmd_check(args):
    with tempfile.TemporaryDirectory() as tmp:
        names, problems = export(args.wiki_dir, tmp)
        for name in names:
            mine = os.path.join(args.out_dir, name)
            if not os.path.exists(mine):
                problems.append(f"{name}: missing in {args.out_dir}")
            elif not filecmp.cmp(mine, os.path.join(tmp, name), shallow=False):
                problems.append(f"{name}: differs from the wiki")
        extra = sorted(n for n in os.listdir(args.out_dir)
                       if n.endswith(".py") and n not in names)
        problems += [f"{n}: not in the wiki" for n in extra]
    for p in problems:
        print("ERROR:", p)
    if problems:
        print(f"to update: python tools/wiki_examples.py export {args.wiki_dir} {args.out_dir}")
        return 1
    print(f"{len(names)} files match the wiki")
    return 0


# ----------------------------------------------------------------- smoke
def _child(example, out, frames, shot):
    """Runs inside a fresh interpreter: one example, real engine, no window."""
    import random
    import runpy
    import traceback

    import pygame
    import py16
    from py16 import core, state

    res = {"init": False, "update": 0, "draw": 0, "errors": [], "run_called": False}

    def dump():
        with open(out, "w") as fh:
            json.dump(res, fh)

    keys = [pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
            pygame.K_z, pygame.K_x, pygame.K_a, pygame.K_s, pygame.K_w,
            pygame.K_d, pygame.K_q, pygame.K_e, pygame.K_SPACE,
            pygame.K_RETURN, pygame.K_LSHIFT]
    rng = random.Random(16)

    def record(where):
        msg = traceback.format_exc().strip().splitlines()[-1]
        if not any(e["msg"] == msg for e in res["errors"]):
            res["errors"].append({"where": where, "msg": msg, "frame": res["draw"],
                                  "trace": traceback.format_exc()[-2000:]})
        dump()

    real_run = core.run

    def run(update_func=None, draw_func=None, init_func=None):
        res["run_called"] = True

        def w_init():
            res["init"] = True
            try:
                return init_func()
            except Exception:
                record("init")
                raise

        def w_update():
            res["update"] += 1
            if res["update"] % 10 == 1:       # hold a new random key set
                for k in keys:
                    state.keys[k] = rng.random() < 0.3
            try:
                return update_func()
            except Exception:
                record("update")
                raise

        def w_draw():
            res["draw"] += 1
            try:
                return draw_func()
            except Exception:
                record("draw")
                raise
            finally:
                if res["draw"] >= frames:
                    if shot and state.screen is not None:
                        pygame.image.save(state.screen, shot)
                    pygame.event.post(pygame.event.Event(pygame.QUIT))

        pygame.init()
        # safety net: quit even if our draw is never called (BIOS fallback)
        pygame.time.set_timer(pygame.QUIT, max(5000, frames * 40), 1)
        return real_run(w_update if update_func else None,
                        w_draw if draw_func else None,
                        w_init if init_func else None)

    py16.run = run
    core.run = run
    dump()
    try:
        runpy.run_path(example, run_name="__main__")
    except SystemExit:
        pass
    except Exception:
        record("module")
    dump()


def smoke_one(path, frames, timeout, shot_dir):
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "result.json")
        shot = ""
        if shot_dir:
            shot = os.path.abspath(os.path.join(
                shot_dir, os.path.splitext(os.path.basename(path))[0] + ".png"))
        env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                   HOME=tmp, USERPROFILE=tmp, PYGAME_HIDE_SUPPORT_PROMPT="1")
        cmd = [sys.executable, os.path.abspath(__file__), "_child",
               os.path.abspath(path), out, str(frames), shot]
        try:
            proc = subprocess.run(cmd, cwd=tmp, env=env, timeout=timeout,
                                  capture_output=True, text=True)
            tail = (proc.stderr or "")[-1500:]
        except subprocess.TimeoutExpired:
            return "FAIL", f"timeout after {timeout}s", ""
        if not os.path.exists(out):
            return "FAIL", "no result (crashed before start)", tail
        res = json.load(open(out))
    if res["errors"]:
        e = res["errors"][0]
        return "FAIL", f"{e['where']} @ frame {e['frame']}: {e['msg']}", e["trace"]
    if not res["run_called"]:
        return "FAIL", "py16.run() was never called", tail
    if res["draw"] == 0:
        return "FAIL", "draw() never called - console went to the BIOS? (pass update and draw to run)", tail
    if res["draw"] < frames:
        return "FAIL", f"stopped after {res['draw']} of {frames} frames", tail
    return "OK", f"{res['draw']} frames", ""


def runnable(path):
    try:
        code = open(path, encoding="utf-8").read()
    except OSError:
        return False
    return bool(RUN_CALL.search(code))


def cmd_smoke(args):
    files = []
    for p in args.paths:
        if os.path.isdir(p):
            files += [os.path.join(p, n) for n in sorted(os.listdir(p)) if n.endswith(".py")]
        else:
            files.append(p)
    if args.screenshots:
        os.makedirs(args.screenshots, exist_ok=True)
    failed = 0
    for f in files:
        name = os.path.basename(f)
        if not runnable(f):
            print(f"SKIP  {name:28s} no py16.run() call (plugin, tool or test)")
            continue
        status, info, detail = smoke_one(f, args.frames, args.timeout, args.screenshots)
        print(f"{status:5s} {name:28s} {info}", flush=True)
        if status != "OK":
            failed += 1
            if args.verbose and detail:
                print("      " + detail.replace("\n", "\n      "))
    print(f"\n{failed} failed" if failed else "\nall examples OK")
    return 1 if failed else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "_child":
        example, out, frames, shot = argv[1], argv[2], int(argv[3]), argv[4]
        _child(example, out, frames, shot)
        return 0
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export", help="write marked wiki examples to a folder")
    e.add_argument("wiki_dir")
    e.add_argument("out_dir")
    e.set_defaults(func=cmd_export)
    c = sub.add_parser("check", help="fail if a folder differs from the wiki")
    c.add_argument("wiki_dir")
    c.add_argument("out_dir")
    c.set_defaults(func=cmd_check)
    s = sub.add_parser("smoke", help="run games headless and fail on errors")
    s.add_argument("paths", nargs="+")
    s.add_argument("--frames", type=int, default=300)
    s.add_argument("--timeout", type=int, default=60, help="seconds per example")
    s.add_argument("--screenshots", metavar="DIR", help="save the last frame as PNG")
    s.add_argument("-v", "--verbose", action="store_true", help="print tracebacks")
    s.set_defaults(func=cmd_smoke)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
