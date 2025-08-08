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

import copy
import traceback
import random
import time
import math
import inspect

import numpy as np
from typing import final
import cadquery as cq

from .utils import delegate_methods_from, BaseMetaclass, CTXExitCallback, eval_math
from .tag import TagSet, Tag
from .geom import Vec, Mtx3d, Plane, Line

# All clearances are between two points, so for cylinders added
# to r, but need to be doubled for d.
# Clearances depend on filament and nozzles, so calibrations
# are needed

# same as tight, but the cylinder can easily be pushed
# in, but too tight for moving parts (axis)
CLEARANCE="CLEARANCE"
CLEARANCE_INDEX=0

# amount to be added or removed to a solid when
# it gets cut so that the dimension are exactly 
# the size of the original object. This is the only
# one that can be negative and should generally not
# be used, it is more an informational datapoint
# It also depends in the vertial heavily on the layer hight
# as only a multiple of the layer height can usually be
# printed presisely
CLEARANCE_PRECISE="PRECISE"
CLEARANCE_PRECISE_INDEX=1

# If an object (say a Cylinder) is cut then that
# cylinder should be able to be pushed into that hole
# so that it barely fits, and needs some pressure to get it in
CLEARANCE_TIGHT="TIGHT"
CLEARANCE_TIGHT_INDEX=2

# Cylinder an be used as axis in the generated hole
CLEARANCE_AXIS="AXIS"
CLEARANCE_AXIS_INDEX=3

# clearance for small screw holes (say up to M5)
CLEARANCE_SCREW="SCREW"
CLEARANCE_SCREW_INDEX=4

# horizontal clearance needed to create two walls not
# connected. This is for example used for barrel hinges
# and the smallest value that should be used for 
# horizontal clearance
CLEARANCE_HORIZNTAL="HORIZONTAL"
CLEARANCE_HORIZNTAL_INDEX=5

# vertical clearance needed to create two horizontal
# layers that separate. This is used for barrel higes and
# the smallest value that can be used for barrelclearance
CLEARANCE_VERTICAL="VERTICAL"
CLEARANCE_VERTICAL_INDEX=6

_clearances = {
    CLEARANCE: CLEARANCE_INDEX,
    CLEARANCE_PRECISE: CLEARANCE_PRECISE_INDEX,
    CLEARANCE_TIGHT: CLEARANCE_TIGHT_INDEX,
    CLEARANCE_AXIS: CLEARANCE_AXIS_INDEX,
    CLEARANCE_SCREW: CLEARANCE_SCREW_INDEX,
    CLEARANCE_HORIZNTAL: CLEARANCE_HORIZNTAL_INDEX,
    CLEARANCE_VERTICAL: CLEARANCE_VERTICAL_INDEX
}


PLA=0
PETG=1

clearance_values= {
    PLA: [
            0.05, # CLEARANCE
            0.0,  # PRECISE
            0.0,  # TIGHT
            0.1,  # AXIS
            0.1,  # SCREW
            0.1,  # HORIZONTAL
            "LAYER",  # VERTICAL
            ],
    PETG: [
            0.1,  # CLEARANCE
            0.03, # PRECISE
            0.03, # TIGHT
            0.1,  # AXIS
            0.1,  # SCREW
            0.2,  # HORIZONTAL
            "LAYER",  # VERTICAL
            ],
}

