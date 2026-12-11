import py16

def draw():
    py16.cls(0)
    py16.rect(8, 8, 240, 208, 7)
    py16.rectfill(24, 40, 80, 40, 12)
    py16.circfill(150, 100, 20, 8)
    py16.blend_mode("alpha", 100)
    py16.rectfill(135, 85, 50, 40, 10)
    py16.blend_mode()
    py16.text("PY16", 16, 16)

def update():
    pass  # this example has no game logic

py16.run(update, draw)
