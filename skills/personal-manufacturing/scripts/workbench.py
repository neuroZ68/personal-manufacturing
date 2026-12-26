#!/usr/bin/env python3
"""A live 3D workbench in the browser: the person watches a design grow, drags its sizes, clicks a face to say what they want.

    workbench.py open DIR                     start it and open the page (makes DIR/design.py if there is none)
    workbench.py build DIR --say "..."        build, tell the person what changed, print sizes, checks and notes
    workbench.py notes DIR [--wait 600]       what the person wrote on the page
    workbench.py reply DIR n1 "Done, 9 mm"    answer a note
    workbench.py look DIR -o view.png         a picture for the agent: four views, or --view, --only, --cut, --explode, --move
    workbench.py ends DIR                     try both ends of every size, unseen by the person, and say what fails
    workbench.py keep DIR                     write the sizes the person dragged into design.py
    workbench.py export DIR [-o OUT] [--printer "A1 mini"]    STL, STEP, plates as 3MF, parts list, offline page
    workbench.py versions DIR | restore DIR 3                 every version of design.py that was built
    workbench.py say DIR "..." | close DIR | printers | guide

Use it wherever the agent's platform has no 3D canvas of its own, such as
Claude 3D Builds. One design is one folder with one Python file, design.py;
`workbench.py guide` prints all that can stand in it: read it before writing one.
Everything runs on this computer. No page, model or note leaves it.

The round
  1. open DIR, and give the person the address it prints.
  2. Write design.py. The page follows every save by itself. Save early and in
     stages: a rough block first, then its features, so there is something to
     see and to steer from the first minute.
  3. build DIR --say "what is new" --next "what comes now". It prints what the
     checks found. Exit status: 0 good, 1 a check failed, 2 it did not build.
  4. notes DIR. A note says which part, which point, which step of the design
     and which line made it, and which sizes stand behind it. Change
     design.py, build, reply. --wait 600 waits for the next one.
  5. ends DIR once the sizes stand: the person will drag every one of them to its end.
  6. export DIR when the person is content.

What the person can do on the page
  turn, cut open, pull apart and measure the model; play its movement
  drag any d.size() and see the model follow, a few times a second
  play the steps that made it, one by one, with what each took away or added
  click a face: what it is, how large, the step behind it, the sizes behind
  that step, and a box to write to the agent
  see overlaps in red, checks, print plates on their own printer's bed
  load it until it breaks and push it about, if the design has d.stress or d.trial
  go back to an earlier version

Sizes the person drags stay on the page (DIR/.bench/sizes.json) until `keep`
writes them into design.py or `--reset` drops them. build reports them.

--limit SECONDS stops a design that does not end (120), and says at which step
it was; saving a changed design.py replaces one that is stuck. --port takes a fixed
port. The page answers this computer only; --host 0.0.0.0 opens it to the
network, for a remote machine whose port you forward, and then whoever has the
address with its key can use it. The server ends by itself after 12 hours
without a visitor.

Needs: pip install gmsh numpy manifold3d (about 130 MB). Text needs fonttools.
"""

import _thread
import argparse
import base64
import hashlib
import json
import os
import queue
import re
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

START = '''"""%s"""
from solids import *


def design(d):
    d.title("%s")
    long = d.size("length", 60, 30, 120, 1, "Length")
    body = box(long, 40, 20).round(4, "|z")
    d.part("Body", body, "#2F6F62")
'''
PHASES = ("checks", "faces", "printing", "stages")
WATCHED = (".py", ".step", ".stp", ".stl", ".brep", ".json", ".svg", ".ttf", ".otf")
IDLE = 12 * 3600


class BenchError(Exception):
    pass


def bench(folder, *more):
    return os.path.join(folder, ".bench", *more)