class Render(object):
    def __init__(self,verbose=False,filter=None,nozzle=0.4,layerheight=0.2, firstlayer=None,
                 preview=False, show=False, debug=False, filament=PLA, clearance=None,
                 overhang_angle=45,
                 plate=Plane(Vec(0,0,0),Vec(0,0,1))):
        self.vars={}
        self.version=time.time()
        self.shapes={}   # map shape_id to shape
        self.base_shapes={} # map base_shape_id to base_shape
        self.verbose=verbose
        self.debug=debug
        self.filament=filament
        self.preview = preview
        self.filter=filter  # filter expression for tags
        self.nozzle=nozzle  # nozzle size
        self.layerheight=layerheight
        self.firstlayer=firstlayer if firstlayer is not None else layerheight
        self.clearance=clearance_values[filament] if clearance is None else clearance
        self.overhang_angle=overhang_angle  # min overhang angle
        self.plate=plate # print plate

        self.current_mtx=Mtx3d()  # current MTX from start of rendering
        self.current_show=True  # true if the current object will be visibe rather than be part of a cut
        self.mtx_stack=[]  # stack of matrices, used with 'SHOW
        self.indent=""  # indent for recursivce printing
        self.show_objects=[] # list of objects to "show"
        self.alpha= None   # use this alpha for any object rendered
        self.show=show    # add any object tagged with 'SHOW' to show_objects
        self.renderings=0

    def reset(self):
        self.renderings=0
        self.show_objects=[]
        self.vars={}
        self.version=time.time()
        self.shapes={}   # map shape_id to shape
        self.base_shapes={} # map base_shape_id to base_shape


    def copy(self):
        return copy.deepcopy(self)

    def eval(self,expr,obj=None):
        if expr is None:
            return 0
        if type(expr)!=str:
            return expr
        vs={
            CLEARANCE: self.clearance[CLEARANCE_INDEX],
            CLEARANCE_PRECISE: self.clearance[CLEARANCE_PRECISE_INDEX],
            CLEARANCE_TIGHT: self.clearance[CLEARANCE_TIGHT_INDEX],
            CLEARANCE_AXIS: self.clearance[CLEARANCE_AXIS_INDEX],
            CLEARANCE_SCREW: self.clearance[CLEARANCE_SCREW_INDEX],
            CLEARANCE_HORIZNTAL: self.clearance[CLEARANCE_HORIZNTAL_INDEX],
            CLEARANCE_VERTICAL: self.clearance[CLEARANCE_VERTICAL_INDEX],
            "NOZZLE": self.nozzle,
            "LAYER": self.layerheight,
            "FIRSTLAYER": self.firstlayer,
            "FILAMENT": self.filament,
            }
        if obj is not None:
            vs["obj"]=obj
        return eval_math(expr,vs)


    def push(self,mtx,show,nofilter=False):
        self.mtx_stack.append((self.current_mtx,self.current_show, self.filter))
        self.current_mtx=mtx.chain(self.current_mtx)
        self.current_show=self.current_show and show
        if nofilter:
            self.filter=None
        self.indent+="  "
        return CTXExitCallback(self.pop)
    
    def pop(self):
        prev=self.mtx_stack.pop()
        self.current_mtx=prev[0]
        self.current_show=prev[1]
        self.filter=prev[2]
        self.indent=self.indent[:-2]

    def clear(self):
        self.shapes.clear()
        self.base_shapes.clear()

    def layer_at(self, p):
        """ return the layer number at p given plate, firstlayer and layerheight,
        uses floor()"""
        d = self.plate.distance(p)
        if d<0:
            return int(math.floor(d/self.layerheight))
        if d>=self.firstlayer:
            return int(math.floor(d-self.firstlayer)/self.layerheight)+1
        else:
            return 0

    def layer_round(self, p):
        """ return the layer number at p given plate, firstlayer and layerheight,
        uses rounding()"""
        d = self.plate.distance(p)
        if d<0:
            return int(round(d/self.layerheight))
        if d>=self.firstlayer/2:
            return int(round((d-self.firstlayer)/self.layerheight))+1
        else:
            return 0

    def layerheight_at(self,p):
        """return the layer hight at p given plate, firstlayer and layerheight """
        l = self.layer_at(p)
        if l<=0:
            return self.firstlayer
        return self.layerheight

    def layerheight_pos(self,p):
        """return the height of the layer that covers p"""
        l = self.layer_round(p)
        if l<0:
            return l*self.firstlayer
        if l==0:
            return 0
        if l==1:
            return self.firstlayer
        return (l-1)*self.layerheight+self.firstlayer

    def orig_vector(self, shape_mtx, v):
        """Take the vector v in final coordinate system and 
        transform it to the base_shape coordinate system, only
        taking rotation into account"""
        i1=shape_mtx.rotation().inverse()
        i2=self.current_mtx.rotation().inverse()
        return i1*(i2*v)

    def orig_pos(self, shape_mtx, pos):
        """Take the position pos in final coordinate system and 
        transform it to the base_shape coordinate system"""
        i1=shape_mtx.inverse()
        i2=self.current_mtx.inverse()
        return i1*(i2*pos)

    def cur_vector(self, shape_mtx, v):
        """Take the vector v in the base_shape coordinate of a shape
        and return its orientation after all transformations. Only
        rotations are taken into account"""
        return self.current_mtx.rotation()*(shape_mtx.rotation()*v)

    def cur_pos(self, shape_mtx, pos):
        """Take the point  pos in the base_shape coordinate of a shape
        and return its orientation after all transformations."""
        return self.current_mtx*(shape_mtx*pos)

def _flatten_shape(shape):
    if shape.ShapeType() == "Compound":
        flattened = []
        for subshape in shape.Solids():
            flattened.extend(_flatten_shape(subshape))
        return flattened
    elif shape.ShapeType() == "Solid":
        return [shape]
    else:
        # Handle other shape types if necessary
        return []

def _union_shapes(shape1, shape2):
    # Flatten both shapes
    solids1 = _flatten_shape(shape1)
    solids2 = _flatten_shape(shape2)
    
    # Combine all solids into one list
    all_solids = solids1 + solids2
    
    # If there's only one solid, return it
    if len(all_solids) == 1:
        return all_solids[0]
    
    # Union all solids
    result = all_solids[0]
    for solid in all_solids[1:]:
        result = result.union(solid)
    
    return result


