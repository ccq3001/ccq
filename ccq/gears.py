# CCQ 
# Copyright (C) 2025 CCQ @ Mensus.net
#
#  This program is free software; you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation; either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with this program; if not, write to the Free Software
#  Foundation, Inc., 59 Temple Place, Suite 330, Boston, MA  02111-1307  USA
#

import numpy as np
import json
import math

from .shape3d import CCP_Object
from .geom import Vec, Line
from .spinner import Spinner
from cq_gears import SpurGear as SpurGear_cq
from cq_gears import HerringboneGear as HerringboneGear_cq
from cq_gears import CrossedHelicalGear as CrossedHelicalGear_cq
from cq_gears import Worm as WormGear_cq
from cq_gears import CrossedGearPair as CrossedGearPair_cq
from cq_gears import HyperbolicGear as HyperbolicGear_cq
from cq_gears import HyperbolicGearPair as HyperbolicGearPair_cq
from cq_gears import BevelGear as BevelGear_cq
from cq_gears import BevelGearPair as BevelGearPair_cq
from cq_gears import RackGear as RackGear_cq
from cq_gears import HerringboneRackGear as HerringboneRackGear_cq
from cq_gears import RingGear as RingGear_cq
from cq_gears import HerringboneRingGear as HerringboneRingGear_cq
from cq_gears import PlanetaryGearset as PlanetaryGearset_cq
from cq_gears import HerringbonePlanetaryGearset as HerringbonePlanetaryGearset_cq

# list of generic attribites:
# bore_d: diameter of center hole
# hub_d : diameter of hub (should be > bore_d) 
# hub_length: length of hub
# missing_teeth: number of missing teeth
# recess_d: diameter of recess
# recess:  depth of recess
# n_spokes: numer of spokes
# spoke_width: spokes witdh
# spoke_fillet=fillet radius for spokes
# spokes_id: spokes inner diameter
# spokes_od: spokes outer diameter
# chamfer: top and bottom teeth
# chamfer_top: only top teeth
# chamfer_bottom: only bottom teeth

# typical pressuare angles:
# 25: strong teeth, triangular shaped, higher backlash, for trnasfering large torques
# 20
# 14.5: weaker, less backlash, lower radial force, for precise positioning applications
# modules: smaller for more teeht, less noise, lower backlash, weaker
# backlash: distane beteween teeth, 0 for perfect gear, 0.1 or so makes more sense usually
# pitch diameter PD=module*teeth, 
# distance between shafts: d=1/2 * module*(theet1+teeth2)
# clearance: deducted from diameter of the gear
class Gear(Spinner):
    def __init__(self, d=None, r=None, width=1, axis=Line(Vec(0,0,0), Vec(0,0,1)), **kwargs):
        super().__init__(d=d, r=r, width=width, axis=axis, **kwargs)

class SpurGear(Gear):
    def __init__(self, module, teeth_number, width,
                 pressure_angle=20.0, helix_angle=0.0, clearance=0.0,
                 backlash=0.0, **kwargs):
        d = module * teeth_number
        axis = Line(Vec(0,0,0), Vec(0,0,1))
        super().__init__(d=d, axis=axis, module=module, teeth_number=teeth_number, width=width,
                            pressure_angle=pressure_angle, helix_angle=helix_angle,
                            clearance=clearance, backlash=backlash, **kwargs)

    def _base_shape(self,render):
        return SpurGear_cq(**self.kwargs).build()


class HerringboneGear(Spinner):
    def __init__(self, module, teeth_number, width,
                 pressure_angle=20.0, helix_angle=0.0, clearance=0.0,
                 backlash=0.0, **kwargs):
        d = module * teeth_number
        axis = Line(Vec(0,0,0), Vec(0,0,1))
        super().__init__(d=d, axis=axis, module=module, teeth_number=teeth_number, width=width,
                            pressure_angle=pressure_angle, helix_angle=helix_angle,
                            clearance=clearance, backlash=backlash, **kwargs)

    def _base_shape(self,render):
        return HerringboneGear_cq(**self.kwargs).build()

