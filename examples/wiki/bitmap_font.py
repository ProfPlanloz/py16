"""Small custom bitmap font with integer scaling and fallback glyph."""

GLYPHS = {
    'P': ('1110', '1001', '1110', '1000', '1000'),
    'Y': ('1001', '1001', '0110', '0010', '0010'),
    '1': ('0110', '0010', '0010', '0010', '0111'),
    '6': ('0111', '1000', '1110', '1001', '0110'),
    ' ': ('0000',) * 5,
    '?': ('1110', '0001', '0110', '0000', '0100'),
}


def pixels(text, x, y, scale=1):
    if type(scale) is not int or not 1 <= scale <= 16:
        raise ValueError('scale 1..16')
    for i, ch in enumerate(text.upper()):
        for gy, row in enumerate(GLYPHS.get(ch, GLYPHS['?'])):
            for gx, v in enumerate(row):
                if v == '1':
                    yield x + (5 * i + gx) * scale, y + gy * scale, scale, scale


def main():
    import py16

    def draw():
        py16.cls(1)
        for x, y, w, h in pixels('PY16', 20, 80, 10):
            py16.rectfill(x, y, w, h, 10)
        py16.text('CUSTOM BITMAP FONT', 20, 150, 7)

    py16.run(lambda: None, draw)


if __name__ == '__main__':
    main()
