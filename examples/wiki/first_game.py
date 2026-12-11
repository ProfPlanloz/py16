import py16

x, y = 124, 108

def init():
    global x, y
    x, y = 124, 108

def update():
    global x, y
    if py16.btn('left'):
        x -= 1
    if py16.btn('right'):
        x += 1
    if py16.btn('up'):
        y -= 1
    if py16.btn('down'):
        y += 1
    x = max(0, min(248, x))
    y = max(0, min(216, y))

def draw():
    py16.cls(0)
    py16.rectfill(x, y, 8, 8, 11)
    py16.text('PY16', 4, 4, 7)

py16.run(update, draw, init)
