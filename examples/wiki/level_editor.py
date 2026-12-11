"""Standalone level editor for a deliberately custom JSON format."""

import json
from pathlib import Path

W, H = 32, 24
PATH = Path('wiki_level.json')


def validate(data):
    if (
        not isinstance(data, dict)
        or data.get('format') != 'PY16_WIKI_LEVEL'
        or data.get('version') != 1
    ):
        raise ValueError('invalid level format')
    rows = data.get('rows')
    if (
        not isinstance(rows, list)
        or len(rows) != H
        or any(not isinstance(r, list) or len(r) != W for r in rows)
    ):
        raise ValueError('invalid grid size')
    if any(type(v) is not int or not 0 <= v <= 3 for r in rows for v in r):
        raise ValueError('invalid tile')
    return [r[:] for r in rows]


def save(rows, path=PATH):
    data = {'format': 'PY16_WIKI_LEVEL', 'version': 1, 'rows': rows}
    validate(data)
    # Exclusive creation: never overwrite an existing level.
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(data, f)


def load(path=PATH):
    with Path(path).open('rb') as f:
        raw = f.read(16385)
    if len(raw) > 16384:
        raise ValueError('level too large')
    return validate(json.loads(raw))


def main():
    import py16

    rows = [[0] * W for _ in range(H)]
    tile = 1
    msg = 'Z: TILE  X: SAVE  A: LOAD'

    def update():
        nonlocal rows, tile, msg
        if py16.btnp('z'):
            tile = tile % 3 + 1
        x, y = py16.mouse_x() // 8, py16.mouse_y() // 8
        if 0 <= x < W and 0 <= y < H:
            if py16.mouse_btn(0):
                rows[y][x] = tile
            elif py16.mouse_btn(2):
                rows[y][x] = 0
        try:
            if py16.btnp('x'):
                save(rows)
                msg = 'SAVED (NO OVERWRITE)'
            if py16.btnp('a'):
                rows = load()
                msg = 'LOADED'
        except (OSError, ValueError):
            msg = 'FILE ERROR / ALREADY EXISTS'

    def draw():
        py16.cls(0)
        for y, r in enumerate(rows):
            for x, v in enumerate(r):
                py16.rectfill(x * 8, y * 8, 8, 8, (1, 3, 5, 12)[v])
                py16.rect(x * 8, y * 8, 8, 8, 0)
        py16.text(f'TILE {tile}  {msg}', 4, 200, 7)

    py16.run(update, draw)


if __name__ == '__main__':
    main()
