"""Pruebas independientes del juego, sin dependencias externas."""
import ast
import json
import struct
import unittest
import zlib
from pathlib import Path
from types import SimpleNamespace
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.physics import overlap, line, dda_line, midpoint_circle, raster_rule

class Surface:
    def __init__(self): self.pixels = set()
    def get_width(self): return 20
    def get_height(self): return 20
    def set_at(self, pos, color):
        assert all(0 <= n < 20 for n in pos)
        self.pixels.add(pos)

class Raster(unittest.TestCase):
    def check_line(self, fn, a, b, expected):
        s = Surface(); fn(s, a, b, 1); self.assertEqual(s.pixels, set(expected))
    def test_bresenham_horizontal(self): self.check_line(line,(2,3),(6,3),[(x,3) for x in range(2,7)])
    def test_bresenham_vertical(self): self.check_line(line,(3,6),(3,2),[(3,y) for y in range(2,7)])
    def test_bresenham_diagonal(self): self.check_line(line,(6,6),(2,2),[(x,x) for x in range(2,7)])
    def test_bresenham_clip(self): self.check_line(line,(-3,2),(2,2),[(x,2) for x in range(3)])
    def test_dda_horizontal(self): self.check_line(dda_line,(2,3),(6,3),[(x,3) for x in range(2,7)])
    def test_dda_inverse(self): self.check_line(dda_line,(6,3),(2,3),[(x,3) for x in range(2,7)])
    def test_dda_oblique(self): self.check_line(dda_line,(2,2),(6,4),[(2,2),(3,2),(4,3),(5,4),(6,4)])
    def test_dda_clip(self): self.check_line(dda_line,(-3,2),(2,2),[(x,2) for x in range(3)])
    def test_point(self):
        for fn in (line,dda_line): self.check_line(fn,(3,3),(3,3),[(3,3)])
    def test_circle_zero(self):
        s=Surface(); midpoint_circle(s,(10,10),0,1); self.assertEqual(s.pixels,{(10,10)})
    def test_circle_symmetry(self):
        s=Surface(); midpoint_circle(s,(10,10),4,1)
        self.assertTrue({(10,10),(6,10),(14,10),(10,6),(10,14)} <= s.pixels)
        for x,y in s.pixels:
            self.assertIn((20-x,y),s.pixels); self.assertIn((x,20-y),s.pixels); self.assertIn((y,x),s.pixels)
    def test_circle_clip(self):
        s=Surface(); midpoint_circle(s,(0,0),4,1); self.assertIn((0,0),s.pixels); self.assertIn((4,0),s.pixels)
    def test_width(self):
        s=Surface(); raster_rule(s,(2,4),(6,4),1,3,dda_line); self.assertEqual(s.pixels,{(x,y) for x in range(2,7) for y in range(3,6)})

class Collision(unittest.TestCase):
    def box(self,l,t,r,b): return SimpleNamespace(left=l,top=t,right=r,bottom=b)
    def test_overlap(self): self.assertTrue(overlap(self.box(0,0,10,10),self.box(5,5,15,15)))
    def test_separate(self): self.assertFalse(overlap(self.box(0,0,10,10),self.box(11,0,20,10)))
    def test_touch(self): self.assertFalse(overlap(self.box(0,0,10,10),self.box(10,0,20,10)))
    def test_inside(self): self.assertTrue(overlap(self.box(0,0,10,10),self.box(2,2,3,3)))
    def test_symmetry(self):
        a,b=self.box(0,0,10,10),self.box(5,5,15,15); self.assertEqual(overlap(a,b),overlap(b,a))

class Project(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.rooms={i:json.loads((ROOT/'niveles'/f'{i}.json').read_text(encoding='utf8')) for i in range(20)}
    def test_syntax(self):
        for f in [ROOT/'main.py',* (ROOT/'src').glob('*.py')]:
            with self.subTest(file=f.name): ast.parse(f.read_text(encoding='utf8'))
    def test_room_ids(self):
        for i,r in self.rooms.items(): self.assertEqual(i,r['id']); self.assertTrue(r['name']); self.assertIn(r['zone'],range(3))
    def test_platforms(self):
        for i,r in self.rooms.items():
            with self.subTest(room=i):
                self.assertGreater(r['width'],0); self.assertGreater(r['height'],0)
                for x,y,w,h in r['platforms']: self.assertGreater(w,0); self.assertGreater(h,0)
    def test_exit_targets(self):
        for r in self.rooms.values():
            for target in r['exits'].values(): self.assertIn(target,self.rooms)
    def test_reciprocal(self):
        opposite={'left':'right','right':'left','up':'down','down':'up'}
        for i,r in self.rooms.items():
            for direction,target in r['exits'].items():
                if i==19: continue # tutorial de salida unidireccional
                self.assertEqual(self.rooms[target]['exits'].get(opposite[direction]),i)
    def test_reachability(self):
        seen=set(); pending=[19]
        while pending:
            i=pending.pop()
            if i not in seen: seen.add(i); pending.extend(self.rooms[i]['exits'].values())
        self.assertEqual(seen,set(self.rooms))
    def test_world_images(self):
        for i in self.rooms: self.assertTrue((ROOT/'assets'/f'world_{i}.png').is_file(),i)
    def test_literal_assets(self):
        for f in (ROOT/'src').glob('*.py'):
            for n in ast.walk(ast.parse(f.read_text(encoding='utf8'))):
                if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith('assets/') and n.value.endswith('.png'):
                    self.assertTrue((ROOT/n.value).is_file(),n.value)
    def test_png_integrity(self):
        for f in (ROOT/'assets').rglob('*.png'):
            with self.subTest(file=f.name):
                with f.open('rb') as stream:
                    self.assertEqual(stream.read(8),b'\x89PNG\r\n\x1a\n'); end=False
                    while not end:
                        header=stream.read(8); self.assertEqual(len(header),8)
                        length,kind=struct.unpack('>I4s',header); data=stream.read(length); crc=stream.read(4)
                        self.assertEqual(len(data),length); self.assertEqual(len(crc),4)
                        self.assertEqual(zlib.crc32(kind+data)&0xffffffff,struct.unpack('>I',crc)[0]); end=kind==b'IEND'
    def test_music(self):
        with (ROOT/'assets/music/The_Edge.ogg').open('rb') as f: self.assertEqual(f.read(4),b'OggS')
    def test_records(self): self.assertIsInstance(json.loads((ROOT/'data/records.json').read_text()),list)
    def test_normal_progression(self):
        tree=ast.parse((ROOT/'src/game.py').read_text()); values=[n.value.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='TEST_ALL_SKILLS' for t in n.targets)]; self.assertEqual(values,[False])

if __name__=='__main__': unittest.main(verbosity=2)