_objcount={}
@delegate_methods_from(cls=None,to=Mtx3d)
#class CCP_Object(object):
class CCP_Object(metaclass=BaseMetaclass):
    ignore_ids=set(["color","tags","mtx","name","parents"])
    def __init__(self,**kwargs):
        """Create a 3d object. Should only be derived from.

        params:
            **color (String|None):  color string
            **name: name of the object, if not set a unique name is generated
            **bbox: bounding box, usually set automatically by derived classes
            **show: if true make the object visible in **cq-editor**
            **inflation: make the object slightly bigger, see [inflation] for details
        """

        super().__setattr__("kwargs", kwargs)
        super().__setattr__("parts", {})
        kwargs.setdefault("mesh",False)  # if true the object gets "meshed" before being used (time consuming!)
        kwargs.setdefault("color",None)
        kwargs.setdefault("delegate",None) # if set delegate to obj[0] if attr not found locally
        objn=self.__class__.__name__.split(".")[-1]
        if objn not in _objcount:
            _objcount[objn]=0
        _objcount[objn]+=1
        kwargs.setdefault("name",objn+"_"+str(_objcount[objn]))
        kwargs.setdefault("bbox",None) # list of two points, min/max
        kwargs.setdefault("show",False)
        kwargs.setdefault("inflation",0) # this is a clearance expression
        kwargs.setdefault("points",{})  # used by point() and _point()
        kwargs.setdefault("mtx",Mtx3d())
        kwargs.setdefault("layer_norm",{})  # if the final orientation is as one of the Vec
                                            # in this dict, then the point it maps to will
                                            # moved up or down until it is exactly at a layer
        kwargs.setdefault("parents",[])
        kwargs.setdefault("connectors",[]) # set of Mtx3d objects moving something like a
                                            # a center cyclinder into the rigt place of the base
                                            # object

        self.tags = TagSet()
        if kwargs["color"] is not None:
            self.tags.add(kwargs["color"])

    @final
    def __getattr__(self, name):
        if name == "kwargs" and not hasattr(self,"kwargs"):
                raise AttributeError("no kwargs attribute")

        ks = getattr(self,"kwargs")
        on=ks["name"]
        if name.startswith("_"):
            key = name[1:]  # Extract XX from ._XX
            if key in ks:
                return ks[key]
            elif hasattr(ks["mtx"],name):
                m=getattr(ks["mtx"],name)
                return lambda *args, **kwargs: (m(*args,**kwargs),self)[1]
            elif ks["delegate"] is not None:
                return ks["delegate"].__getattr__(name)
            else:
                raise AttributeError(f"'{on}' object has no attribute '{key}'")
        elif not name.startswith("_"):
            if name in ks:
                def method(*args):
                    if len(args) == 0:
                        return ks.get(name, None)
                    elif len(args) == 1:
                        r = self.copy()
                        r.__setattr__("_"+name, args[0])
                        return r
                    else:
                        raise TypeError(f"'{on}.{name}()' takes 0 or 1 argument but {len(args)} were given")
                return method
            else:
                if callable(getattr(self, "_"+name, None)):
                    o = self.copy()
                    return getattr(o, "_"+name)
                elif ks["delegate"] is not None:
                    return ks["delegate"].__getattr__(name)

        raise AttributeError(f"'{on}' object has no attribute '{name}'")

    @final
    def as_hole(self, inflation=None):
        """Return an object that can be the hole for this object,
        inflation is how much the hole should be bigger, 
        can either be a number or one of the CLEARANCE strings."""
        raise NotImplementedError(str(self.__class__)+" : "+str(self.idstr()))

    @final
    def __setattr__(self, name, value):
        if name == "kwargs":
            raise "kwargs should exist"
            #super().__setattr__(name, value)
        elif name[0]=="_" and name[1]!="_":
            key = name[1:]  # Extract XX from ._XX
            if key=="color":
                if self.kwargs[key] is not None:
                    self.tags.remove(self.kwargs[key])
                if value is not None:
                    self.tags.add(value)
                if "obj" in self.kwargs:
                    if type(self.kwargs["obj"])==list:
                        for o in self._obj:
                            if o.kwargs["color"] is None:
                                o._color=value
                    elif self.kwargs["obj"].kwargs["color"] is None:
                        self.kwargs["obj"]._color=value
            self.kwargs[key] = value
        else:
            super().__setattr__(name, value)
        return self

    def __getitem__(self, name):
        return self.parts[name]

    def __setitem__(self, name, val):
        self.parts[name]=val
        return val


    @final
    def __getstate__(self):
        # Return the object's state as a dictionary
        state = self.__dict__.copy()
        # You can modify the state here if needed
        return state

    @final
    def __setstate__(self, state):
        # Restore the object's state from the state dictionary
        self.__dict__.update(state)

    @final
    def _delegate_method(self, method, *args, **kwargs):
        # Delegate the method call to the mtx object and return `self` for chaining
        o = self.copy()
        o.kwargs["mtx"]=method(o.kwargs["mtx"], *args, **kwargs)
        return o

    def bbox(self):
        """return two vec of minx/y/z and maxx/y/z
        values are before applying mtx"""
        if self.kwargs["delegate"] is not None:
            return self.kwargs["delegate"].bbox()
        if "bbox" in self.kwargs and self.kwargs["bbox"] is not None:
            return self.kwargs["bbox"]
        return (self._point("xyz"),self._point("XYZ"))

    def _axis(self, p=None, p2=None):
        """Return the axis/line through the two names points. If the
        second point is not given and the first is either 'x', 'y' or 'z'
        an axis through the center in that direction is returned."""

        if p2 is None:
            if p is None and _mainaxis in self.kwargs:
                return self._mainaxis
            if p=='x':
                return Line.pp(self._point("x"), self._point("X"))
            if p=='y':
                return Line.pp(self._point("y"), self._point("Y"))
            if p=='z':
                return Line.pp(self._point("z"), self._point("Z"))
        return Line.pp(self._point(p1),self._line(p2))

    def _plane(self, name):
        """Returns a plane by name, if a bbox is defined, the planes
        x, X, and cx are defined for all axis, with x being the yz plane
        at min_x, X the yz plane at max_x and cx the yz plane at (X-x)/2"""
        if "bbox" not in self.kwargs or self.kwargs["bbox"] is None:
            if self.kwargs["delegate"] is not None:
                return self.kwargs["delegate"].plane(name)
            raise KeyError(name)
        (mn,mx)=self.bbox()
        (x,y,z)=mn
        (X,Y,Z)=mx
        cx=(X+x)/2
        cy=(Y+y)/2
        cz=(Z+z)/2
        match name:
            case "x": return  Plane(Vec(x,cy,cz),Vec(1,0,0))
            case "X": return  Plane(Vec(X,cy,cz),Vec(1,0,0))
            case "cx": return  Plane(Vec(cx,cy,cz),Vec(1,0,0))

            case "y": return  Plane(Vec(cx,y,cz),Vec(0,1,0))
            case "Y": return  Plane(Vec(cx,Y,cz),Vec(0,1,0))
            case "cy": return  Plane(Vec(cx,cy,cz),Vec(0,1,0))

            case "z": return  Plane(Vec(cx,cy,z),Vec(0,0,1))
            case "Z": return  Plane(Vec(cx,cy,Z),Vec(0,0,1))
            case "cz": return  Plane(Vec(cx,cy,cz),Vec(0,0,1))

        raise KeyError(name)

        
    def _point(self, name):
        """return a point by name, typically x, y and z are minimum for each
        coordinate, and X, Y Z max, so xyz / XYZ should return the bounding box.
        The resulting point is BEFORE applying transformations. c usually denotes center.
        These points are defined by default if there is a _bbox set.
        Note that the bbox is guaranteed to be larger than the object, but many
        objects do not use the tightest possible one, especially objects with 
        irregular shapes. Some objects overwrite this function with additional
        functionality, check each object."""
        bb=self._bbox if "bbox" in self.kwargs else None
        if bb is None:
            if self.kwargs["delegate"] is not None:
                return self.kwargs["delegate"]._point(name)
            bb=self.bbox()
            if bb is None:
                raise KeyError(name)

        (mn,mx)=bb
        (x,y,z)=mn
        (X,Y,Z)=mx
        cx=(X+x)/2
        cy=(Y+y)/2
        cz=(Z+z)/2
        match name:
            case "xyz": return  mn
            case "Xyz": return Vec(X,y,z)
            case "xYz": return Vec(x,Y,z)
            case "XYz": return Vec(X,Y,z)
            case "xyZ": return Vec(x,y,Z)
            case "XyZ": return Vec(X,y,Z)
            case "xYZ": return Vec(x,Y,Z)
            case "Xyz": return Vec(X,y,z)
            case "XYZ": return mx

            case "xy" : return Vec(x,y,cz)
            case "Xy" : return Vec(X,y,cz)
            case "xY" : return Vec(x,Y,cz)
            case "XY" : return Vec(X,Y,cz)
            case "xz" : return Vec(x,cy,z)
            case "Xz" : return Vec(X,cy,z)
            case "xZ" : return Vec(x,cy,Z)
            case "XZ" : return Vec(X,cy,Z)
            case "yz" : return Vec(cx,y,z)
            case "Yz" : return Vec(cx,Y,z)
            case "yZ" : return Vec(cx,y,Z)
            case "YZ" : return Vec(cx,Y,Z)

            case "x" : return  Vec(x,cy,cz)
            case "y" : return  Vec(cx,y,cz)
            case "z" : return  Vec(cx,cy,z)
            case "X" : return  Vec(X,cy,cz)
            case "Y" : return  Vec(cx,Y,cz)
            case "Z" : return  Vec(cx,cy,Z)

            case "": return   Vec(cx,cy,cz)
            case "c": return   Vec(cx,cy,cz)

        raise KeyError(name)

    def point(self, name, *args, parents=None, **kwargs):
        """same as _point, but applying transformation of self and parents
        or optionally the list of parents given (if a list
        is given 'self' is always appended to the list, the list must be 
        on order outermost -> innermost object)
        name can be a Vec(), in which case it will be transformed
        like any other point."""

        mtx = self.mtx_transform(parents)

        if type(name)!=Vec or len(args)>0 or(kwargs)>0:
            name = self._point(name, *args, **kwargs)

        return mtx*name

    def plane(self, name, *args, parents=None, **kwargs):
        """same as _point, but applying transformation of self and parents
        or optionally the list of parents given (if a list
        is given 'self' is always appended to the list, the list must be 
        on order outermost -> innermost object). If name is a Plane()
        it will be transformed and returned."""

        mtx = self.mtx_transform(parents)

        if type(name)!=Plane or len(args)>0 or(kwargs)>0:
            name = self._plane(name, *args, **kwargs)

        return mtx*name

    def axis(self, p=None, p2=None, parents=None):
        """Return the axis/line through the two names points. If the
        second point is not given and the first is either 'x', 'y' or 'z'
        an axis through the center in that direction is returned."""

        mtx = self.mtx_transform(parents)
        axis=self._axis(p=p,p2=p2)

        return mtx*axis


    def _mtx_transform(self):
        """Just for completeness sake, returns an identify matrix,
        similar to _point() and point()"""
        return Mtx3d()

    def mtx_transform(self, parents=None):
        """return the transformation matrix using all parents, moving a point
        from the coordinate system of this object to the coordinate
        system of the outer most parent at this time (so in a finished
        object to the coordinate of the world).
        Settings parents=[] is equivalent to reading _mtx"""
        if parents is None:
            parents = self.family_chain()
        else:
            parents += [self]

        p=Mtx3d()
        for m in parents[::-1]:
            p=p*m._mtx
        
        return p

    def mtx_reverse(self,parents=None):
        """Transformation matrix  using all currently known parents
        (or the list of parents passed in, from outer to inner).
        This moves a point in the coordinate system of the outer
        parent (world) to the coordinate system of this object, taking into
        account the current tarnsformation matrices"""
        return self.mtx_transform(parents).inverse()

    def family_chain(self):
        """Array of all parents, including self"""
        return self.parent_chain()+[self]


    def parent_chain(self):
        """Array of all parents, does not includes self """
        if self._parents is None or len(self._parents)==0:
            return []
        if len(self._parents)>1:
            raise ValueError("more than one parent for ",self.family_string())
        return self._parents[0].family_chain()

    def parent_string(self):
        p=self._parents
        if p is None or p == []:
            return ""
        if len(p)==1:
            return p[0].family_string()+" "
        res=""
        for i in p:
            if res=="":
                res+="{"
            else:
                res+=","
            res+=i.family_string()
        res+="} "
        return res

    def family_string(self):
        res=self.parent_string()
        return res+self.idstr()

    def connections(self, obj=None):
        """Move copies of the object to the various connector places
        such that they can be added to this object. The objects
        are returned as a list, not a union. If the obj is not given
        the function returns transformation matrices instead"""
        res=[]
        for m in self._connectors:
            if obj is None:
                res.append(self._mtx*m)
            else:
                res.append(obj.chain(m).chain(self._mtx))
        return res

    def pconnections(self, obj=None):
        """Move copies of the object to the various connector places
        such that they can be added to this object. The objects
        are returned as a list, not a union. If the obj is not given
        the function returns transformation matrices instead"""
        res=[]
        tr=self.mtx_transform()
        for m in self._connectors:
            if obj is None:
                res.append(tr*self._mtx*m)
            else:
                res.append(obj.chain(m).chain(tr))
        return res

    def translate_to(self, orig, target, direction=None):
        """Move from orig to the target, which can be either:
            - a Point, in which case the orig point is moved to the target
            - a plane, in which case the orig point is moved vertically on to the plane
            - a plane and a direction, in which case the orig point is moved
              in that direction until it is on the plane.
            Note: the point can be a string in which case self.point() is called
            All coordinates must be in the coordinate system of the most outer
            parent of self."""

        return self.copy()._translate_to(orig, target, direction)

    def _translate_to(self, orig, target, direction=None):
        """Move from orig to the target, which can be either:
            - a Point, in which case the orig point is moved to the target
            - a plane, in which case the orig point is moved vertically on to the plane
            - a plane and a direction, in which case the orig point is moved
              in that direction until it is on the plane.
            Note: the point can be a string in which case self.point() is called
            All coordinates must be in the coordinate system of the most outer
            parent of self."""

        if type(orig)==str:
            orig=self.point(orig)

        if type(target)!=Vec:
            if direction is None:
                direction=target.norm
            target=target.intersect(Line(orig,direction))
            if len(target)==0:
                raise ValueError("no intersection")
            if len(target)>1:
                raise ValueError("multiple intersections")
            target=target[0]

        pp=self.parent_chain()
        m=Mtx3d()
        if len(pp)>=1:
            m=pp[0]._mtx
            for p in pp[1:]:
                m*=p._mtx

        m=m.inverse()
        o=m*orig
        t=m*target
        pp=self.parent_chain()
                            
        self._mtx._translate(t-o)
        return self

    def vec(self,name):
        """Return direction by name non transformed. up/down/left/right/forward/backward,
        should always be normalized"""

        if self.kwargs["delegate"] is not None:
            return self.kwargs["delegate"].vec(name)
        return { "up": Vec(0,0,1),
                "down": Vec(0,0,-1),
                "left": Vec(-1,0,0),
                "right": Vec(1,0,0),
                "forward": Vec(0,1,0),
                "backward": Vec(0,-1,0)}[name]

    def tvec(self,name):
        """Same as vec but transformed (rotation only)"""
        if self.kwargs["delegate"] is not None:
            return self._mtx.rotate_point(self.kwargs["delegate"].tvec(name))
        return self._mtx.rotate_point(self.vec(name))

    def ids(self, render):
        """return id as a unique identifier for the base and the transformed object"""
        b=self._base_shape_id(render)
        return (b+":eye",b+":"+self._mtx.id())

    def _base_shape_id(self, render):
        mid=str(id(self.__class__))
        kw=self.kwargs
        for k in sorted(kw):
            if k not in CCP_Object.ignore_ids:
                if isinstance(k, CCP_Object):
                    with render.push(self.mtx, True):
                        mid+="\t"+k.ids(render)[1]
                else:
                    mid+="\t"+repr(kw[k])
        if self._show:
            mid+=str(random.random())
        return mid
        
    def _base_shape(self,render):
        """Return the base shape, with no transformations, internal use only"""
        raise NotImplementedError('_base_shape() is not implemented for '+str(self.__class__))

    def base_shape(self,render):
        """Render the base shape"""
        ids=self.ids(render)
        s=render.shapes.get(ids[0],None)
        if s is None:
            if render.verbose:
                print(render.indent,"rendering:",str(self).split("\n")[0])
            render.renderings+=1
            s=self._base_shape(render)
            render.shapes[ids[0]]=s

        return s

    def layer_correct(self,render):
        """calculate necessary translation to make sure
        the desired point in layer_norm is on a layer boundary"""
        if render.preview or len(self._layer_norm)==0:
            return None

        # if the shape needs to be aliged to a layer we do it here.
        # First take the norm vector in render and transform it to
        # the base shape. Then check the angle with any of the layer_norm
        # vector, if the angle is smaller than 0.01 take the point (which is
        # in the base coordiante system, transpose to the final coordinate system,
        # check the layer correction necessary by calculating the distance from 
        # the plate and make the final adjustment.
        norm_base = render.orig_vector(self._mtx, render.plate.norm)
        #print(render.indent,"_mtx:",self._mtx)
        #print(render.indent,"_cur:",render.current_mtx)
        #print(render.indent,"norm_base:",norm_base, render.plate.norm)
        #print(render.indent,"norm_nase:",norm_base, render.plate.norm)
        for (v,p) in self._layer_norm.items():
            a = v.angle(norm_base)
            #print(render.indent,"test:",v,a)
            if a < 0.01:
                # calculoate where the point is that needs to be layer alined
                p_vec = p*v
                p_final=render.cur_pos(self._mtx,p_vec)
                #print(render.indent,"p*v:",p*v)
                #print(render.indent,"p_final:",p_final,render.orig_pos(self._mtx, p_final))

                # distance of that point from the print plate
                d = render.plate.distance(p_final)
                #print(render.indent,"d:",d)

                # and this is the final position for that point
                l = render.layerheight_pos(p_final)
                #print(render.indent,"l:",l)

                # we need to transform in the original coordinate system
                # so lets calculate the position of the corrected point
                delta=l-d
                #print(render.indent,"delta:",delta)
                #print(render.indent,"delta_dir:",delta*render.plate.norm)
                if delta!=0:
                    corrected_final = p_final+delta*render.plate.norm
                    #print(render.indent,"corrected_final:",corrected_final)

                    # now calculate back
                    corrected = render.orig_pos(self._mtx, corrected_final)
                    #print(render.indent,"corrected:",corrected)
                    #print(render.indent,"COR DELT:",corrected-p_vec, "P:",p, "cor:",corrected)

                    #print("delta:",delta,"l:",l,"p:",p,v.norm())
                    m = Mtx3d().translate(corrected-p_vec)
                    #print(render.indent,"m:",m,type(corrected-p_vec))
                    return m
                    #s=s.transformGeometry(cq.Matrix(m.matrix.tolist()))
        return None

    def shape(self, render):
        """Return the base shape, with transformation, filters applied"""
        if render is not None and render.debug:
            print(render.indent,"Shape::shape:",str(self).split("\n")[0],self._mtx,render.current_mtx)
        ids=self.ids(render)
        s=render.shapes.get(ids[1],None)
        if s is not None:
            return s

        s=render.shapes.get(ids[0],None)
        if s is None:
            if render.verbose:
                print(render.indent,"rendering:",str(self).split("\n")[0])
            render.renderings+=1
            #with render.push(self._mtx, True):
            s=self._base_shape(render)
            render.shapes[ids[0]]=s

        if s is None:
            return None
        lc = self.layer_correct(render)
        if lc is not None:
            s=s.transformGeometry(cq.Matrix(lc.matrix.tolist()))

        if render.verbose:
            print(render.indent,"transform:",str(self).split("\n")[0])
        if self._show:
            m = self._mtx.chain(render.current_mtx)
            render.show_objects.append(s.transformGeometry(
                cq.Matrix(m.matrix.tolist())))
            if render.current_show:
                return None
        s=s.transformGeometry(cq.Matrix(self._mtx.matrix.tolist()))
        render.shapes[ids[1]]=s
        if not (render is None or not render.current_show or render.filter is None or len(self.tags) == 0 or render.filter.ev(self.tags)):
            return None

        if self._mesh:
            from .mesh import Mesh
            tessellation = s.tessellate(0.5)
            #print(id(self),"tessellation:",len(tessellation[0]),len(tessellation[1]))
            m=Mesh(tessellation[0], tessellation[1])
            shape=m.shape(Render())
            #print("MESSHING:",id(shape))
            return shape

        return s

    def get_tags_all(self):
        t=self.tags.copy()
        if "obj" in self.kwargs:
            for x in self.kwargs["obj"]:
                t|=x.get_tags_all()

        return t

    def tag_all(self, tag):
        """add recursively to all objects"""
        self.tag(tag)
        if "obj" in self.kwargs:
            for x in self.kwargs["obj"]:
                x.tag_all(tag)

    def tag(self, tag=None, remove=None):
        if tag is not None:
            if type(tag) == str:
                tag = Tag(tag)
            self.tags.add(tag)
        if remove is not None:
            if type(remove) == str:
                remove = Tag(remove)
            self.tags.remove(remove)
        return self

    def find_tags(self):
        return self.tags

    def has(self, tag):
        return self.tags.has(tag)

    def __contains__(self, tag):
        return self.tags.has(tag)

    def add_to(self, obj, mtx=None, render=None, unioncolor=None):
        """add to workplane or assembly"""
        if mtx is None:
            mtx=Mtx3d()
        if render is not None and render.debug:
            print(render.indent,"Shape::add_to:",str(self).split("\n")[0],"mtx:",mtx,"_mtx:",self._mtx,"cur:",render.current_mtx)
        assembly = cq.Assembly()
        if render is None:
            render=Render()
        if render.filter is None or not render.current_show or len(self.tags) == 0 or render.filter.ev(self.tags):
            with render.push(mtx, True):
                s=self.shape(render)
                if s is None:
                    return
                s=s.transformGeometry(cq.Matrix(mtx.matrix.tolist()))
                if type(obj) == cq.Assembly:
                    if self.kwargs["color"] is not None:
                        c=cq.Color(self.kwargs["color"])