def write(path, data):
    """Whole or not at all."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.%d.tmp" % (path, os.getpid(), threading.get_ident())
    with open(tmp, "wb") as fh:
        fh.write(data if isinstance(data, bytes) else json.dumps(data, separators=(",", ":")).encode("utf-8"))
    os.replace(tmp, path)


def read(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def digest(path):
    try:
        with open(path, "rb") as fh:
            return hashlib.blake2b(fh.read(), digest_size=8).hexdigest()
    except OSError:
        return None


# ---- making things: the same code in the warm worker and in a command without a server

class Maker(object):
    def __init__(self, folder):
        self.folder, self.build = folder, None

    def do(self, req):
        import bench_build
        what = req["do"]
        if what == "run":
            bed = (req["bed"]["size"], req["bed"]["name"]) if req.get("bed") else None
            b = bench_build.Build(self.folder, req.get("values"), bed)
            if req.get("file"):
                b.file, b.beside = req["file"], req["file"][:-3]
            state = b.run()
            if state["ok"]:
                self.build = b
                self._meshes()
            return {"state": state}
        if self.build is None:
            return {"error": "there is no design built yet"}
        b = self.build
        if what in PHASES:
            patch = b.printing(bool(req.get("by_colour"))) if what == "printing" else getattr(b, what)()
            self._meshes()
            return {"patch": patch}
        if what == "bed":
            b.bed, b.bed_name = req["bed"]["size"], req["bed"]["name"]
            b.state["bed"] = {"size": b.bed[:3], "name": b.bed_name}
            return {"patch": dict(b.printing(bool(req.get("by_colour"))), bed=b.state["bed"])}
        if what == "trial":
            return {"html": b.trial_page(req.get("result"))}
        if what == "held":                                     # the scene to run, as a file, because the running is somebody else's work
            built = b.trial_built() if b.state["has_trial"] else None
            if built is None:
                return {}
            data = json.dumps(built, separators=(",", ":")).encode("utf-8")
            write(bench(self.folder, "trial.json"), data)
            return {"mark": hashlib.blake2b(data, digest_size=8).hexdigest()}
        if what == "export":
            made = b.export(req["out"], bool(req.get("by_colour")))
            page = os.path.join(req["out"], "design.html")
            write(page, self.page(req.get("log") or [], req.get("result")).encode("utf-8"))
            return {"files": [[f, w] for f, w in made] + [[page, "the page as one file: opens anywhere, without this program"]]}
        if what == "look":
            return {"files": look(b, req)}
        raise BenchError("unknown request %r" % what)

    def _meshes(self):
        """Hand new shapes over as files; the page asks for them by name."""
        import bench_build
        for key, mesh in self.build.meshes.items():
            path = bench(self.folder, "mesh", key + ".bin")
            if not os.path.exists(path):
                write(path, bench_build.pack(mesh))

    def page(self, log, result=None):
        """The page with everything in it."""
        import bench_build
        b = self.build
        for name in PHASES:
            getattr(b, name)()
        try:
            trial = b.trial_page(result)
        except Exception as ex:                                # the page is worth having without it
            trial = "<p>%s</p>" % ex
        meshes = dict((k, base64.b64encode(zlib.compress(bench_build.pack(m), 6)).decode("ascii")) for k, m in b.meshes.items())
        return page_text({"offline": True, "state": dict(b.state, checks=[c for c in b.state["checks"] if not c.get("trial")] + (trial_rows(result) if result else [])), "log": [e for e in log if e.get("who") != "person"], "meshes": meshes, "trial": trial})


def page_text(boot):
    with open(os.path.join(HERE, "..", "assets", "workbench.html"), encoding="utf-8") as fh:
        page = fh.read()
    safe = json.dumps(boot, separators=(",", ":")).replace("<", "\\u003c")
    head, tail = page.split("__BOOT__")
    title = str((boot.get("state") or {}).get("title") or "Workbench").replace("&", "&amp;").replace("<", "&lt;")
    return head.replace("__TITLE__", title) + safe + tail


def moved(b, want):
    """Where the parts are at a place of the movement: "0.5" of all of it, or "Open the lid:0.5" of one."""
    moves = b.state.get("moves")
    if not moves:
        raise BenchError("--move: this design has no d.move")
    name, _, at = str(want).rpartition(":")
    labels = [s["label"] for s in moves["segments"]]
    try:
        at = float(at)
    except ValueError:
        name, at = str(want), 1.0
    steps = list(range(len(moves["at"])))
    if name:
        n = next((k for k, t in enumerate(labels, 1) if name.lower() in (t.lower(), str(k))), None) or next((k for k, t in enumerate(labels, 1) if name.lower() in t.lower()), None)
        if n is None:
            raise BenchError("--move: no movement is called %r (there is: %s)" % (name, ", ".join(labels)))
        steps = [k for k in steps if moves["at"][k] == n]
        steps = [max(steps[0] - 1, 0)] + steps
    if not 0 <= at <= 1:
        raise BenchError("--move goes from 0 to 1")
    k = steps[int(round(at * (len(steps) - 1)))]
    return dict((n, t[k]) for n, t in moves["tracks"].items())


def look(b, req):
    """Pictures of the model for whoever has no browser at hand."""
    import model_picture
    import numpy as np
    only = [n.lower() for n in req.get("only") or []]
    meshes, colours, track = [], [], moved(b, req["move"]) if req.get("move") is not None else None
    for p in b.d._parts:
        if only and not any(n in p["name"].lower() for n in only) or p["context"] and not req.get("context") and not only:
            continue
        points, tris = np.asarray(p["mesh"]["points"], dtype=float), np.asarray(p["mesh"]["triangles"], dtype=int)
        if req.get("cut") and not b._broken(p):
            axis, at = req["cut"]
            lo, hi = min(q["lo"][axis] for q in b.d._parts), max(q["hi"][axis] for q in b.d._parts)
            n = [0.0, 0.0, 0.0]
            n[axis] = (-1.0 if axis != 1 else 1.0) * (-1.0 if req.get("other") else 1.0)       # take away the half that faces the camera
            where = lo + (hi - lo) * at
            half = b._manifold(p).trim_by_plane(n, where * n[axis])
            if half.is_empty():
                continue
            m = half.to_mesh()
            points, tris = np.asarray(m.vert_properties)[:, :3].astype(float), np.asarray(m.tri_verts).astype(int)
        if track and p["name"] in track:
            m = np.array(track[p["name"]], dtype=float).reshape(3, 4)
            points = points @ m[:, :3].T + m[:, 3]
        points = points + np.array(p["out"]["explode"], dtype=float) * float(req.get("explode") or 0)
        meshes.append(model_picture.Mesh(p["name"], "bench", [tuple(v) for v in points.tolist()], [tuple(t) for t in tris.tolist()]))
        colours.append(model_picture.parse_hex(p["color"].lstrip("#"), "color"))
    if not meshes:
        raise BenchError("nothing to show: the parts are called %s" % ", ".join(p["name"] for p in b.d._parts))
    w, h = req.get("size") or [1200, 900]
    views = [req["view"]] if req.get("view") else ["iso", "front", "right", "top"]
    ground = model_picture.parse_hex(model_picture.DEFAULT_BACKGROUND, "background")
    if len(views) == 1:
        pixels, channels, _ = model_picture.render(meshes, size=(w, h), view=views[0], colours=colours, background=ground, large=True)
    else:
        w, h = w // 2, h // 2
        sheet, channels = np.zeros((2 * h, 2 * w, 3), dtype=np.uint8), 3
        for n, v in enumerate(views):
            tile, _, _ = model_picture.render(meshes, size=(w, h), view=v, colours=colours, background=ground)
            y, x = n // 2 * h, n % 2 * w
            sheet[y:y + h, x:x + w] = np.frombuffer(bytes(tile), dtype=np.uint8).reshape(h, w, 3)
            sheet[y, x:x + w] = sheet[y:y + h, x] = 200
        pixels, w, h = sheet.tobytes(), 2 * w, 2 * h
    model_picture.write_png(req["out"], w, h, pixels, channels)
    return [[req["out"], "%s of %s" % (" | ".join(views) if len(views) == 1 else "from the front right and above, front, right and top", ", ".join(m.name for m in meshes))]]


def follow(folder):
    """Keep the step that is being made in a small file, for the message when it never ends."""
    import solids
    os.makedirs(bench(folder), exist_ok=True)
    fh = open(bench(folder, "step.txt"), "wb", buffering=0)

    def about(label, line):
        text = "%s%s" % (label, " (design.py line %s)" % line if line else "")
        fh.seek(0)
        fh.write(text.encode("utf-8")[:400].ljust(400))
    solids.K.about = about


def last_step(folder):
    try:
        with open(bench(folder, "step.txt"), "rb") as fh:
            return fh.read().decode("utf-8", "replace").strip()
    except OSError:
        return ""


def worker(folder):
    """The warm process: one request a line in, one answer a line out. Checks leave off when they are told that something newer waits."""
    out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)                                              # whatever a design or the kernel prints must not mix with the answers
    signal.signal(signal.SIGINT, signal.default_int_handler)   # it can be switched off in a process started in the background
    maker = Maker(folder)
    follow(folder)
    todo, lock, at = queue.Queue(), threading.Lock(), [None]

    def listen():
        for line in sys.stdin:
            req = json.loads(line)
            if req["do"] != "leave":
                todo.put(req)
                continue
            with lock:
                if at[0] == req["id"]:
                    _thread.interrupt_main()
        todo.put(None)
    threading.Thread(target=listen, daemon=True).start()
    while True:
        req = todo.get()
        if req is None:
            return 0
        try:
            with lock:
                at[0] = req.get("id") if req["do"] in PHASES else None
            try:
                answer = maker.do(req)
            except Exception as ex:
                answer = {"error": "%s%s" % ("" if type(ex).__name__ in ("ShapeError", "DesignError", "TryError", "BenchError") else type(ex).__name__ + ": ", ex)}
            with lock:
                at[0] = None
            time.sleep(0)                                      # a call to leave that came at the last moment arrives here
        except KeyboardInterrupt:
            at[0], answer = None, {"left": True}
        out.write(json.dumps(dict(answer, id=req.get("id"))) + "\n")
        out.flush()


def tried(folder, given_up=lambda: False, limit=300):
    """Run the physics tests and the stress estimate in a process of their own. None when there is no JavaScript engine or it was given up."""
    away = {} if os.name == "nt" else {"start_new_session": True}
    with open(bench(folder, "worker.log"), "ab") as log:
        proc = subprocess.Popen([sys.executable, os.path.abspath(__file__), "_try", folder], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log, **away)
    end = time.time() + limit
    while proc.poll() is None:
        if given_up() or time.time() > end:
            try:
                os.killpg(proc.pid, 9) if os.name != "nt" else proc.kill()
            except OSError:
                pass
            proc.wait()
            return None
        time.sleep(0.03)
    return read(bench(folder, "tried.json")) if proc.returncode == 0 else None


def broken_trial(text):
    return [{"label": "Try it does not run", "ok": False, "value": text, "want": "", "why": "", "auto": True, "trial": True}]


class Hand(object):
    """The worker as the server sees it. When it dies or hangs, a new one takes its place."""

    def __init__(self, folder, limit):
        self.folder, self.limit, self.proc, self.lock, self.n = folder, limit, None, threading.Lock(), 0
        self.began, self.dropped = None, False
        self.pen, self.phase = threading.Lock(), None          # phase: the number of the request while it is at checks

    def leave(self):
        """Have it leave off the checks it is at, because a newer size has come. What it has drawn stays warm."""
        with self.pen:
            if self.phase is not None:
                try:
                    self.proc.stdin.write((json.dumps({"do": "leave", "id": self.phase}) + "\n").encode("utf-8"))
                    self.proc.stdin.flush()
                except (OSError, ValueError):
                    pass                                       # it has just ended; whoever waits for its answer sees that

    def drop(self):
        """Give up what it is at, because something newer has come."""
        if self.began is not None and self.proc is not None:
            self.dropped = True
            self.proc.kill()

    def ask(self, req):
        with self.lock:
            if self.proc is None or self.proc.poll() is not None:
                log = open(bench(self.folder, "worker.log"), "ab")
                self.proc = subprocess.Popen([sys.executable, os.path.abspath(__file__), "_work", self.folder], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
                log.close()
            self.n += 1
            self.began, self.dropped = time.time(), False
            late = []
            clock = threading.Timer(self.limit, lambda p=self.proc: (late.append(1), p.kill()))
            clock.start()
            try:
                with self.pen:
                    self.proc.stdin.write((json.dumps(dict(req, id=self.n)) + "\n").encode("utf-8"))
                    self.proc.stdin.flush()
                    self.phase = self.n if req["do"] in PHASES else None
                line = self.proc.stdout.readline()
            except OSError:
                line = b""
            finally:
                clock.cancel()
                with self.pen:
                    self.phase = None
                self.began = None
            if line:
                return json.loads(line.decode("utf-8"))
            self.end()
            at = last_step(self.folder)
            at = " It was at: %s." % at if at else ""
            if self.dropped:
                return {"error": "replaced by a newer design before it was done.%s" % at, "died": True}
            if late:
                return {"error": "it took longer than %d s and was stopped.%s Look for a loop that does not end, try that step in another way, or give more time with --limit"
                                 % (self.limit, at), "died": True}
            return {"error": "the solid kernel gave up on this design.%s Try that step in another way" % at, "died": True}

    def end(self):
        if self.proc is not None:
            try:
                self.proc.kill()
                self.proc.wait(5)
            except (OSError, subprocess.TimeoutExpired):
                pass
            for pipe in (self.proc.stdin, self.proc.stdout):
                try:
                    pipe.close()
                except OSError:
                    pass
            self.proc = None


# ---- the server

class Bench(object):
    def __init__(self, folder, limit):
        self.folder, self.hand = folder, Hand(folder, limit)
        self.token = secrets.token_urlsafe(12)
        self.lock, self.wake = threading.RLock(), threading.Condition()
        self.listeners, self.seen = [], time.time()
        self.log = read(bench(folder, "log.json"), [])
        self.sizes = read(bench(folder, "sizes.json"), {})
        settings = read(bench(folder, "settings.json"), {})
        self.bed, self.by_colour = settings.get("bed"), bool(settings.get("by_colour"))
        self.state = {"ok": False, "parts": [], "sizes": [], "steps": [], "checks": [], "building": True, "title": os.path.basename(folder)}
        self.want, self.done, self.peek, self.stop = 1, 0, None, False
        self.trial = (None, None)                              # the scene that was tried last, and what came of it
        self.good = None                                       # the newest design.py that built, for when the next one does not
        self.waiting = 0                                       # commands that wait for a whole build
        self.full = 0                                          # the last build whose every phase is finished
        self.versions = read(bench(folder, "versions.json"), [])
        self.marked = self.marks()                             # the files as they were at the last build
        self.at_work = None

    # -- telling the pages
    def send(self, kind, data):
        text = "event: %s\ndata: %s\n\n" % (kind, json.dumps(data, separators=(",", ":")))
        with self.lock:
            for q in list(self.listeners):
                try:
                    q.put_nowait(text)
                except queue.Full:
                    self.listeners.remove(q)

    def write_down(self, entry):
        with self.lock:
            entry = dict(entry, when=round(time.time()))
            last = self.log[-1] if self.log else {}
            if entry["kind"] == "say" and all(last.get(k) == entry.get(k) for k in ("who", "kind", "text", "next")):
                return last                                    # built again with the same words: say it once
            if entry["kind"] == "note":
                entry["id"] = "n%d" % (1 + sum(e["kind"] == "note" for e in self.log))
            self.log.append(entry)
            write(bench(self.folder, "log.json"), self.log)
        self.send("log", entry)
        return entry

    def head(self):
        return {"sizes_given": self.sizes, "bed_given": self.bed, "by_colour": self.by_colour, "versions": self.versions[-60:], "peek": self.peek}

    # -- building
    def ask(self, values=None, wait=False, full=True):
        """Put a build in line. With wait, return when it and all its checks are done."""
        with self.wake:
            if values is not None:
                self.sizes = values
                write(bench(self.folder, "sizes.json"), values)
            self.marked = self.marks()
            self.want += 1
            mine = self.want
            if self.hand.began and time.time() - self.hand.began > 6 and self.at_work != self.marked:
                self.hand.drop()                               # what it has been at for so long is out of date
            else:
                self.hand.leave()
            self.waiting += bool(wait)
            self.wake.notify_all()
            while wait and (self.full if full else self.done) < mine and not self.stop:
                self.wake.wait(1.0)
            self.waiting -= bool(wait)
        return self.state

    def maker(self):
        while not self.stop:
            with self.wake:
                while self.want == self.done and not self.stop:
                    self.wake.wait(5.0)
                mine = self.want
            if self.stop:
                return
            self.send("building", {"n": mine})
            self.at_work = self.marks()
            peek = self.peek
            req = {"do": "run", "values": {} if peek else self.sizes, "bed": self.bed}
            if peek:
                req["file"] = bench(self.folder, "versions", "%d.py" % peek)
            got = self.hand.ask(req)
            if got.get("died") and self.want != mine:
                with self.wake:
                    self.done = mine
                    self.wake.notify_all()
                continue
            state = got.get("state") or dict(self.state, ok=False, error={"text": got.get("error"), "line": None})
            if not state["ok"]:                                # keep showing the last good model beside the message
                last = self.good or self.state
                state = dict(last, ok=False, error=state["error"], sizes=state["sizes"] or last["sizes"], said=state.get("said", ""))
            state["n"], state["building"] = mine, False
            self.state = state
            if state["ok"] and not peek:
                self.good = state
            with self.wake:
                self.done = mine
                self.wake.notify_all()
            self.send("state", dict(state, **self.head()))
            with self.wake:                                    # a slider is still moving: its next value comes before the checks
                if not self.waiting:
                    self.wake.wait_for(lambda: self.want != mine or self.waiting or self.stop, 0.22)
            started = time.time()
            if state["ok"]:
                for name in PHASES:
                    if self.want != mine or self.stop:
                        break
                    got = self.hand.ask({"do": name, "by_colour": self.by_colour})
                    if got.get("left"):
                        break
                    if got.get("patch") is None:
                        self.state["trouble"] = "%s: %s" % (name, got.get("error"))
                        self.send("patch", {"n": mine, "trouble": self.state["trouble"]})
                        if got.get("died"):
                            break
                        continue
                    self.state.update(got["patch"])
                    self.send("patch", dict(got["patch"], n=mine))
            if state["ok"] and self.want == mine and state["has_trial"]:
                self.try_out(mine)
            if self.want == mine:
                self.state["checked_ms"] = round(1000 * (time.time() - started))
                with self.wake:
                    self.full = mine
                    self.wake.notify_all()
                self.send("settled", {"n": mine})
                self.sweep()

    def try_out(self, mine):
        got = self.hand.ask({"do": "held"})
        if got.get("error"):
            rows = broken_trial(got["error"])
        else:
            if got.get("mark") != self.trial[0]:
                result = tried(self.folder, lambda: self.want != mine or self.stop)
                if self.want != mine or self.stop:
                    return
                self.trial = (got.get("mark"), result)
            rows = trial_rows(self.trial[1])
        self.state["checks"] = [c for c in self.state["checks"] if not c.get("trial")] + rows
        self.send("patch", {"n": mine, "checks": self.state["checks"]})

    def sweep(self):
        """Old shapes on disk are only a cache."""
        folder = bench(self.folder, "mesh")
        try:
            rows = sorted((os.path.getmtime(os.path.join(folder, f)), f) for f in os.listdir(folder) if f.endswith(".bin"))
        except OSError:
            return
        used = set(p["mesh"] for p in self.state["parts"]) | set(k for s in self.state["steps"] for k in (s["mesh"], s["tool"]) if k) \
            | set(o["mesh"] for o in self.state.get("overlaps") or [])
        for _, f in rows[:-600]:
            if f[:-4] not in used:
                try:
                    os.remove(os.path.join(folder, f))
                except OSError:
                    pass

    def marks(self):
        """When each file of the design was last written."""
        out = {}
        for root, dirs, files in os.walk(self.folder):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("out", "export", "__pycache__")][:40]
            for f in files:
                if f.lower().endswith(WATCHED):
                    path = os.path.join(root, f)
                    try:
                        out[path] = os.stat(path).st_mtime_ns
                    except OSError:
                        pass
        return out

    def watch(self):
        while not self.stop:
            time.sleep(0.35)
            if not os.path.exists(bench(self.folder, "server.json")):      # the folder was moved or deleted: no command finds this server again
                self.finish()
                break
            if self.marks() != self.marked:
                self.peek = None
                self.ask()
            if time.time() - self.seen > IDLE and not self.listeners:
                self.finish()

    def finish(self):
        self.stop = True
        with self.wake:
            self.wake.notify_all()
        self.hand.end()
        try:
            os.remove(bench(self.folder, "server.json"))
        except OSError:
            pass
        threading.Thread(target=self.http.shutdown, daemon=True).start()

    # -- what commands and pages ask for
    def catch_up(self):
        """Files and pictures are of the design as it is saved now, not of the one before."""
        if self.marks() != self.marked:
            self.ask(wait=True)
        else:
            with self.wake:
                while self.full < self.want and not self.stop:
                    self.wake.wait(1.0)

    def keep_version(self, say):
        """A copy of design.py, and of the modules beside it, each time the agent builds a new one that works."""
        path = os.path.join(self.folder, "design.py")
        mark = whole_mark(self.folder)
        if not self.state["ok"] or mark is None or (self.versions and self.versions[-1]["mark"] == mark):
            return
        n = 1 + max([v["n"] for v in self.versions] or [0])
        with open(path, "rb") as fh:
            write(bench(self.folder, "versions", "%d.py" % n), fh.read())
        for f in helpers(self.folder):
            with open(os.path.join(self.folder, f), "rb") as fh:
                write(bench(self.folder, "versions", str(n), f), fh.read())
        self.versions.append({"n": n, "mark": mark, "at": round(time.time()), "say": say or "", "with": helpers(self.folder)})
        write(bench(self.folder, "versions.json"), self.versions)
        self.send("head", self.head())

    def post(self, path, body):
        import bench_build
        if path == "/sizes":
            self.peek = None
            given = dict(self.sizes)
            if body.get("reset"):
                given = {}
            for k, v in (body.get("values") or {}).items():
                known = next((s for s in self.state["sizes"] if s["name"] == k), None)
                if known and v == known["default"]:
                    given.pop(k, None)
                else:
                    given[k] = v
            self.ask(given)
            return {}
        if path == "/keep":
            done = bench_build.keep_sizes(os.path.join(self.folder, "design.py"), self.sizes)
            left = dict((k, v) for k, v in self.sizes.items() if k not in [d[0] for d in done] and not self._same(k, v))
            if done:
                self.write_down({"who": body.get("who", "person"), "kind": "say", "text": "Kept in design.py: " + ", ".join("%s %s" % (n, new) for n, _, new in done)})
            self.ask(left)
            return {"done": done, "left": left}
        if path == "/build":
            values = body.get("values")
            if body.get("reset"):
                values = {}
            elif values:
                values = dict(self.sizes, **values)
            self.peek = None
            if body.get("limit"):
                self.hand.limit = float(body["limit"])
            if body.get("bed"):
                size, name = bench_build.bed_of(body["bed"])
                self.bed = {"size": size, "name": name}
                write(bench(self.folder, "settings.json"), {"bed": self.bed, "by_colour": self.by_colour})
            says = {"who": "agent", "kind": "say", "text": body.get("say") or "", "next": body.get("next") or ""} if body.get("say") or body.get("next") else None
            if says and not body.get("if_good"):
                self.write_down(says)
            state = self.ask(values, wait=True)
            told = bool(says)
            if says and body.get("if_good"):
                told = state["ok"] and all(c["ok"] for c in state["checks"])
                if told:
                    self.write_down(says)
            self.keep_version(body.get("say"))
            return {"state": state, "head": self.head(), "notes": self.open_notes(), "told": told}
        if path == "/say":
            return self.write_down({"who": "agent", "kind": "say", "text": body.get("text") or "", "next": body.get("next") or ""})
        if path == "/note":
            text = str(body.get("text") or "").strip()[:4000]
            if not text:
                return {"error": "the note is empty"}
            keep = dict((k, body[k]) for k in ("part", "at", "normal", "face", "op", "line", "names", "step") if body.get(k) is not None)
            return self.write_down(dict(keep, who="person", kind="note", text=text, sizes=dict(self.sizes), answered=False))
        if path == "/reply":
            with self.lock:
                note = next((e for e in self.log if e.get("id") == body.get("id")), None)
                if note is None:
                    return {"error": "there is no note %s" % body.get("id")}
                note["answered"] = True
            self.send("answered", {"id": note["id"]})
            return self.write_down({"who": "agent", "kind": "reply", "to": note["id"], "text": body.get("text") or ""})
        if path == "/bed":
            if body.get("bed"):
                size, name = bench_build.bed_of(body["bed"])
                self.bed = {"size": size, "name": name}
            if "by_colour" in body:
                self.by_colour = bool(body["by_colour"])
            write(bench(self.folder, "settings.json"), {"bed": self.bed, "by_colour": self.by_colour})
            got = self.hand.ask({"do": "bed", "bed": self.bed or {"size": bench_build.BED, "name": "256 x 256 mm"}, "by_colour": self.by_colour})
            if got.get("patch"):
                self.state.update(got["patch"])
                self.send("patch", dict(got["patch"], n=self.state["n"]))
            return {"error": got["error"]} if got.get("error") else {}
        if path == "/peek":
            n = body.get("n")
            if n is not None and not any(v["n"] == n for v in self.versions):
                return {"error": "there is no version %s" % n}
            self.peek = n
            self.ask()
            return {}
        if path == "/restore":
            self.peek = None
            return restore(self.folder, self.versions, body.get("n"))
        if path == "/export":
            self.catch_up()
            if not self.state["ok"]:
                return {"error": "design.py does not build as it stands, so there is nothing to hand over: %s" % (self.state.get("error") or {}).get("text")}
            out = bench(self.folder, "out")
            clear(out)
            got = self.hand.ask({"do": "export", "out": out, "by_colour": self.by_colour, "log": self.log, "result": self.trial[1]})
            if got.get("files"):
                pack = bench(self.folder, "design.zip")
                with zipfile.ZipFile(pack + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
                    for f, _ in got["files"]:
                        z.write(f, os.path.relpath(f, out))
                    z.write(os.path.join(self.folder, "design.py"), "design.py")
                os.replace(pack + ".tmp", pack)
                got["zip"] = "/zip"
                got["files"] = [[os.path.relpath(f, out), w] for f, w in got["files"]]
            return got
        if path == "/do":
            self.catch_up()
            wrong = None if self.state["ok"] else "%s%s" % ("line %s: " % self.state["error"]["line"] if self.state["error"].get("line") else "", self.state["error"]["text"])
            if body.get("do") == "export":
                if wrong:
                    return {"error": "design.py does not build as it stands, so there is nothing to export. %s" % wrong}
                body = dict(body, log=self.log, by_colour=body.get("by_colour", self.by_colour), result=self.trial[1])
            got = self.hand.ask(body)
            return dict(got, warning="design.py does not build as it stands (%s). This shows the last one that did" % wrong) if wrong and not got.get("error") else got
        if path == "/close":
            threading.Timer(0.1, self.finish).start()
            return {}
        return None

    def _same(self, name, value):
        return any(s["name"] == name and s["default"] == value for s in self.state["sizes"])

    def open_notes(self):
        return [e for e in self.log if e["kind"] == "note" and not e.get("answered")]


def clear(folder):
    """Empty a folder this program filled."""
    for root, dirs, files in os.walk(folder, topdown=False):
        for f in files:
            os.remove(os.path.join(root, f))
        for d in dirs:
            os.rmdir(os.path.join(root, d))


def helpers(folder):
    """The modules of its own that a design may import."""
    return sorted(f for f in os.listdir(folder) if f.endswith(".py") and f != "design.py" and os.path.isfile(os.path.join(folder, f)))


def whole_mark(folder):
    """One word for design.py and the modules beside it; the same as for design.py alone when there are none."""
    own = digest(os.path.join(folder, "design.py"))
    more = [f + digest(os.path.join(folder, f)) for f in helpers(folder)] if own else []
    return hashlib.blake2b("".join([own] + more).encode("utf-8"), digest_size=8).hexdigest() if more else own


def restore(folder, versions, n):
    if not any(v["n"] == n for v in versions):
        return {"error": "there is no version %s (there is: %s)" % (n, ", ".join(str(v["n"]) for v in versions) or "none yet")}
    with open(bench(folder, "versions", "%d.py" % n), "rb") as fh:
        old = fh.read()
    path = os.path.join(folder, "design.py")
    mark = whole_mark(folder)
    if mark and not any(v["mark"] == mark for v in versions):  # what stands there now was never built by a command: keep a copy
        now = "before-%s" % time.strftime("%Y%m%d-%H%M%S")
        with open(path, "rb") as fh:
            write(bench(folder, "versions", now + ".py"), fh.read())
        for f in helpers(folder):
            with open(os.path.join(folder, f), "rb") as fh:
                write(bench(folder, "versions", now, f), fh.read())
    for f in next(v for v in versions if v["n"] == n).get("with") or []:
        with open(bench(folder, "versions", str(n), f), "rb") as fh:
            write(os.path.join(folder, f), fh.read())
    write(path, old)
    return {"restored": n}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    bench = None
    anywhere = False

    def log_message(self, *args):
        pass

    def answer(self, code, data, kind="application/json", **headers):
        if not isinstance(data, bytes):
            data = json.dumps(data, separators=(",", ":")).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", headers.pop("cache", "no-store"))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in headers.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        self.wfile.write(data)

    def allowed(self, query):
        """Only pages of this server, only with its key."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        if not self.anywhere and host not in ("127.0.0.1", "localhost"):
            return False
        origin = self.headers.get("Origin")
        if origin and origin != "null" and origin.split("://", 1)[-1] != self.headers.get("Host"):
            return False
        key = self.headers.get("X-Bench") or query.get("k", "")
        return secrets.compare_digest(key.encode("utf-8"), self.bench.token.encode("ascii"))

    def parts(self):
        path, _, tail = self.path.partition("?")
        return path, dict(p.partition("=")[::2] for p in tail.split("&") if p)

    def do_GET(self):
        path, query = self.parts()
        b = self.bench
        if not self.allowed(query):
            return self.answer(403, b"This page needs the address that workbench.py open printed, with its key.", "text/plain; charset=utf-8")
        b.seen = time.time()
        if path == "/":
            return self.answer(200, page_text({"offline": False, "state": {"title": b.state.get("title")}}).encode("utf-8"), "text/html; charset=utf-8")
        if path == "/state":
            return self.answer(200, dict(b.state, log=b.log[-300:], building=b.done != b.want, **b.head()))
        if path == "/ping":
            return self.answer(200, {"folder": b.folder, "pid": os.getpid()})
        if path.startswith("/mesh/"):
            name = path[6:]
            if re.match(r"^[A-Za-z0-9-]+$", name) and os.path.isfile(bench(b.folder, "mesh", name + ".bin")):
                with open(bench(b.folder, "mesh", name + ".bin"), "rb") as fh:
                    return self.answer(200, fh.read(), "application/octet-stream", cache="private, max-age=86400")
            return self.answer(404, {"error": "no such shape"})
        if path == "/trial":
            got = b.hand.ask({"do": "trial", "result": b.trial[1]})
            if got.get("html"):
                return self.answer(200, got["html"].encode("utf-8"), "text/html; charset=utf-8")
            return self.answer(200, ("<body style=\"font:15px system-ui;padding:24px\">%s" % (got.get("error") or "This design has nothing to try yet.").replace("<", "&lt;"))
                               .encode("utf-8"), "text/html; charset=utf-8")
        if path == "/printers":
            import bench_build
            return self.answer(200, bench_build.read_beds())
        if path == "/zip" and os.path.isfile(bench(b.folder, "design.zip")):
            with open(bench(b.folder, "design.zip"), "rb") as fh:
                name = re.sub(r"[^A-Za-z0-9._-]+", "-", b.state.get("title") or "design").strip("-") or "design"
                return self.answer(200, fh.read(), "application/zip", Content_Disposition='attachment; filename="%s.zip"' % name)
        if path == "/events":
            return self.events()
        return self.answer(404, {"error": "nothing here"})

    def events(self):
        b, q = self.bench, queue.Queue(400)
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with b.lock:
            b.listeners.append(q)
        try:
            while not b.stop:
                try:
                    text = q.get(timeout=10)
                except queue.Empty:
                    text = ": still here\n\n"
                self.wfile.write(text.encode("utf-8"))
                self.wfile.flush()
                b.seen = time.time()
        except OSError:
            pass
        finally:
            with b.lock:
                if q in b.listeners:
                    b.listeners.remove(q)

    def do_POST(self):
        path, query = self.parts()
        if not self.allowed(query) or not self.headers.get("X-Bench"):
            return self.answer(403, {"error": "not from this page"})
        size = int(self.headers.get("Content-Length") or 0)
        if size > 1 << 20:
            return self.answer(413, {"error": "too long"})
        self.bench.seen = time.time()
        try:
            got = self.bench.post(path, json.loads(self.rfile.read(size) or b"{}"))
        except Exception as ex:
            got = {"error": str(ex)}
        return self.answer(404 if got is None else 200, got if got is not None else {"error": "nothing here"})