class WormGear(Spinner):
    def __init__(self, module, lead_angle, n_threads, length,
                 pressure_angle=20.0, clearance=0.0,
                 backlash=0.0, **kwargs):
        d = n_threads * module / math.fabs(math.tan(lead_angle))
        axis = Line(Vec(0,0,0), Vec(0,0,1))
        super().__init__(d=d, axis=axis, module=module, length=length,
                         lead_angle=lead_angle, n_threads=n_threads,
                            pressure_angle=pressure_angle,
                            clearance=clearance, backlash=backlash, **kwargs)

    def _base_shape(self,render):
        a={}
        a["lead_angle"]=self._lead_angle
        a["n_threads"]=self._n_threads
        a["length"]=self._length
        a["pressure_angle"]=self._pressure_angle
        a["clearance"]=self._clearance
        a["backlash"]=self._backlash
        a["module"]=self._module
        return WormGear_cq(**a).build()

class CrossedHelicalGear(Spinner):
    def __init__(self, module, teeth_number, width,
                 pressure_angle=20.0, helix_angle=0.0, clearance=0.0,
                 bore_d=0, n_threads=0, lead_angle=0.0,
                 backlash=0.0, **kwargs):
        d = module * teeth_number
        axis = Line(Vec(0,0,0), Vec(0,0,1))
        super().__init__(d=d, axis=axis, module=module, width=width, teeth_number=teeth_number,
                            pressure_angle=pressure_angle, helix_angle=helix_angle,
                            bore_d=bore_d, n_threads=n_threads, lead_angle=lead_angle,
                            clearance=clearance, backlash=backlash, **kwargs)

    def _base_shape(self,render):
        return CrossedHelicalGear_cq(**self.kwargs).build()

# FIXME: should be built from two CCQ objects
class CrossedGearPair(CCP_Object):
    def __initsig__(self, module, gear1_teeth_number, gear2_teeth_number,
                 gear1_width, gear2_width, pressure_angle=20.0,
                 shaft_angle=90.0, gear1_helix_angle=None, clearance=0.0,
                 backlash=0.0, **kwargs):
        pass

    def _base_shape(self,render):
        return CrossedGearPair_cq(**self.kwargs).build()


class HyperbolicGear(Spinner):
    def __init__(self, module, teeth_number, width, twist_angle,
                 pressure_angle=20.0, clearance=0.0,
                 backlash=0.0, **kwargs):
        d = module * teeth_number
        axis = Line(Vec(0,0,0), Vec(0,0,1))
        super().__init__(d=d, axis=axis, module=module, width=width, teeth_number=teeth_number,
                            pressure_angle=pressure_angle, twist_angle=twist_angle,
                            clearance=clearance, backlash=backlash, **kwargs)

    def _base_shape(self,render):
        return HyperbolicGear_cq(**self.kwargs).build()


class HyperbolicGearPair(CCP_Object):
    def __initsig__(self, module, gear1_teeth_number, width, shaft_angle,
                 gear2_teeth_number=None, pressure_angle=20.0,
                 clearance=0.0, backlash=0.0, **kwargs):
        pass

    def _base_shape(self,render):
        return HyperbolicGearPair_cq(**self.kwargs).build()


class BevelGear(Spinner):
    def __init__(self, module, teeth_number, cone_angle, face_width,
                 pressure_angle=20.0, helix_angle=0.0, clearance=0.0,
                 backlash=0.0, **kwargs):
        d = module * teeth_number
        axis = Line(Vec(0,0,0), Vec(0,0,1))
        super().__init__(d=d, axis=axis, module=module, teeth_number=teeth_number,
                         cone_angle=cone_angle, face_width=face_width,
                            pressure_angle=pressure_angle, helix_angle=helix_angle,
                            clearance=clearance, backlash=backlash, **kwargs)

    def _base_shape(self,render):
        return BevelGear_cq(**self.kwargs).build()