#                    elif unioncolor is not None:
#                        c=cq.Color(unioncolor)
                    else:
                        c=cq.Color("white")
                    if render.alpha is not None:
                        t=c.toTuple()
                        c=cq.Color(t[0],t[1],t[2],render.alpha)
                    obj.add(s, color=c)
                else:
                    obj.add(s)

    def show_bbox(self, obj=None):
        if obj is None:
            from .solid import Sphere
            obj=Sphere(1,color="yellow")

        return Union(
                obj.translate(self.point("xyz")),
                obj.translate(self.point("Xyz")),
                obj.translate(self.point("xYz")),
                obj.translate(self.point("xyZ")),
                obj.translate(self.point("XyZ")),
                obj.translate(self.point("XYz")),
                obj.translate(self.point("xYZ")),
                obj.translate(self.point("XYZ")),
            )

    def wp(self, render=None):
        """Return a workplane object, if filter is not None only the shapes that have a tag listed or are not tagged"""
        if render is not None and render.debug:
            print(render.indent,"Shape::wp:",str(self).split("\n")[0],self._mtx,render.current_mtx)
        wp = cq.Workplane("XY")
        if render is None:
            render=Render()
        else:
            render.clear()
        self.add_to(wp, render=render, unioncolor=self.kwargs["color"])
        return wp

    def asy(self, render=None):
        """Return an assembly object, if filter is not None only the shapes that have a tag listed or are not tagged"""
        if render is not None and render.debug:
            print(render.indent,"Shape::asy:",str(self).split("\n")[0],self._mtx,render.current_mtx)
        assembly = cq.Assembly()
        if render is None:
            render=Render()
        else:
            render.clear()
        self.add_to(assembly, render=render, unioncolor=self.kwargs["color"])
        return assembly

    def copy(self):
        """Return a deep copy of this object"""
        res=copy.deepcopy(self)
        res._parents=[]
        if "obj" in self.kwargs:
            for o in res.kwargs["obj"]:
                o._parents=[res]
        return res

    def toMesh(self, tolerance=0.5):
        tessellation = self.base_shape(Render()).tessellate(tolerance)
        from .mesh import Mesh
        m=Mesh(tessellation[0], tessellation[1])
        m._mtx = self._mtx.copy()
        return m

    def __rmul__(self, other):
        if type(other)==Mtx3d:
            self._mtx._chain(other)
            return self

        return NotImplemented

    def __add__(self, other):
