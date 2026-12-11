"""PY16OS plugin example; the OS loader is not required for logic tests."""
APP = {"id": "wiki_pixel", "name": "PIXEL LAB", "w": 116,
       "h": 112, "resizable": False}
GRID = (8, 24, 64, 64)
UNDO = (76, 24, 36, 12)
CLEAR = (76, 40, 36, 12)
YES = (12, 72, 40, 12)
NO = (60, 72, 40, 12)


def inside(rect, x, y):
    rx, ry, w, h = rect
    return rx <= x < rx + w and ry <= y < ry + h


def init(win):
    win.update(pixels=[0] * 64, color=8, history=[],
               stroke=False, confirm=False)


def remember(win):
    win["history"].append(win["pixels"].copy())
    del win["history"][:-16]


def update(win, lx, ly, mp, msp, mh):
    if not mh:
        win["stroke"] = False
    if win["confirm"]:
        if mp and inside(YES, lx, ly):
            remember(win)
            win["pixels"] = [0] * 64
            win["confirm"] = False
        elif msp or (mp and inside(NO, lx, ly)):
            win["confirm"] = False
        return
    if mp and inside(UNDO, lx, ly):
        if win["history"]:
            win["pixels"] = win["history"].pop()
    elif mp and inside(CLEAR, lx, ly):
        win["confirm"] = True
        win["stroke"] = False
    elif mp and 8 <= lx < 104 and 94 <= ly < 106:
        win["color"] = (lx - 8) // 6
    elif inside(GRID, lx, ly):
        i = ((ly - 24) // 8) * 8 + (lx - 8) // 8
        if msp:
            win["color"] = win["pixels"][i]
        elif mp or mh:
            if not win["stroke"]:
                remember(win)
                win["stroke"] = True
            win["pixels"][i] = win["color"]


def draw(win, wx, wy, ww, wh, active):
    import py16
    def box(rect, color):
        x, y, w, h = rect
        py16.rectfill(wx+x, wy+y, w, h, color)
    def label(s, x, y, color=7):
        py16.text(s, wx+x, wy+y, color)
    py16.clip(wx, wy+14, ww, wh-14)
    try:
        box((0, 14, ww, wh-14), 5)
        for i, c in enumerate(win["pixels"]):
            box((8+i%8*8, 24+i//8*8, 7, 7), c)
        box(UNDO, 1); label("UNDO", 80, 27)
        box(CLEAR, 1); label("CLEAR", 80, 43)
        for c in range(16):
            box((8+c*6, 94, 6, 12), c)
        py16.rect(wx+8+win["color"]*6, wy+94, 6, 12, 7)
        if win["confirm"]:
            box((8, 52, 100, 36), 1)
            label("CLEAR IMAGE?", 12, 57)
            box(YES, 8); label("YES", 16, 75)
            box(NO, 11); label("NO", 64, 75, 0)
    finally:
        py16.clip()
