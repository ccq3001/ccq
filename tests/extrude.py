#!/usr/bin/env python
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from tester import Tester
import ccq

p=ccq.RegPolygon(3,start=0,end=None,r=10,h=20,wedge=True, rot=-0.5,angle=180).color("green");
b=p
for i in range(20):
    pos=p.point(0.5,(i+0.5)/20)
    b+=ccq.Sphere(1).translate(pos).translate(0,0,i).color("red")
    pos=p.point(2,(i+0.5)/20)
    b+=ccq.Sphere(1).translate(pos).translate(0,0,i).color("blue")
s=b.shape(ccq.Render())

Tester("Polygon3", b, 3);

p=ccq.IrregularPolygon([0,120,140,270],r=10,h=20, angle=30)
Tester("Irregular", p, 2);

Tester.run()
