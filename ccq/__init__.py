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

import os
import sys
import numpy as np
import cadquery as cq
    
from .solid import Box, Sphere, Cylinder, Cone, Torus, Wedge
from .extrude import Extrude, Revolve, RegPolygon, IrregularPolygon
from .mesh import Mesh, Snake, SnakeExtrude
from .shape3d import CCP_Object, Render, Union, Difference, Intersection, \
                    CLEARANCE, CLEARANCE_INDEX, CLEARANCE_PRECISE, CLEARANCE_PRECISE_INDEX, \
                    CLEARANCE_TIGHT, CLEARANCE_TIGHT_INDEX, CLEARANCE_AXIS, CLEARANCE_AXIS_INDEX, \
                    CLEARANCE_SCREW, CLEARANCE_SCREW_INDEX, CLEARANCE_HORIZNTAL, CLEARANCE_HORIZNTAL_INDEX, \
                    CLEARANCE_VERTICAL, CLEARANCE_VERTICAL_INDEX
from .gears import SpurGear, HerringboneGear, WormGear, CrossedHelicalGear, \
                    CrossedGearPair, HyperbolicGear, HyperbolicGearPair, \
                    BevelGear, BevelGearPair, RackGear, HerringboneRackGear, \
                    RingGear, HerringboneRingGear, PlanetaryGearset, HerringbonePlanetaryGearset
from .tag import Tag, TagSet
from .geom import Vec, Mtx3d, Plane, Line, Mtx2d
from .path import Path2d, Path3d, Path, JOIN_BEVEL, JOIN_MITER, JOIN_MINMITER, JOIN_ROUND, CAP_ROUND, CAP_SQUARE, CAP_BUTT, PATH_BOTH, PATH_LEFT, PATH_RIGHT, PATH_OUTER, PATH_INNER
from .project import Project, Part
from .text import Text
from .utils import to_python, eval_math


from .screws import *
from .pcb import *
from .boxes import *
from .clocks import *
from .anim import *
from .spinner import *
from .bearings import *
from .hinges import *
from .emoji import Emoji

def from_json(j):
    """create an object assuming j comes from a to_json call"""
    if type(j)==list:
        return Vec(j)
    if type(j)==dict and "_type" in j:
        t=j["_type"]
        del j["_type"]
        return eval(t)(**j)
    return j

def to_json(o):
    """return an oject that can be serialized using json,
    Vec() will be converted to a list of values"""
    if type(o)==str or type(o)==int or type(o)==float or type(o)==bool:
        return o
    if type(o)==list:
        return [ to_json(v) for v in o ]
    if type(o)==Vec:
        return o.values
    if type(o)==np.ndarray:
        return o.tolist()
    if isinstance(o,object):
        #print("T:",str(type(o)))
        res={}
        res= { "_type":o.__class__.__name__ }
        for a in dir(o):
            if a.startswith("__"):
                continue
            if hasattr(o.__class__,a):
                continue
            k=getattr(o,a)
            if callable(k):
                continue

            n=a
            if n[0]=='_':
                n=n[1:]
            res[n]=to_json(k)

        return res
    else:
        return o

