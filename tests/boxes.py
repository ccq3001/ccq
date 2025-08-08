#!/usr/bin/env python3
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from tester import Tester
import ccq

b=ccq.SlidingCover(20,10,10,thick=1.5).noise()
Tester("SlidingBox", b, 17);

Tester.run()