#        if type(self)==Union and self._mtx.isIdentity() and self.tags==other.tags::
#            r=[x.copy() for x in self.kwargs["obj"]]
#            if type(other)==Union and other._mtx.isIdentity():
#                r+=[x.copy() for x in other.kwargs["obj"]]
#                return Union(*r)
#            
#            r.append(other.copy())
#            return Union(*r)
        if type(other)==list:
            return Union(self,*other)
        else:
            return Union(self,other)

    def __sub__(self, other):
        o1 = self
        if type(o1) == Difference:
            if type(other) == list:
                for o in other:
                    o1.kwargs["obj"].append(o.chain(o1._mtx.inverse()))
            else:
                o1.kwargs["obj"].append(other.chain(o1._mtx.inverse()))
            return o1
        elif type(other)==list:
            return Difference(o1,*other)
        else:
            return Difference(o1,other)

    def __and__(self, other):
        return Intersection(self,other)

    def __or__(self, other):
        return Union(self,other)

    def __xor__(self, other):
        return Union(self-other,other-self)

    def idstr(self):
        k=self.kwargs
        res=k["name"]+":"
        res+=hex((id(self)&0xffffffff)>>4)[2:].upper()
        return res

    def __str__(self, indent=0):
        k=self.kwargs
        res=self.idstr()
