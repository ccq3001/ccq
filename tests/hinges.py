#!/usr/bin/env python3
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from tester import Tester
import ccq

b=ccq.BarrelHinge(id=4, od=6, thick1=1.5,thick2=1,width=40, delta1=5,len=10)
Tester("BarrelHinge", b, 16);

b=ccq.BarrelHinge(id=4, od=6, thick1=1.5,thick2=1,width=60, len=10, angle=330, maxangle=330, delta1=0, delta2=5)
Tester("BarrelHingeFold", b, 22);

Tester.run()
