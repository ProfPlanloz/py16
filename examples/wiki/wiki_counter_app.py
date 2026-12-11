APP = {"id": "wiki_counter", "name": "COUNTER", "w": 120,
       "h": 80, "resizable": False}

def init(win):
    win["count"] = 0

def update(win, lx, ly, mp, msp, mh):
    if mp and 8 <= lx < 64 and 42 <= ly < 58:
        win["count"] += 1
    if mp and 72 <= lx < 112 and 42 <= ly < 58:
        win["count"] = 0

def draw(win, wx, wy, ww, wh, active):
    import py16
    py16.clip(wx, wy + 14, ww, wh - 14)
    try:
        py16.rectfill(wx, wy + 14, ww, wh - 14, 6)
        py16.text(str(win["count"]), wx + 8, wy + 25, 1)
        py16.rectfill(wx + 8, wy + 42, 56, 16, 11)
        py16.text("ADD", wx + 12, wy + 47, 1)
        py16.rectfill(wx + 72, wy + 42, 40, 16, 8)
        py16.text("RESET", wx + 76, wy + 47, 7)
    finally:
        py16.clip()