#        if self.kwargs["color"] is not None:
#            res+=":"+str(self.kwargs["color"])
        if self._show:
            res+=":@"
        res+=":"+str(self._mtx)
        if len(self.tags) > 0:
            res+=":"+str(self.tags)

        if 'obj' in k:
            if type(k["obj"]) == list:
                for x in range(len(k["obj"])):
                    res+="\n  "+" "*indent+str(x+1)+": "+k["obj"][x].__str__(indent+4)
            else:
                res+="\n  "+" "*indent+"obj: "+k["obj"].__str__(indent+4)
        return res

    def __repr__(self):
        mid="RP:"+str(id(self.__class__))
        kw=self.kwargs
        for k in sorted(kw):
            if k not in CCP_Object.ignore_ids:
                mid+="\t"+repr(kw[k])
        mid+=":"+kw["mtx"].id()
        if self._show:
            mid+=str(random.random())
        return mid

class Noop(CCP_Object):
    def __initsig__(self, **kwargs):
        pass

    def _base_shape(self,render):
        return None

    def add_to(self, obj, mtx=Mtx3d(), render=None, unioncolor=None):
        pass


class Intersection(CCP_Object):
    def __init__(self, first, *args, **kwargs):
        first._parents.append(self)
        for a in args:
            a._parents.append(self)
        super(Intersection, self).__init__(**kwargs)
        self.kwargs["obj"] = [first]+list(args)

    def _base_shape(self,render):
        shape = self.kwargs["obj"][0].shape(render)
        if shape is None:
            return None
        with render.push(self._mtx,False,True):
            for r in self.kwargs["obj"][1:]:
                me = r.shape(render)
                if me is None:
                    return None
                shape=shape.intersect(me)
        return shape

    def append(self, other):
        self.kwargs["obj"].append(other)
        return self

    def __iand__(self, other):
        """Adds another object, will be added before any transformation """
        self.kwargs["obj"].append(other) 
        return self

