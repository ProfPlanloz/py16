import py16
positions = [64, 64]

def update():
    for i in range(2):
        if py16.btn('left', player=i+1): positions[i] -= 2
        if py16.btn('right', player=i+1): positions[i] += 2
        positions[i] = max(4, min(123, positions[i]))

def draw():
    py16.split_layout("horizontal")
    for i in range(2):
        py16.viewport(i+1)
        py16.camera()
        py16.cls(0)
        x, y = py16.viewport_local(positions[i], 100)
        py16.circfill(x, y, 4, 8+i)
        x, y = py16.viewport_local(4, 4)
        py16.text(f"P{i+1}", x, y)
    py16.viewport(0)
    py16.camera()
    py16.line(128, 0, 128, 223, 7)

py16.run(update, draw)
