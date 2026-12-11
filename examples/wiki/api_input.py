import py16
x = 100

def update():
    global x
    if py16.btn('left', player=1): x -= 2
    if py16.btn('right', player=1): x += 2
    x = max(0, min(248, x))
    if py16.btnp('z', player=1): py16.tone(440, 100)

def draw():
    py16.cls(0)
    py16.rectfill(x, 100, 8, 8, 8)

py16.run(update, draw)