# makes any CCP_Object behave like a Union, must be inherited from
# BEFORE the CCP_Object class, otherwise it will not work
class UnionLike(object):

    def find_tags(self):
        t=self.tags
        if "obj" in self.kwargs:
            if self.kwargs["obj"] is not None:
                if type(self.kwargs["obj"])==list:
                    for x in self.kwargs["obj"]:
                        t|=x.find_tags()
                else:
                    t|=self.kwargs["obj"].find_tags()
        return t

    def as_hole(self, inflation=None):
        r=Union()
        r._mtx=self._mtx.copy()
        res=[]
        for o in self._obj:
            res.append(o.as_hole(inflation))

        r._obj=res
        return r

    def _base_shape(self,render):
        if render is not None and render.debug:
            print(render.indent,"Union::_base_shape:",str(self).split("\n")[0],"_mtx:",self._mtx,"cur:",render.current_mtx)
        if len(self.kwargs["obj"]) == 0:
            return None
        with render.push(self._mtx,True):
            shape = None
            #print(id(self),"Starting:",id(self.kwargs["obj"][0]),str(shape),shape.isValid())
            for r in self.kwargs["obj"]:
                if not render.current_show or render.filter is None or len(self.tags) == 0 or render.filter.ev(self.tags):
                    me=r.shape(render)
                    if me is None:
                        continue
                    if shape is None:
                        shape = me
                    else:
                        sh = shape
                        shape=shape.fuse(me)
                        if not shape.isValid():
                            shape=_union_shape(sh,me)
                            print("Using union: ",str(shape),shape.isValid())
            return shape
#        s = [ x.shape(render) for x in self.kwargs["obj"]]
#        return cq.Compound.makeCompound(s)

    def add_to(self,obj, mtx=None, render=None, unioncolor=None):
        if mtx is None:
            mtx=Mtx3d()
        if render is not None and render.debug:
            print(render.indent,"Union::add_to:",str(self).split("\n")[0],"mtx:",mtx,"_mtx:",self._mtx,"cur:",render.current_mtx)
        m=self._mtx.copy()
        m._chain(mtx)
        if render is None:
            render=Render()
