#!/usr/bin/env python3

import sys
import os
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

import ccq



class TestEval(unittest.TestCase):
    def test_simple(self):
        self.assertEqual( ccq.eval_math("3+4+5"), 12)
        self.assertEqual( ccq.eval_math("3+a",{ "a":44 }), 47)
        self.assertEqual( ccq.eval_math("3+a",{ "a":"b+4", "b":10 }), 17)

    def test_render(self):
        render=ccq.Render(clearance=[
            0.05, # CLEARANCE
            0.0,  # PRECISE
            0.025,  # TIGHT
            0.1,  # AXIS
            0.15, # SCREW
            0.18,  # HORIZONTAL
            "LAYER",  # VERTICAL
            ], filament="TPA", firstlayer=0.3, layerheight=0.2, nozzle=0.3)

        self.assertAlmostEqual( render.eval("VERTICAL+AXIS"), 0.3)
        

if __name__ == '__main__':
    unittest.main()
