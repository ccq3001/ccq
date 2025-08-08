#!/usr/bin/env python3
import sys
import os
import math
import json
import unittest
import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

import ccq

class TestPoints(unittest.TestCase):
    def test_points(self):
        b=ccq.Box(10,10,10)
        self.assertEqual(b._point("xyz"), ccq.Vec(0,0,0))
        self.assertEqual(b._point("c"), ccq.Vec(5,5,5))
        self.assertEqual(b._point("XYZ"), ccq.Vec(10,10,10))

        b._translate(1,2,3)
        self.assertEqual(b._point("xyz"), ccq.Vec(0,0,0))
        self.assertEqual(b._point("c"), ccq.Vec(5,5,5))
        self.assertEqual(b._point("XYZ"), ccq.Vec(10,10,10))
        self.assertEqual(b.point("xyz"), ccq.Vec(1,2,3))
        self.assertEqual(b.point("c"), ccq.Vec(6,7,8))
        self.assertEqual(b.point("XYZ"), ccq.Vec(11,12,13))
        self.assertEqual(b.point("xyz",parents=[]), ccq.Vec(1,2,3))
        self.assertEqual(b.point("c",parents=[]), ccq.Vec(6,7,8))
        self.assertEqual(b.point("XYZ",parents=[]), ccq.Vec(11,12,13))

        b2=ccq.Box(3,3,3)
        u=b+b2
        self.assertEqual(b._point("xyz"), ccq.Vec(0,0,0))
        self.assertEqual(b._point("c"), ccq.Vec(5,5,5))
        self.assertEqual(b._point("XYZ"), ccq.Vec(10,10,10))
        self.assertEqual(b.point("xyz"), ccq.Vec(1,2,3))
        self.assertEqual(b.point("c"), ccq.Vec(6,7,8))
        self.assertEqual(b.point("XYZ"), ccq.Vec(11,12,13))

        self.assertEqual(u._point("xyz"), ccq.Vec(0,0,0))
        self.assertEqual(u._point("c"), ccq.Vec(5.5,6,6.5))
        self.assertEqual(u._point("XYZ"), ccq.Vec(11,12,13))
        self.assertEqual(u.point("xyz"), ccq.Vec(0,0,0))
        self.assertEqual(u.point("c"), ccq.Vec(5.5,6,6.5))
        self.assertEqual(u.point("XYZ"), ccq.Vec(11,12,13))

        # limit the chain to just self
        self.assertEqual(b.point("xyz",parents=[]), ccq.Vec(1,2,3))
        self.assertEqual(b.point("c",parents=[]), ccq.Vec(6,7,8))
        self.assertEqual(b.point("XYZ",parents=[]), ccq.Vec(11,12,13))

        u._translate(ccq.Vec(1,0,0))
        self.assertEqual(u._point("xyz"), ccq.Vec(0,0,0))
        self.assertEqual(u._point("c"), ccq.Vec(5.5,6,6.5))
        self.assertEqual(u._point("XYZ"), ccq.Vec(11,12,13))
        self.assertEqual(u.point("xyz"), ccq.Vec(1,0,0))
        self.assertEqual(u.point("c"), ccq.Vec(6.5,6,6.5))
        self.assertEqual(u.point("XYZ"), ccq.Vec(12,12,13))


if __name__ == '__main__':
    unittest.main()