class BevelGearPair(CCP_Object):
    def __initsig__(self, module, gear_teeth, pinion_teeth, face_width,
                 axis_angle=90.0, pressure_angle=20.0, helix_angle=0.0,
                 clearance=0.0, backlash=0.0, **kwargs):
        pass

    def _base_shape(self,render):
        return BevelGearPair_cq(**self.kwargs).build()

class RackGear(CCP_Object):
    def __initsig__(self, module, length, width, height,
                 pressure_angle=20.0, helix_angle=0.0, clearance=0.0,
                 backlash=0.0, **kwargs):
        pass

    def _base_shape(self,render):
        a={}
        a['module']=self._module
        a['length']=self._length
        a['width']=self._width
        a['height']=self._height
        a['pressure_angle']=self._pressure_angle
        a['helix_angle']=self._helix_angle
        a['clearance']=self._clearance
        a['backlash']=self._backlash
        return RackGear_cq(**a).build()

class HerringboneRackGear(CCP_Object):
    def __initsig__(self, module, length, width, height,
                 pressure_angle=20.0, helix_angle=0.0, clearance=0.0,
                 backlash=0.0, **kwargs):
        pass

    def _base_shape(self,render):
        a={}
        a['module']=self._module
        a['length']=self._length
        a['width']=self._width
        a['height']=self._height
        a['pressure_angle']=self._pressure_angle
        a['helix_angle']=self._helix_angle
        a['clearance']=self._clearance
        a['backlash']=self._backlash
        return HerringboneRackGear_cq(**a).build()


class RingGear(Spinner):
    def __init__(self, module, teeth_number, width, rim_width,
                 pressure_angle=20.0, helix_angle=0.0, clearance=0.0,
                 backlash=0.0, **kwargs):
        axis = Line(Vec(0,0,0), Vec(0,0,1))
        ddn = 1.25 * module
        dd = module * teeth_number + 2.0 * ddn +2.0*clearance
        d = dd + rim_width*2
        super().__init__(d=d, axis=axis, module=module, teeth_number=teeth_number, width=width, rim_width=rim_width,
                            pressure_angle=pressure_angle, helix_angle=helix_angle,
                            clearance=clearance, backlash=backlash, **kwargs)
        x=RingGear_cq(**self.kwargs)


    def _base_shape(self,render):
        return RingGear_cq(**self.kwargs).build()

class HerringboneRingGear(Spinner):
    def __init__(self, module, teeth_number, width, rim_width,
                 pressure_angle=20.0, helix_angle=0.0, clearance=0.0,
                 backlash=0.0, **kwargs):
        axis = Line(Vec(0,0,0), Vec(0,0,1))
        ddn = 1.25 * module
        dd = module * teeth_number + 2.0 * ddn +2.0*clearance
        d = dd + rim_width*2
        super().__init__(d=d, axis=axis, module=module, teeth_number=teeth_number, width=width, rim_width=rim_width,
                            pressure_angle=pressure_angle, helix_angle=helix_angle,
                            clearance=clearance, backlash=backlash, **kwargs)

    def _base_shape(self,render):
        return HerringboneRingGear_cq(**self.kwargs).build()

class PlanetaryGearset(CCP_Object):
    def __initsig__(self, module, sun_teeth_number, planet_teeth_number, width,
                 rim_width, n_planets, pressure_angle=20.0,
                 helix_angle=0.0, clearance=0.0, backlash=0.0, **kwargs):
        pass

    def _base_shape(self,render):
        return PlanetaryGearset_cq(**self.kwargs).build()

class HerringbonePlanetaryGearset(CCP_Object):
    def __initsig__(self, module, sun_teeth_number, planet_teeth_number, width,
                 rim_width, n_planets, pressure_angle=20.0,
                 helix_angle=0.0, clearance=0.0, backlash=0.0, **kwargs):
        pass

    def _base_shape(self,render):
        return HerringbonePlanetaryGearset_cq(**self.kwargs).build()
