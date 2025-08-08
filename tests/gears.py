#!/usr/bin/env python3
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from tester import Tester
import ccq


delta=70

b=ccq.SpurGear(module=1.0, teeth_number=29, width=16.0, helix_angle=40, pressure_angle=20, chamfer=0.5)
Tester("SpurGear1", b.color("red"), 1);

b=ccq.SpurGear( module=1.0, teeth_number=42, width=8.0,
    helix_angle=35.0, bore_d=5.0, chamfer=0.5,
    hub_d=12.0, hub_length=5.0,
    recess_d=36.0, recess=3.0, 
    n_spokes=5, spoke_width=3.0, spokes_od=32.0, spokes_id=16.0,
    spoke_fillet=1.0, missing_teeth=((0,3))).translate(delta,0,0)
Tester("SpurGear2", b.color("blue"), 1);

b=ccq.HerringboneGear(module=1, teeth_number=59, width=15.0, helix_angle=40,
                      pressure_angle=20).translate(0,delta,0)
Tester("HerringboneGear", b.color("green"), 1);

b=ccq.WormGear(module=1.0, lead_angle=7.0, n_threads=2, length=60).translate(delta,delta,0)
Tester("WormGear", b.color("yellow"), 1);

b=ccq.CrossedHelicalGear(module=1, teeth_number=23, width=12.0, helix_angle=31.0,
                         bore_d=3.0, chamfer=0.5, hub_d=8.0, hub_length=2.0,
                         recess_d=17.0, recess=2.0).translate(-delta,0,0)
Tester("CrossedHelicalGear", b.color("magenta"), 1);
b=ccq.CrossedGearPair(module=1.0,
    gear1_teeth_number=19, gear2_teeth_number=19,
    gear1_width=16.0, gear2_width=40.0,
    gear1_helix_angle=40.0, shaft_angle=90.0,
    bore_d=16.0, chamfer=1.0).translate(-delta,-delta,0)
Tester("CrossedGearPair", b.color("cyan"), 1);

b = ccq.BevelGearPair(module=2.0, gear_teeth=23, pinion_teeth=14,
                            face_width=12.0, axis_angle=90.0, bore_d=12.0,
                            pinion_build_args={'bore_d': 8.0}).translate(delta,-delta,0)
Tester("BevelGearPair", b.color("brown"), 1);
b = ccq.HyperbolicGear(module=2.0, teeth_number=13, width=60.0,
                       twist_angle=42.0).translate(-delta,delta,0)
Tester("HyperbolicGear", b.color("gray"), 1);

b = ccq.HyperbolicGearPair(module=2.0, gear1_teeth_number=13, width=60.0,
                shaft_angle=42.0, gear2_teeth_number=13,
                bore_d=8.0, chamfer=(4.0, 8.0)).translate(0,-delta,0)
Tester("HyperbolicGearPair", b.color("white"), 1);

b = ccq.BevelGear(module=2.0, teeth_number=23, cone_angle=60.0, face_width=12.0).translate(2*delta,0,0)
Tester("BevelGear", b.color("gold"), 1);

b = ccq.RackGear(module=2.0, length=140.0, width=10.0, height=20.0, helix_angle=-30.0).translate(2*delta,-delta,0)
Tester("RackGear", b.color("violet"), 1);

b=ccq.HerringboneRackGear(module=2.0, length=140.0, width=10.0, height=20.,helix_angle=-30.0).translate(2*delta,delta,0)
Tester("HerringboneRackGear", b.color("yellow3"), 1);

b=ccq.RingGear(module=1.0, teeth_number=32, width=8.0, rim_width=3.0, helix_angle=30.0).translate(0,2*delta,0)
Tester("RingGear", b.color("tan"), 1);
b=ccq.HerringboneRingGear(module=1.0, teeth_number=32, width=8.0,rim_width=3.0, helix_angle=30.0).translate(delta,2*delta,0)
Tester("HerringboneRingGear", b.color("turquoise"), 1);
b=ccq.PlanetaryGearset(module=1.0,sun_teeth_number=12, planet_teeth_number=18, width=10.0, rim_width=3.0, n_planets=3,bore_d=6.0).translate(-delta,2*delta,0)
Tester("PlanetaryGearset", b.color("purple"), 1);

b=ccq.HerringbonePlanetaryGearset(module=2.0,
                                       sun_teeth_number=13,
                                       planet_teeth_number=7,
                                       width=10.0, rim_width=1.0, n_planets=5,
                                       helix_angle=30.0,
                            # Set backlash and clearance for 3d-prinatability
                                       backlash=0.3, clearance=0.2,
                                       bore_d=4.0,
                            # build args could be set for sun/planets separately
                                       sun_build_args={'bore_d': 15.0}).translate(2*delta,2*delta,0)

Tester("HerringbonePlanetaryGearset", b.color("honeydew"), 1);

Tester.run()