def serve(folder, port, host, limit):
    b, last = Bench(folder, limit), read(bench(folder, "last.json"), {})
    b.token = last.get("token") or b.token                     # the same address as last time, so a page left open finds its way back
    handler = type("H", (Handler,), {"bench": b, "anywhere": host not in ("127.0.0.1", "localhost")})
    try:
        b.http = ThreadingHTTPServer((host, port or last.get("port") or 0), handler)
    except OSError:
        if port:
            raise
        b.http = ThreadingHTTPServer((host, 0), handler)
    b.http.daemon_threads = True
    port = b.http.server_address[1]
    write(bench(folder, "server.json"), {"port": port, "token": b.token, "pid": os.getpid(), "program": os.path.abspath(__file__), "host": host})
    write(bench(folder, "last.json"), {"port": port, "token": b.token})
    for name in ("server.json", "last.json"):
        os.chmod(bench(folder, name), 0o600)
    for job in (b.maker, b.watch):
        threading.Thread(target=job, daemon=True).start()
    try:
        b.http.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        b.http.server_close()
        b.hand.end()
    return 0


# ---- commands

def running(folder):
    """The server of this folder, or None."""
    s = read(bench(folder, "server.json"))
    if not s:
        return None
    try:
        return s if call(s, "/ping", timeout=3)["folder"] == folder else None
    except (OSError, ValueError, KeyError):
        return None


