"""Run with python -m unittest -v test_wiki_examples from examples/wiki. No Pygame required."""
import io
import json
from collections import deque
from queue import Queue
import unittest
import wiki_pixel_app as pixel
import wiki_network_app as network
import procedural_maze as maze
import physics_lab as physics
import minimax_game as ai
import localized_game as loc


class WikiTests(unittest.TestCase):
    def test_pixel_stroke_undo(self):
        a, b = {}, {}
        pixel.init(a); pixel.init(b)
        pixel.update(a, 8, 24, True, False, True)
        pixel.update(a, 16, 24, False, False, True)
        pixel.update(a, 16, 24, False, False, False)
        self.assertEqual(a['pixels'][:2], [8, 8])
        self.assertEqual(b['pixels'][:2], [0, 0])
        self.assertEqual(len(a['history']), 1)
        pixel.update(a, 76, 24, True, False, True)
        self.assertEqual(a['pixels'], [0]*64)

    def test_pixel_confirmation(self):
        a = {}; pixel.init(a)
        a['pixels'][0] = 9
        pixel.update(a, 76, 40, True, False, True)
        pixel.update(a, 60, 72, True, False, True)
        self.assertEqual(a['pixels'][0], 9)
        pixel.update(a, 76, 40, True, False, True)
        pixel.update(a, 12, 72, True, False, True)
        self.assertEqual(a['pixels'][0], 0)
        pixel.update(a, 76, 24, True, False, True)
        self.assertEqual(a['pixels'][0], 9)

    def test_network_success(self):
        def opener(req, timeout):
            self.assertEqual(req.full_url, network.URL)
            self.assertEqual(timeout, 5)
            return io.BytesIO(json.dumps({'full_name': 'ProfPlanloz/py16'}).encode())
        self.assertEqual(network.fetch_repo(opener), 'PY16 REPO FOUND')

    def test_network_bad_data(self):
        for data in [b'not json', b'[]', b'{}', b' '*65537]:
            with self.subTest(data=data[:15]), self.assertRaises(ValueError):
                network.fetch_repo(lambda req, timeout: io.BytesIO(data))

    def test_network_worker_and_queue(self):
        a = {}; network.init(a)
        def fail(): raise TimeoutError()
        network.worker(a['out'], fail)
        a['busy'] = True
        network.update(a, 0, 0, False, False, False)
        self.assertFalse(a['busy'])
        self.assertEqual(a['message'], 'NETWORK ERROR')

    def test_maze_reproducibility_and_reachability(self):
        for seed in range(20):
            grid = maze.generate(seed)
            self.assertEqual(grid, maze.generate(seed))
            seen = {maze.START}; q = deque(seen)
            while q:
                x,y = q.popleft()
                for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
                    nx,ny = x+dx,y+dy
                    if (0 <= nx < maze.W and 0 <= ny < maze.H and
                        grid[ny][nx] == 0 and (nx,ny) not in seen):
                        seen.add((nx,ny)); q.append((nx,ny))
            self.assertIn(maze.EXIT, seen)
            self.assertEqual(len(seen), sum(row.count(0) for row in grid))
            self.assertTrue(all(grid[0]) and all(grid[-1]))
            self.assertTrue(all(row[0] and row[-1] for row in grid))
        self.assertNotEqual(maze.generate(0), maze.generate(1))

    def test_physics_bounds(self):
        state = (128., 30., 100., -100.)
        for _ in range(2000):
            state = physics.step(*state)
            x,y,vx,vy = state
            self.assertTrue(physics.R <= x <= physics.W-physics.R)
            self.assertTrue(physics.R <= y <= physics.H-physics.R)
            self.assertLessEqual(max(abs(vx),abs(vy)), 32)
        self.assertLess(physics.step(250,40,20,0)[2],0)

    def test_ai_never_loses(self):
        def visit(board):
            self.assertNotEqual(ai.winner(board), 1)
            if ai.winner(board) or 0 not in board: return
            for i, v in enumerate(board):
                if v: continue
                b = board[:i]+(1,)+board[i+1:]
                self.assertNotEqual(ai.winner(b), 1)
                j = ai.best_move(b)
                if j is not None:
                    self.assertEqual(b[j], 0)
                    visit(b[:j]+(-1,)+b[j+1:])
        visit((0,)*9)

    def test_locale(self):
        self.assertEqual(loc.tr('de','points',n=5),'PUNKTE: 5')
        self.assertEqual(loc.tr('unknown','points',n=2),'SCORE: 2')
        self.assertEqual(loc.tr('en','missing'),'missing')
        self.assertEqual(set(loc.MESSAGES['en']),set(loc.MESSAGES['de']))


if __name__ == '__main__':
    unittest.main()
