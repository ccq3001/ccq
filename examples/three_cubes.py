#!/usr/bin/env python3

import sys
import os
import traceback

sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
import ccq

c1=ccq.Box(10,10,10, color="green")
c2=ccq.Box(c1._x*2,c1._y*2,c1._z*2, color="red")
c3=ccq.Box(c1._x*3,c1._y*3,c1._z*3, color="blue")

# now move the bottom center of c2 to the 
# top center of c1
c1._translate((c2._x-c1._x)/2,(c2._y-c1._y)/2,c2._z);
c1_2=c1+c2
c1_2._translate((c3._x-c2._x)/2,(c3._y-c2._y)/2,c3._z);
c1_2_3=c1_2+c3

# render the three cubes
ccq.Project("Three_Cubes", c1_2_3)

ccq.Project.run()