def answers(s):
    try:
        with socket.create_connection(("127.0.0.1", s["port"]), 0.5):
            return True
    except OSError:
        return False


def call(s, path, body=None, timeout=None):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (s["port"], path), headers={"X-Bench": s["token"], "Content-Type": "application/json"},
                                 data=None if body is None else json.dumps(body).encode("utf-8"))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        return json.loads(ex.read().decode("utf-8", "replace") or "{}")


def trial_rows(result):
    import bench_build
    if result is None:
        return [{"label": "Try it was not run here", "ok": True, "note": True, "value": "no JavaScript engine answered", "want": "",
                 "why": "node, bun, deno, macOS or Chrome runs it; the page itself works without", "auto": True, "trial": True}]
    if result.get("error"):
        return broken_trial(result["error"])
    return bench_build.trial_checks(result)


def direct(folder, values=None, bed=None, by_colour=False, limit=None):
    """Build here and now, without a server. Returns (maker, state)."""
    maker = Maker(folder)
    follow(folder)
    clock = None
    if limit:
        def stop():
            sys.stderr.write("workbench: it took longer than %d s and was stopped. It was at: %s\n" % (limit, last_step(folder) or "the start"))
            sys.stderr.flush()
            os._exit(2)
        clock = threading.Timer(limit, stop)
        clock.daemon = True
        clock.start()
    try:
        return _direct(maker, folder, values, bed, by_colour)
    finally:
        if clock:
            clock.cancel()


