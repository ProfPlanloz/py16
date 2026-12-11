"""Tic-tac-toe with a deterministic minimax opponent, no online AI."""
from functools import lru_cache
LINES = ((0,1,2),(3,4,5),(6,7,8),(0,3,6),
         (1,4,7),(2,5,8),(0,4,8),(2,4,6))


def winner(board):
    for a,b,c in LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    return 0


@lru_cache(maxsize=20000)
def minimax(board, turn):
    w = winner(board)
    if w or 0 not in board:
        return w
    scores = [minimax(board[:i]+(turn,)+board[i+1:], -turn)
              for i, v in enumerate(board) if v == 0]
    return max(scores) if turn == 1 else min(scores)


def best_move(board):
    choices = [i for i,v in enumerate(board) if not v]
    if winner(board) or not choices:
        return None
    return min(choices, key=lambda i:
               minimax(board[:i]+(-1,)+board[i+1:], 1))


board = (0,)*9
cursor = 0


def init():
    global board, cursor
    board, cursor = (0,)*9, 0


def update():
    import py16
    global board, cursor
    if py16.btnp('x'):
        init()
        return
    if winner(board) or 0 not in board:
        return
    if py16.btnp('left'): cursor = (cursor//3)*3 + (cursor-1)%3
    if py16.btnp('right'): cursor = (cursor//3)*3 + (cursor+1)%3
    if py16.btnp('up'): cursor = (cursor-3)%9
    if py16.btnp('down'): cursor = (cursor+3)%9
    if py16.btnp('z') and board[cursor] == 0:
        board = board[:cursor]+(1,)+board[cursor+1:]
        i = best_move(board)
        if i is not None:
            board = board[:i]+(-1,)+board[i+1:]


def draw():
    import py16
    py16.cls(0)
    for i, v in enumerate(board):
        x, y = 53+i%3*50, 24+i//3*50
        py16.rect(x, y, 48, 48, 10 if i == cursor else 5)
        if v == 1:
            py16.line(x+10,y+10,x+38,y+38,8)
            py16.line(x+38,y+10,x+10,y+38,8)
        elif v == -1:
            py16.circ(x+24,y+24,14,12)
    w = winner(board)
    msg = 'WIN' if w == 1 else 'LOSS' if w == -1 else 'DRAW' if 0 not in board else 'YOUR TURN'
    py16.text(msg, 53, 185, 7)
    py16.text('ARROWS: SELECT  Z: PLAY  X: RESET', 4, 208, 7)


if __name__ == '__main__':
    import py16
    py16.run(update, draw, init)