#        if not (render.filter is None or not render.current_show or len(self.tags) == 0 or render.filter.ev(self.tags)):
#            return

        if self._show:
            s=self._base_shape(render)
            if s is None:
                return
            with render.push(mtx, True):
                ms = self._mtx.chain(render.current_mtx)
                render.show_objects.append(s.transformGeometry(
                    cq.Matrix(ms.matrix.tolist())))
                return

        #with render.push(self._mtx,True):
        lc = self.layer_correct(render)
        if lc is not None:
            m=m*lc
        #if render.filter is None or not render.current_show or len(self.tags) == 0 or render.filter.ev(self.tags):
        if True:
            for x in self.kwargs["obj"]:
                x.add_to(obj,m,render, self.kwargs["color"])

    def asy(self, render=None):
        if render is not None and render.debug:
            print(render.indent,"Union::asy:",str(self).split("\n")[0],self._mtx,render.current_mtx)
        assembly = cq.Assembly()
        if render is None:
            render=Render()
        else:
            render.clear()
        if self._show:
            s=self._base_shape(render)
            if s is None:
                return
            m = self._mtx
            print("show 1")
            render.show_objects.append(s.transformGeometry(
                cq.Matrix(m.matrix.tolist())))
            return assembly
        #with render.push(self._mtx,True):
        for x in self.kwargs["obj"]:
            x.add_to(assembly,self._mtx,render, self.kwargs["color"])
        return assembly

    def bbox(self):
        if len(self.kwargs["obj"]) == 0:
            return None
        if self._bbox is not None:
            return self._bbox
        bbox=None
        self.kwargs["obj"][0].bbox()
        for o in self.kwargs["obj"]:
            if bbox is None:
                bbox = o.bbox().copy()
                bbox[0]=o._mtx*bbox[0]
                bbox[1]=o._mtx*bbox[1]
                continue
            b=o.bbox().copy()
            b[0]=o._mtx*b[0]
            b[1]=o._mtx*b[1]
            bbox[0][0] = min(bbox[0][0], b[0][0])
            bbox[0][1] = min(bbox[0][1], b[0][1])
            bbox[0][2] = min(bbox[0][2], b[0][2])
            bbox[1][0] = max(bbox[1][0], b[1][0])
            bbox[1][1] = max(bbox[1][1], b[1][1])
            bbox[1][2] = max(bbox[1][2], b[1][2])

        return bbox

class Union(UnionLike,CCP_Object):
    def __init__(self, *args, **kwargs):
        for a in args:
            a._parents.append(self)
        super().__init__(obj=list(args),**kwargs)

    def append(self, other):
        other._parents.append(self)
        self.kwargs["obj"].append(other)
        return self

    def __iadd__(self, other):
        if type(other) == list:
            for x in other:
                self+=x
            return self
        other._mtx *= self._mtx.inverse()
        other._parents.append(self)
        self.kwargs["obj"].append(other)
        return self

class Difference(CCP_Object):
    def __init__(self, first , *args, **kwargs):
        if "color" not in kwargs or kwargs["color"] is None:
            kwargs["color"] = first.color()
        first._parents.append(self)
        for a in args:
            a._parents.append(self)
        super(Difference, self).__init__(obj=[first]+list(args),delegate=first,**kwargs)

    def _base_shape(self,render):
        if render is not None and render.debug:
            print(render.indent,"Difference::_base_shape:",str(self).split("\n")[0],"_mtx:",self._mtx,"cur:",render.current_mtx)

        with render.push(self._mtx,True, True):
            shape = self.kwargs["obj"][0].shape(render)
            if shape is None or len(self.kwargs["obj"]) == 1:
                return shape

        #jprint("DIFF START:",id(self),id(self.kwargs["obj"][0]),shape.isValid())
        #print(render.indent,id(self),"shape:",shape,str(self).split("\n")[0])
        #print(render.indent,id(self),"obj:",len(self.kwargs["obj"]))
        with render.push(self._mtx,False):
#            scut=self.kwargs["obj"][1].shape(render)
#            for r in self.kwargs["obj"][2:]:
#                scut=scut.fuse(r.shape(render))
#            shape=shape.cut(scut)
            for r in self.kwargs["obj"][1:]:
                if type(r)==None:
                    continue
                rs=r.shape(render)
                if rs is None:
                    continue
                #print(render.indent,id(self),"cut:",id(r),rs,str(r).split("\n")[0])
                res=shape.cut(rs)
                if not res.isValid():
                    print("DIFF INVALID:",id(shape),id(self),id(r),rs.isValid())
                shape=res
        return shape

    def append(self, other):
        self.kwargs["obj"].append(other)
        return self

    def __isub(self, other):
        """Adds another object, will be added before any transformation """
        self.kwargs["obj"].append(other) 
        return self

class Spinner(CCP_Object):
    """ abstract class for something that can spin, and hence has an axis, 
    a diameter d, radius r (=d/2) and a width> The vector of the axis is
    set to the exact length of 'width', the point of the axis is the lowest part
    of the spinner, used for merging and similar stuff """

    def __init__(self, d=None, r=None, width=1, mainaxis=None, **kwargs):
        if d is not None and r is not None:
            raise ValueError("Cannot specify both r and d")
        if d is None and r is None:
            raise ValueError("Must specify either r or d")
        if d is not None:
            r=d/2
        if r is not None:
            d=2*r
        if mainaxis is None:
            mainaxis=Line(Vec(0,0,0), Vec(0,0,width))
        else:
            mainaxis.vec=mainaxis.copy().vec.norm()*width
        super().__init__(d=d, r=r, width=width, mainaxis=mainaxis, **kwargs)
