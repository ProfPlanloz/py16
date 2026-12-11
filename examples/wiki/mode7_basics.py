import py16

def init():
    for y in range(8):
        for x in range(8):
            py16.sset(8+x, y, 11 if (x+y)%2 else 3)
            py16.sset(16+x, y, 5)
    for y in range(128):
        for x in range(128):
            py16.mset(x, y, 2 if (x//4+y//4)%2 else 1)

def draw():
    py16.cls(12)
    py16.mode7(512, 512, py16.t()/100,
               horizon_y=64, sky_color=12)
    py16.text("MODE 7", 8, 8, 7)

def update():
    pass  # this example has no game logic

py16.run(update, draw, init)