def _direct(maker, folder, values, bed, by_colour):
    given = dict(read(bench(folder, "sizes.json"), {}), **(values or {}))
    state = maker.do({"do": "run", "values": given, "bed": bed or read(bench(folder, "settings.json"), {}).get("bed")})["state"]
    started = time.time()
    if state["ok"]:
        for name in PHASES[:3]:
            maker.do({"do": name, "by_colour": by_colour})
        if state["has_trial"]:
            try:
                maker.do({"do": "held"})
                rows = trial_rows(tried(folder))
            except Exception as ex:
                rows = broken_trial(str(ex))
            maker.build.state["checks"] += rows
        maker.build.state["checked_ms"] = round(1000 * (time.time() - started))
    return maker, maker.build.state if state["ok"] else state


def report(state, head, notes, folder):
    """What the agent reads after a build."""
    from solids import say
    out = []
    if state.get("error"):
        e = state["error"]
        out.append("NOT BUILT%s: %s" % (", design.py line %s" % e["line"] if e.get("line") else "", e["text"]))
        if e.get("trace"):
            out.append(e["trace"].rstrip())
    else:
        real = [p for p in state["parts"] if not p["context"]]
        out.append("built in %.2f s%s: %s" % (state["ms"] / 1000.0, ", checked in %.1f s" % (state["checked_ms"] / 1000.0) if state.get("checked_ms") else "", state["title"]))
        rows = {}
        for p in real:                                         # four equal screws are one line
            rows.setdefault(re.sub(r" \d+$", "", p["name"]) if p["bought"] else p["name"], []).append(p)
        for name, same in rows.items():
            p = same[0]
            size = " x ".join(say(p["hi"][k] - p["lo"][k]) for k in range(3))
            out.append("  %-22s %s mm%s%s" % (name, size, ", %s, %s g if solid" % (p["material"], say(p["grams"])) if p["grams"] and not p["bought"] else "",
                                              ", bought" + (", x %d" % len(same) if len(same) > 1 else "") if p["bought"] else ", x %d" % p["count"] if p["count"] > 1 else ""))
        bad = [c for c in state["checks"] if not c["ok"]]
        out.append("checks: %d of %d good" % (len(state["checks"]) - len(bad), len(state["checks"])) if state["checks"] else "checks: none yet; d.check and d.gap add some")
        for c in sorted(state["checks"], key=lambda c: (c["ok"], not c.get("note"))):
            at = " near (%s)" % ", ".join(say(v) for v in c["at"]) if c.get("at") and not c["ok"] else ""
            out.append("  %-5s %s: %s%s%s%s" % ("FAIL" if not c["ok"] else "note" if c.get("note") else "ok", c["label"], c["value"],
                                               " (wants %s)" % c["want"] if c["want"] else "", at, "; " + c["why"] if c.get("why") and (not c["ok"] or c.get("note")) else ""))
        if state.get("trouble"):
            out.append("  note  a check could not run: %s" % state["trouble"])
        plates = (state.get("print") or {}).get("plates") or []
        if plates:
            out.append("plates on %s: %s" % (state["bed"]["name"], "; ".join("%d) %s" % (n, ", ".join(i["part"] for i in q["items"])) for n, q in enumerate(plates, 1))))
    if state.get("said", "").strip():
        out.append("design.py printed:\n  " + state["said"].strip().replace("\n", "\n  "))
    moved = [(s, head["sizes_given"][s["name"]]) for s in state["sizes"] if s["name"] in head.get("sizes_given", {}) and s["value"] != s["default"]]
    if moved:
        out.append("set on the page: " + ", ".join("%s %s (design.py says %s)" % (s["name"], v if isinstance(v, (str, bool)) else say(v),
                                                                                 s["default"] if isinstance(s["default"], (str, bool)) else say(s["default"])) for s, v in moved)
                   + ". `keep` writes them into design.py")
    if notes:
        out.append("%d note%s waiting: workbench.py notes %s" % (len(notes), "" if len(notes) == 1 else "s", folder))
    return "\n".join(out)


