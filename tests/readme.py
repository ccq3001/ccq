#!/usr/bin/env python3
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from tester import Tester
import ccq



# movig objects by using the full transformation of another object
c=ccq.Cylinder(d=2,h=20)
b=ccq.Box(3,3,1,center=True)
plug=b+c
plug._translate(3,10,8)._rotate_x(160)._translate(-9,12,15)
h=c.as_hole(0.2)  # create the hole for the cylinder
h=c.mtx_transform()*h # and transform it the same way as the cylinder
pl=ccq.Box(20,20,1,center=True)
Tester("mtx_transform", plug+(pl-h), 9)

# movig objects to the start of a layer
b=ccq.Box(2,2,2).translate(0.09,0.09,0.09)
b._layer_norm[ccq.Vec(0,0,1)]=0
b._layer_norm[ccq.Vec(0,1,0)]=0
b._layer_norm[ccq.Vec(1,0,0)]=0
p=ccq.Box(1,1,0.2)._translate(-0.2,-0.2,-0.2)
p+=ccq.Box(0.2,1,1)._translate(-0.2,-0.2,-0.2)
p+=ccq.Box(1,0.2,1)._translate(-0.2,-0.2,-0.2)
r=(b+p)._rotate_z(90)
Tester("layer", r, 4)

# using points, planes and axis
c1=ccq.Cylinder(d=2,h=20,center=True)
c2=c1.rotate_x(90)
c3=c1.rotate_y(90)
cc=(c1+c2+c3)._rotate_v1v2(ccq.Vec(0,0,1),ccq.Vec(1,1,0))


Tester.run()

