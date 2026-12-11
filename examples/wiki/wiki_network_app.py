"""Explicit, bounded HTTPS request in a worker; no network on startup."""
import json
from queue import Queue, Empty
from threading import Thread
from urllib.request import Request, urlopen

APP = {"id": "wiki_network", "name": "NETWORK LAB", "w": 144,
       "h": 84, "resizable": False}
URL = "https://api.github.com/repos/ProfPlanloz/py16"
LIMIT = 65536


def fetch_repo(opener=urlopen):
    req = Request(URL, headers={"User-Agent": "PY16-Wiki-Demo",
                                "Accept": "application/json"})
    with opener(req, timeout=5) as response:
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Response too large")
    obj = json.loads(data)
    if not isinstance(obj, dict) or obj.get("full_name") != "ProfPlanloz/py16":
        raise ValueError("Unexpected response")
    return "PY16 REPO FOUND"


def worker(out, fetch=fetch_repo):
    try:
        out.put(fetch())
    except Exception:
        out.put("NETWORK ERROR")


def init(win):
    win.update(out=Queue(maxsize=1), busy=False, message="PRESS FETCH")


def poll(win):
    """Take a finished result from the worker, if there is one."""
    if win["busy"]:
        try:
            win["message"] = win["out"].get_nowait()
            win["busy"] = False
        except Empty:
            pass


def update(win, lx, ly, mp, msp, mh):
    # PY16OS calls update only on mouse input inside the window.
    poll(win)
    if win["busy"]:
        return
    if mp and 8 <= lx < 80 and 46 <= ly < 60:
        win["busy"] = True
        win["message"] = "LOADING..."
        Thread(target=worker, args=(win["out"],), daemon=True).start()


def draw(win, wx, wy, ww, wh, active):
    import py16
    poll(win)  # draw runs every frame, so the result shows without a click
    py16.clip(wx, wy+14, ww, wh-14)
    try:
        py16.rectfill(wx, wy+14, ww, wh-14, 5)
        py16.text(win["message"], wx+8, wy+25, 7)
        py16.rectfill(wx+8, wy+46, 72, 14, 6 if win["busy"] else 11)
        py16.text("FETCH", wx+12, wy+50, 0)
    finally:
        py16.clip()
