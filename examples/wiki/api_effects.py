import py16

def draw():
    py16.cls(0)
    py16.rectfill(20, 80, 180, 90, 12)
    offsets = py16.scanline_wave(py16.t(), amplitude=4, y_start=80)
    py16.scanline_apply(offsets, wrap=False)
    py16.text("WAVE", 8, 8)

def update():
    pass  # this example has no game logic

py16.run(update, draw)