def note_text(e):
    from solids import say
    where = []
    if e.get("part"):
        where.append("on %s" % e["part"])
    if e.get("face"):
        where.append(e["face"])
    if e.get("at"):
        where.append("at (%s)" % ", ".join(say(c) for c in e["at"]))
    if e.get("op"):
        where.append("made by \"%s\"%s" % (e["op"], ", design.py line %s" % e["line"] if e.get("line") else ""))
    if e.get("names"):
        where.append("sizes behind it: %s" % ", ".join(e["names"]))
    return "%s  %s\n    \"%s\"%s" % (e["id"], "; ".join(where) or "about the whole design", e["text"], "" if not e.get("answered") else "  (answered)")


def cmd_open(a):
    need()
    folder = a.folder
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "design.py")
    if not os.path.exists(path):
        title = a.title or os.path.basename(folder).replace("-", " ").replace("_", " ").capitalize() or "Design"
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(START % (title.replace('"', "'"), title.replace("\\", "").replace('"', "'")))
        print("started %s with a plain block to replace" % path)
    s = running(folder)
    if not s:
        os.makedirs(bench(folder), exist_ok=True)
        ignore = bench(folder, ".gitignore")
        if not os.path.exists(ignore):
            write(ignore, b"*\n")
        try:
            os.remove(bench(folder, "server.json"))
        except OSError:
            pass
        log = open(bench(folder, "server.log"), "ab")
        away = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
        proc = subprocess.Popen([sys.executable, os.path.abspath(__file__), "_serve", folder, "--port", str(a.port), "--host", a.host, "--limit", str(a.limit)],
                                stdin=subprocess.DEVNULL, stdout=log, stderr=log, **away)
        end = time.time() + 30
        while time.time() < end and not s:
            time.sleep(0.1)
            if proc.poll() is not None:
                with open(bench(folder, "server.log"), encoding="utf-8", errors="replace") as fh:
                    raise BenchError("the server did not start: %s" % (fh.read().strip().split("\n")[-1] or "no reason given"))
            s = running(folder)
        if not s:
            raise BenchError("the server did not answer within 30 s; see %s" % bench(folder, "server.log"))
    if a.printer:
        got = call(s, "/bed", {"bed": a.printer})
        if got.get("error"):
            raise BenchError(got["error"])
    url = "http://127.0.0.1:%d/?k=%s" % (s["port"], s["token"])
    print("%s\nThe page follows every save of %s." % (url, path))
    if not a.no_browser:
        import webbrowser
        webbrowser.open(url)
    return 0


def need():
    missing = []
    for name in ("gmsh", "numpy", "manifold3d"):
        try:
            __import__(name)
        except ImportError:
            missing.append(name)
    if missing:
        sys.stderr.write("workbench: this Python has no %s. Install with: %s -m pip install gmsh numpy manifold3d\nanalysis_env.py prints how to make an environment that has them and more.\n" % (" and no ".join(missing), sys.executable))
        sys.exit(3)


def values_of(pairs):
    out = {}
    for p in pairs or []:
        name, eq, v = p.partition("=")
        if not eq:
            raise BenchError("--set wants NAME=VALUE; got %r" % p)
        try:
            out[name.strip()] = json.loads(v)
        except ValueError:
            out[name.strip()] = {"yes": True, "no": False}.get(v.strip().lower(), v.strip())
    return out


def cmd_build(a):
    need()
    s, given = running(a.folder), values_of(a.set)
    if s:
        got = call(s, "/build", {"say": a.say, "next": a.next, "values": given or None, "reset": a.reset, "bed": a.printer, "limit": a.limit, "if_good": a.if_good})
        if got.get("error"):
            raise BenchError(got["error"])
        state, head, notes = got["state"], got["head"], got["notes"]
        if a.if_good and (a.say or a.next) and not got.get("told"):
            sys.stderr.write("workbench: not told to the person, because it is not all good yet\n")
    else:
        if a.reset or given:
            now = {} if a.reset else read(bench(a.folder, "sizes.json"), {})
            write(bench(a.folder, "sizes.json"), dict(now, **given))
        if a.printer:
            use_bed(a.folder, a.printer)
        _, state = direct(a.folder, limit=a.limit or 120)
        head, notes = {"sizes_given": read(bench(a.folder, "sizes.json"), {})}, [e for e in read(bench(a.folder, "log.json"), []) if e["kind"] == "note" and not e.get("answered")]
    unknown = [n for n in given if state["ok"] and n not in [q["name"] for q in state["sizes"]]]
    if a.json:
        print(json.dumps(dict(state, notes=notes, **head)))
    else:
        print(report(state, head, notes, a.folder))
        if unknown:
            print("no size is called %s (there is: %s)" % (", ".join(unknown), ", ".join(q["name"] for q in state["sizes"]) or "none"))
    return 2 if state.get("error") else 1 if any(not c["ok"] for c in state["checks"]) else 0


