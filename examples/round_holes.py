#!/usr/bin/env python3

import sys
import time
import os
import math

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
import ccq

c=ccq.Box(30,30,30,center=True)
h=ccq.RoundHole(r=5,h=50)._translate(0,0,-25)

c-=h


ccq.Project("Horizontal", c.rotate_y(90))

# original box
c=ccq.Box(30,15,30)
# make sure the bottom of the box is aligned to a layer, if the
# render vertical is pointing up
#c._layer_norm[ccq.Vec(0,0,1)]=0

# create a round hole, vertically, and move it so that the bottom and 
# so one side of the box. The hole must be aligned at the bottom with the 
# cube for this feature to work, but can extend above the cube.

h=ccq.RoundHole(r=5,h=c._z+1, cutout=0, cutout_top=0
                )._translate_to("z",c.point("Yz"))
h._show=True  # make the hole visible
c-=h

# delibaratly move the box slighlty away from the layer
# (default layer height is 0.2)
c._translate(0,0,0.09)

# Create a "table" that is one layer high, to show the
# placement of the box
table=ccq.Box(30,30,0.2, color="green")._translate(15,0,0)

ccq.Project("Vertical", c+table)

ccq.Project.run()
