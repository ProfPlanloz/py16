"""Synthetic day/night cycle and rain; not a real weather service."""

import math


def daylight(frame):
    return (1 + math.sin(2 * math.pi * (frame % 1200) / 1200)) / 2


def main():
    import py16

    frame = 0
    rain = True
    emitter = None

    def init():
        nonlocal emitter
        emitter = py16.Emitter(
            x=128, y=0, rate=4, life=50, vx=-1, vy=5, vx_var=0.5, color=12, size=1
        )

    def update():
        nonlocal frame, rain
        frame += 1
        if py16.btnp('z'):
            rain = not rain
        emitter.emit = rain
        emitter.x = (frame * 47) % 256
        emitter.update()
        py16.particles_update()

    def draw():
        light = daylight(frame)
        py16.cls(12 if light > 0.5 else 1)
        py16.circfill(
            32 + int((frame % 1200) * 192 / 1200), 40, 10, 10 if light > 0.5 else 6
        )
        py16.rectfill(0, 145, 256, 79, 3 if light > 0.5 else 5)
        py16.particles_draw()
        py16.text(f'RAIN {rain}  Z: TOGGLE', 4, 4, 7)
        py16.text(f'PARTICLES {py16.particles_count()}', 4, 12, 7)

    py16.run(update, draw, init)


if __name__ == '__main__':
    main()