def cmd_notes(a):
    path, end, told = bench(a.folder, "log.json"), time.time() + (a.wait or 0), False
    while True:
        rows = [e for e in read(path, []) if e["kind"] == "note" and (a.all or not e.get("answered"))]
        if rows or time.time() >= end:
            break
        if not told and not running(a.folder):
            sys.stderr.write("workbench: no page is open for %s; start it with open\n" % a.folder)
            told = True
        time.sleep(0.5)
    print(json.dumps(rows) if a.json else "\n".join(note_text(e) for e in rows) or "no notes waiting")
    return 0


def needs_server(folder):
    s = running(folder)
    if not s:
        raise BenchError("no page is open for %s; start it with: workbench.py open %s" % (folder, folder))
    return s


def cmd_say(a):
    call(needs_server(a.folder), "/say", {"text": a.text, "next": a.next})
    return 0


def cmd_reply(a):
    got = call(needs_server(a.folder), "/reply", {"id": a.id, "text": a.text})
    if got.get("error"):
        raise BenchError(got["error"])
    return 0


def cmd_keep(a):
    import bench_build
    s = running(a.folder)
    if s:
        got = call(s, "/keep", {"who": "agent"})
        if got.get("error"):
            raise BenchError(got["error"])
        done, left = got["done"], got["left"]
    else:
        given = read(bench(a.folder, "sizes.json"), {})
        done = bench_build.keep_sizes(os.path.join(a.folder, "design.py"), given)
        left = dict((k, v) for k, v in given.items() if k not in [d[0] for d in done])
        write(bench(a.folder, "sizes.json"), left)
    for name, old, new in done:
        print("%s: %s is now %s" % (name, old, new))
    if left:
        print("not written, because design.py gives their start as something other than a plain number or word: %s" % ", ".join("%s = %s" % kv for kv in left.items()))
    if not done and not left:
        print("nothing to keep: the page shows what design.py says")
    return 0


def use_bed(folder, printer):
    import bench_build
    size, name = bench_build.bed_of(printer)
    write(bench(folder, "settings.json"), dict(read(bench(folder, "settings.json"), {}), bed={"size": size, "name": name}))


def ends_of(sizes):
    """[(what, {name: value})]: every size at each end, every choice and switch the other way."""
    out = []
    for s in sizes:
        if s["kind"] == "number":
            out += [(s["name"], v) for v in (s["low"], s["high"]) if v != s["value"]]
        elif s["kind"] == "choice":
            out += [(s["name"], v) for v in s["options"] if v != s["value"]]
        else:
            out.append((s["name"], not s["value"]))
    return out


def one_end(folder, values, quick):
    """In a process of its own: build with these values and say what fails."""
    maker = Maker(folder)
    try:
        state = maker.do({"do": "run", "values": values, "bed": read(bench(folder, "settings.json"), {}).get("bed")})["state"]
        if state["ok"]:
            for name in ("checks",) if quick else ("checks", "printing"):
                maker.do({"do": name})
            state = maker.build.state
    except Exception as ex:
        state = {"error": {"text": str(ex), "line": None}, "checks": []}
    return {"error": state["error"], "bad": [c for c in state["checks"] if not c["ok"]], "ms": state.get("ms")}


def cmd_ends(a):
    """Every size at both ends, on this computer only: nothing changes on the page."""
    need()
    from solids import say
    given = read(bench(a.folder, "sizes.json"), {})
    maker = Maker(a.folder)
    state = maker.do({"do": "run", "values": given})["state"]
    if not state["ok"]:
        raise BenchError("design.py does not build as it stands%s: %s" % (", line %s" % state["error"]["line"] if state["error"]["line"] else "", state["error"]["text"]))
    todo = [t for t in ends_of(state["sizes"]) if not a.only or t[0] in a.only]
    if not todo:
        print("nothing to try: this design has no size%s" % (" called " + ", ".join(a.only) if a.only else ""))
        return 0
    jobs, at_once, rows, k = [], max(1, a.jobs or min(4, (os.cpu_count() or 2) - 1)), {}, 0
    while k < len(todo) or jobs:
        while k < len(todo) and len(jobs) < at_once:
            cmd = [sys.executable, os.path.abspath(__file__), "_end", a.folder, json.dumps(dict(given, **{todo[k][0]: todo[k][1]}))] + (["--quick"] if a.quick else [])
            jobs.append((k, time.time(), subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)))
            k += 1
        for job in list(jobs):
            n, began, proc = job
            late = time.time() - began > a.limit
            if proc.poll() is None and not late:
                continue
            if late and proc.poll() is None:
                proc.kill()
            text = proc.communicate()[0].decode("utf-8", "replace").strip().split("\n")[-1]
            try:
                rows[n] = json.loads(text)
            except ValueError:
                rows[n] = {"error": {"text": "stopped after %d s" % a.limit if late else "the solid kernel gave up", "line": None}, "bad": []}
            jobs.remove(job)
        time.sleep(0.03)
    failed = 0
    if a.json:
        print(json.dumps([dict(rows[n], size=name, value=v) for n, (name, v) in enumerate(todo)]))
        return 1 if any(r["error"] or r["bad"] for r in rows.values()) else 0
    for n, (name, v) in enumerate(todo):
        r = rows[n]
        failed += bool(r["error"] or r["bad"])
        shown = {True: "yes", False: "no"}[v] if isinstance(v, bool) else v if isinstance(v, str) else say(v)
        print("%-4s %s = %s%s" % ("FAIL" if r["error"] or r["bad"] else "ok", name, shown,
                                  ": does not build%s: %s" % (", line %s" % r["error"]["line"] if r["error"].get("line") else "", r["error"]["text"]) if r["error"] else ""))
        for c in r["bad"][:5]:
            print("       %s: %s%s" % (c["label"], c["value"], " (wants %s)" % c["want"] if c["want"] else ""))
        if len(r["bad"]) > 5:
            print("       and %d more" % (len(r["bad"]) - 5))
    print("%d of %d good. The physics tests and the stress estimate were not run here" % (len(todo) - failed, len(todo)))
    return 1 if failed else 0


def cmd_make(a, req):
    """export and look, by the warm worker if there is one."""
    need()
    import bench_build
    s = running(a.folder)
    if getattr(a, "printer", None):
        bench_build.bed_of(a.printer)
        if s:
            call(s, "/bed", {"bed": a.printer})
        else:
            use_bed(a.folder, a.printer)
    if s:
        got = call(s, "/do", req)
    else:
        maker, state = direct(a.folder)
        if not state["ok"]:
            raise BenchError("design.py does not build%s: %s" % (", line %s" % state["error"]["line"] if state["error"]["line"] else "", state["error"]["text"]))
        got = maker.do(dict(req, log=read(bench(a.folder, "log.json"), []), result=read(bench(a.folder, "tried.json")) if state["has_trial"] else None))
    if got.get("error"):
        raise BenchError(got["error"])
    if got.get("warning"):
        sys.stderr.write("workbench: %s\n" % got["warning"])
    for f, what in got["files"]:
        print("%s\n    %s" % (os.path.relpath(f) if not os.path.relpath(f).startswith("..") else f, what))
    return 0


def cmd_export(a):
    out = os.path.abspath(a.output or os.path.join(a.folder, "out"))
    return cmd_make(a, dict({"do": "export", "out": out}, **({"by_colour": True} if a.by_colour else {})))


