import unittest
import json
from pathlib import Path
from motion import type04, typekit, project, render
from PIL import Image
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
class Type04(unittest.TestCase):
    def test_registry_no_duplicate_recipe(self):
        self.assertEqual(len(type04.REGISTRY),25)
        self.assertEqual(len(set((r["layout"],r["motion"],r["material"]) for r in type04.REGISTRY.values())),25)
        self.assertEqual(json.loads((ROOT/"site/typography/registry.json").read_text()),json.loads(json.dumps(type04.REGISTRY)))
    def test_glyph_and_timing(self):
        for id in type04.REGISTRY:
            c=dict(typography=id,text="Өө Үү Ёё — Hello!",start=0,end=3,word_times=[0,.3,.6,1,1.3])
            # Dash is counted as a supplied token.
            early=type04.draw(480,270,c,0.2,{})
            late=type04.draw(480,270,c,2,{})
            self.assertTrue(late.getbbox(),id)
            self.assertNotEqual(early.tobytes(),late.tobytes(),id)
    def test_directing_no_repeat(self):
        a=type04.choose("ӨӨРИЙН ЗАМ",list(type04.REGISTRY),.9,"underground")
        b=type04.choose("ӨӨРИЙН ЗАМ",list(type04.REGISTRY),.9,"underground",recent=[a])
        self.assertNotEqual(a,b)
    def test_all_timelines(self):
        for f in (ROOT/"examples/edit04").glob("*.json"):
            project.read(f)
    def test_spatial_occlusion(self):
        p,root=project.read(ROOT/"examples/edit04/wall-monument-demo.json")
        p["width"],p["height"]=480,270
        c=render.prepare(p,root,None); img=render.frame(p,1.6,None,c);render.close_cache(c)
        self.assertEqual(img.size,(480,270))
        # The center of the person remains equal to the original source.
        bg=p.copy();bg["clips"]=[p["clips"][0]]
        c=render.prepare(bg,root,None);orig=render.frame(bg,1.6,None,c);render.close_cache(c)
        self.assertLess(np.abs(np.array(img,dtype=float)[160:200,225:255]-np.array(orig,dtype=float)[160:200,225:255]).mean(),1)
