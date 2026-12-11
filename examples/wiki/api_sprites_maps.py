import py16

def init():
    for y in range(8):
        for x in range(8):
            py16.sset(8+x, y, 11)
    py16.fset(1, 0, True)
    for x in range(32):
        py16.mset(x, 20, 1, layer=0)

def draw():
    py16.cls(0)
    py16.draw_map(0, 0, 0, 0, 32, 28, layer=0)

def update():
    pass  # this example has no game logic

py16.run(update, draw, init)
