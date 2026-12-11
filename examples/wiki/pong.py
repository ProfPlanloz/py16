import py16
W, H = 256, 224
left = right = 0
bx = by = vx = vy = 0
score = [0, 0]

def serve(direction):
    global bx, by, vx, vy
    bx, by, vx, vy = 126, 110, direction * 2, 1

def init():
    global left, right, score
    left = right = 96
    score = [0, 0]
    serve(1)

def update():
    global left, right, bx, by, vx, vy
    if max(score) >= 5:
        if py16.btnp('enter'):
            init()
        return
    left = max(0, min(H-32, left + 3*(py16.btn('s')-py16.btn('w'))))
    right = max(0, min(H-32, right + 3*(py16.btn('down')-py16.btn('up'))))
    bx += vx
    by += vy
    if by <= 0 or by >= H-4:
        by = max(0, min(H-4, by))
        vy = -vy
    if vx < 0 and bx <= 12 and bx+4 >= 8 and by+4 > left and by < left+32:
        bx, vx = 12, abs(vx)
        py16.tone(440, 50)
    if vx > 0 and bx+4 >= 244 and bx <= 248 and by+4 > right and by < right+32:
        bx, vx = 240, -abs(vx)
        py16.tone(440, 50)
    if bx+4 < 0:
        score[1] += 1
        serve(-1)
    elif bx > W:
        score[0] += 1
        serve(1)

def draw():
    py16.cls(0)
    for y in range(0, H, 12):
        py16.rectfill(127, y, 2, 6, 5)
    py16.rectfill(8, left, 4, 32, 7)
    py16.rectfill(244, right, 4, 32, 7)
    py16.rectfill(bx, by, 4, 4, 10)
    py16.text(str(score[0]), 104, 8)
    py16.text(str(score[1]), 148, 8)
    if max(score) >= 5:
        winner = 'LEFT' if score[0] >= 5 else 'RIGHT'
        py16.text(winner + ' WINS! ENTER: RESTART', 76, 104)

if __name__ == '__main__':
    py16.run(update, draw, init)