def cmd_look(a):
    cut, other = None, False
    if a.cut:
        m = re.match(r"^(-?)([xyz])(?::([\d.]+))?$", a.cut.lower())
        if not m:
            raise BenchError("--cut wants an axis and a place from 0 to 1, such as x:0.5, or -x:0.5 to keep the other half")
        cut, other = ["xyz".index(m.group(2)), float(m.group(3) or 0.5)], bool(m.group(1))
    m = re.match(r"^(\d+)(?:x(\d+))?$", a.size)
    if not m:
        raise BenchError("--size wants WIDTHxHEIGHT or one number for the width")
    wide = int(m.group(1))
    return cmd_make(a, {"do": "look", "out": os.path.abspath(a.output), "view": a.view, "only": a.only, "cut": cut, "other": other, "explode": a.explode, "context": a.context,
                        "move": a.move, "size": [wide, int(m.group(2) or round(0.75 * wide))]})


def cmd_versions(a):
    rows = read(bench(a.folder, "versions.json"), [])
    for v in rows:
        print("%3d  %s  %s" % (v["n"], time.strftime("%Y-%m-%d %H:%M", time.localtime(v["at"])), v["say"]))
    if not rows:
        print("no versions yet: build makes one each time design.py has changed, while the page is open")
    return 0


def cmd_restore(a):
    got = restore(a.folder, read(bench(a.folder, "versions.json"), []), a.n)
    if got.get("error"):
        raise BenchError(got["error"])
    print("design.py is version %d again" % a.n)
    return 0


def cmd_close(a):
    s = running(a.folder)
    if s:
        call(s, "/close", {})
        end = time.time() + 6
        while time.time() < end and answers(s):
            time.sleep(0.05)
    print("closed" if s else "it was not open")
    return 0


def cmd_guide(a):
    import bench_build
    import solids
    print("%s\n\n==== solids.py: the shapes\n\n%s" % (bench_build.__doc__.strip(), solids.__doc__.strip()))
    return 0


def cmd_printers(a):
    import bench_build
    for name, size in bench_build.read_beds().items():
        print("%-32s %s x %s x %s mm" % ((name,) + tuple(size)))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="workbench.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=__doc__.split("\n\n", 1)[0], epilog=__doc__.split("\n\n", 1)[1])
    sub = ap.add_subparsers(dest="command", metavar="COMMAND")

    def add(name, run, text, folder=True):
        p = sub.add_parser(name, help=text, description=text)
        if folder:
            p.add_argument("folder", metavar="DIR")
        p.set_defaults(run=run)
        return p
    p = add("open", cmd_open, "start the page for a design folder")
    p.add_argument("--title")
    p.add_argument("--port", type=int, default=0, help="a fixed port (default: any free one)")
    p.add_argument("--host", default="127.0.0.1", help="which network may reach it (default: this computer only)")
    p.add_argument("--limit", type=float, default=120, metavar="S", help="stop a build after so many seconds (default 120)")
    p.add_argument("--printer", "--bed", metavar="NAME or XxYxZ", help="whose bed the plates are for (default: what d.printer says, else 256x256x256)")
    p.add_argument("--no-browser", action="store_true", help="print the address and open nothing")
    p = add("build", cmd_build, "build the design, show it on the page, print what the checks found")
    p.add_argument("--say", metavar="TEXT", help="one line for the person: what is new")
    p.add_argument("--next", metavar="TEXT", help="one line for the person: what comes now")
    p.add_argument("--if-good", action="store_true", help="tell the person only if it builds and every check is good")
    p.add_argument("--printer", "--bed", metavar="NAME or XxYxZ", help="whose bed the plates are for")
    p.add_argument("--limit", type=float, metavar="S", help="stop it after so many seconds (120)")
    p.add_argument("--set", action="append", metavar="NAME=VALUE", help="set a size as if it were dragged on the page")
    p.add_argument("--reset", action="store_true", help="forget the sizes set on the page")
    p.add_argument("--json", action="store_true")
    p = add("notes", cmd_notes, "the notes that wait for an answer")
    p.add_argument("--wait", type=float, metavar="S", help="wait up to so many seconds for one")
    p.add_argument("--all", action="store_true", help="the answered ones too")
    p.add_argument("--json", action="store_true")
    p = add("reply", cmd_reply, "answer a note")
    p.add_argument("id")
    p.add_argument("text")
    p = add("say", cmd_say, "a line for the person, without a build")
    p.add_argument("text")
    p.add_argument("--next", metavar="TEXT")
    p = add("look", cmd_look, "a picture of the design as it stands")
    p.add_argument("-o", "--output", required=True, metavar="OUT.png")
    p.add_argument("--view", choices=["iso", "front", "back", "left", "right", "top", "bottom"], help="one view (default: four on one sheet)")
    p.add_argument("--only", action="append", metavar="NAME", help="only parts whose name contains this; repeat it")
    p.add_argument("--cut", metavar="AXIS:PLACE", help="cut open; x:0.5 is half way along x. The half towards the camera goes: the upper one of x and z, the lower one of y. --cut=-x:0.5 keeps the other")
    p.add_argument("--explode", type=float, metavar="0..1", help="pulled apart")
    p.add_argument("--move", metavar="[NAME:]0..1", help="at a place of its movement: 0.5 of all, or \"Open the lid:0.5\"")
    p.add_argument("--context", action="store_true", help="with the things around it")
    p.add_argument("--size", default="1400x1050", metavar="WIDTHxHEIGHT")
    p = add("ends", cmd_ends, "try both ends of every size, without showing it, and say what fails")
    p.add_argument("--only", action="append", metavar="SIZE", help="only this size; repeat it")
    p.add_argument("--quick", action="store_true", help="leave out the look at printing")
    p.add_argument("--jobs", type=int, metavar="N", help="so many at once (default: up to 4)")
    p.add_argument("--limit", type=float, default=120, metavar="S", help="stop each after so many seconds (default 120)")
    p.add_argument("--json", action="store_true")
    p = add("keep", cmd_keep, "write the sizes set on the page into design.py")
    p = add("export", cmd_export, "every file somebody needs to make it")
    p.add_argument("-o", "--output", metavar="OUT", help="folder (default DIR/out)")
    p.add_argument("--printer", "--bed", metavar="NAME or XxYxZ", help="whose bed the plates are for, such as \"Bambu Lab A1\" or 220x220x250")
    p.add_argument("--by-colour", action="store_true", help="a plate for each colour")
    add("versions", cmd_versions, "every version that was built")
    p = add("restore", cmd_restore, "make an earlier version design.py again")
    p.add_argument("n", type=int)
    add("close", cmd_close, "stop the page")
    add("printers", cmd_printers, "the printers whose beds are known", folder=False)
    add("guide", cmd_guide, "all that a design.py can say", folder=False)
    p = add("_serve", None, argparse.SUPPRESS)
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--limit", type=float, default=120)
    add("_work", None, argparse.SUPPRESS)
    p = add("_end", None, argparse.SUPPRESS)
    p.add_argument("values")
    p.add_argument("--quick", action="store_true")
    add("_try", None, argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if not args.command:
        ap.print_help()
        return 0
    if hasattr(args, "folder"):
        args.folder = os.path.abspath(args.folder)
    if args.command == "_serve":
        return serve(args.folder, args.port, args.host, args.limit)
    if args.command == "_work":
        return worker(args.folder)
    if args.command == "_end":
        out = os.fdopen(os.dup(1), "w", encoding="utf-8")
        os.dup2(2, 1)
        out.write(json.dumps(one_end(args.folder, json.loads(args.values), args.quick)) + "\n")
        out.flush()
        return 0
    if args.command == "_try":
        import try_it
        result, _ = try_it.run_scene(read(bench(args.folder, "trial.json")))
        write(bench(args.folder, "tried.json"), result)
        return 0
    if hasattr(args, "folder") and args.command != "open" and not os.path.isfile(os.path.join(args.folder, "design.py")):
        sys.stderr.write("workbench: there is no design.py in %s; start one with: workbench.py open %s\n" % (args.folder, args.folder))
        return 2
    import bench_build
    import solids
    try:
        return args.run(args)
    except (BenchError, bench_build.DesignError, solids.ShapeError) as ex:
        sys.stderr.write("workbench: %s\n" % ex)
        return 2


if __name__ == "__main__":
    sys.exit(main())
