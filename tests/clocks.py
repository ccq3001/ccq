#!/usr/bin/env python3
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from tester import Tester
import ccq

p=ccq.Wheel(d=60,width=10, hub_d=20, hub_length=15, hub_offset=-2,
            recess_d=55,recess=3, recess_bottom=2,
            bore_d=7, dist=2,
            n_spokes=5, spokes_id=20,spokes_od=55,spokes_width=3)
Tester("Wheel1", p, 11)

sq=ccq.Box(80,80,10)
sq._width=10
sq._d=60
sq._mainaxis=ccq.Line(ccq.Vec(40,40,0), ccq.Vec(0.1,0,1))
p=ccq.Wheel(obj=sq, hub_d=20, hub_length=15, hub_offset=-2,
            recess_d=55,recess=3, recess_bottom=2,
            bore_d=5, dist=2,
            n_spokes=5, spokes_id=20,spokes_od=55,spokes_width=3,spokes_fillet=5)
Tester("Wheel2", p, 11)

c=ccq.RollerClutch(40)
Tester("RollerClutch", c, 7)

Tester.run()
