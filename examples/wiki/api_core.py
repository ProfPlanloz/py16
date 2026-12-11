import py16

def draw():
    py16.cls(0)
    x = 128 + int(60 * py16.sin(py16.t() / 30))
    py16.circfill(x, 112, 6, 8)
    py16.text(str(int(py16.fps())), 4, 4)

def update():
    pass  # this example has no game logic

py16.run(update, draw)
