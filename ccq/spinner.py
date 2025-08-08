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

import math

from .extrude import Extrude
from .shape3d import CCP_Object, Spinner, Union, UnionLike
from .geom import Circle, Line, Vec, RegPolyMath, Mtx2d
from .path import Path
from .mesh import Snake
from .geom import Mtx3d
from .solid import Cylinder, Cone, Box


class StackSpinner(UnionLike,Spinner):
    """Merge two or more spinners, by default touching each other, can be
    changed by setting 'dist' (can be negative). Any transformation
    on sp2 are ignored, the ones on sp1 are kept. Rot rotates
    the spinner around its axis, rot[0] and dist[0] set the distance
    of obj1 from obj0 and rotation of obj1."""
    def __init__(self, *args, dist=None, rot=None, **kwargs):
        obj=list(args)
        if len(args)==0:
            raise ValueError("Need at least one spinner")

        if dist is not None and len(dist)!=len(obj)-1:
            raise ValueError("Need a dist for each additional object")

        super().__init__(mainaxis=obj[0]._mainaxis, d=obj[0]._d, width=obj[0]._width, obj=[obj[0]], **kwargs)
        obj[0]._mainaxis=obj[0]._mtx*obj[0]._mainaxis
        #self._mtx=obj[0]._mtx*self._mtx
        obj[0]._mtx=Mtx3d()
        obj[0]._parents.append(self)

        for i in range(1,len(obj)):
            self.concat(obj[i],0 if dist is None or len(dist)>i else dist[i-1],
                        0 if rot is None or len(rot)>i else rot[i-1])

    def concat(self, obj, dist=None, rot=None):
        if dist==None:
            dist=0
    
        curw=self._width
        curd1=curw+dist
        curd2=curd1+obj._width
        obj._parents.append(self)


        l0=self._mainaxis
        m=obj._mtx
        #print("obj:",obj)
        #print("m :",m)
        obj._mtx=Mtx3d()
        l1=obj._mainaxis
        #print("ax:",obj._mainaxis)
        #print("l1:",l1)
        #l1=obj._mainaxis

        # move second spinner so that it rotates aroud 0,0,0
        # obj._translate(-l1.point)
        # then rotate so it matches obj0
        obj._rotate(rot,l1)
        obj._rotate_v1v2(l1.vec, l0.vec)
        #print("rot:",obj._mtx)
        # finally transfer into position
        obj._translate(l0.point+l0.vec.norm()*(dist+self._width))
        #print("rot+t:",obj._mtx)
        #obj._mainaxis=l1
        #obj._d=m*obj._d
        #print("mainaxis=",l1, obj._mtx)

        self._width+=dist+obj._width
        l0.vec=l0.vec.norm()*self._width
        self._mainaxis=l0
        self._d=max(self._d,obj._d)
        self._obj.append(obj)
        return self


class Wheel(CCP_Object):
    """If obj is given it must be a spinner like object with
    an axis and a diameter.
    lower center of the wheel, the vector must point to the other side
    of the axis), A diameter is also needed. In that case spokes_od, spokes_id,
    recess_d, hub_d ad bore_d can be negative and measured from the
    diameter back. recess and hub can be negative and are in that case
    subtracted from the width."""
    def __init__(self, obj=None, d=None, width=None,
                    bore_d=None, hub_d=None,
                    hub_length=None, hub_offset=0,
                    recess_d=None, recess=None, recess_bottom=0,
                    n_spokes=None, spokes_width=1,
                    spokes_id=None, spokes_od=None,
                    spokes_fillet=None, dist=0.5,
                    clearance=0.2,
                    **kwargs):
        center=Vec(0,0,0)
        mainaxis=Line(center, Vec(0,0,1))
        if obj is not None:
            if bore_d is not None and bore_d<0: 
                bore_d=obj._d+bore_d
            if hub_d is not None and hub_d<0:
                hub_d=obj._d+hub_d
            if recess_d is not None and recess_d<0:
                recess_d=obj._d+recess_d
            if spokes_id is not None and spokes_id<0:
                spokes_id=obj._d+spokes_id
            if spokes_od is not None and spokes_od<0:
                spokes_od=obj._d+spokes_od
            if recess is not None and recess<0:
                recess=obj._width-recess
            if hub_length is not None and hub_length<0:
                hub_length=obj._width-hub_length
            if d is None:
                d=obj._d
            width=obj._width
            mainaxis=obj._mainaxis

        super().__init__(obj=[obj], bore_d=bore_d, hub_d=hub_d, d=d, width=width, center=center,
                         hub_length=hub_length, hub_offset=hub_offset,
                         recess_d=recess_d, spokes_width=spokes_width, mainaxis=mainaxis,
                         recess=recess, recess_bottom=recess_bottom, spokes_fillet=spokes_fillet, n_spokes=n_spokes, spokes_id=spokes_id, spokes_od=spokes_od,
                         dist=dist, clearance=clearance, **kwargs)
        if obj is not None:
            self._mtx=obj._mtx*self._mtx
            obj._mtx=Mtx3d()

    def _base_shape(self, render):
        m = self._obj[0]
        h=self._width
        mtx = Mtx3d()._rotate_v1v2(Vec(0,0,1),self._mainaxis.vec)._translate(self._mainaxis.point)
        if m is None:
            m=mtx*Cylinder(d=self._d, h=self._width)

        if self._recess_d is not None:
            m-=mtx*Cylinder(d=self._recess_d, h=self._recess+1)._translate(0,0,self._width-self._recess)
        if self._recess_bottom!=0:
            m-=mtx*Cylinder(d=self._recess_d, h=self._recess_bottom+1)._translate(0,0,-1)

        if self._hub_d is not None:
            cl=Cylinder(d=self._hub_d, h=self._hub_length)._translate(0,0,self._hub_offset)
            m+=mtx*cl
            h=max(self._hub_length, h)

        if self.bore_d is not None:
            m-=mtx*Cylinder(d=self._bore_d+self._clearance*2, h=h+1)._translate(0,0,-0.5+self._hub_offset)
        if self._n_spokes is not None and self._spokes_id is not None and self._spokes_od is not None:
            fil=self._spokes_fillet
            if render.preview:
                fil=None
            s=Path.spoke_hole(n=self._n_spokes,
                               width=self._spokes_width,
                               inner_r=self._spokes_id/2,
                               outer_r=self._spokes_od/2,
                               fillet=fil,
                               dist=self._dist)
            #print("s:",s.analyze())
            #s.plot()
            ext=Extrude(s._points,h=h+1)._translate(0,0,-0.5+self._hub_offset)
            sm=[]
            for a in range(self._n_spokes):
                sm.append(mtx*ext.rotate(a*360/self._n_spokes))

            m-=Union(*sm)
            #m-=mtx*ext.rotate(a*360/self._n_spokes)

        with render.push(self._mtx,True):
            return m.shape(render)


class GrooveWheel(StackSpinner):
    def __init__(self, groove, width, d=None, r=None, rim=0, rim1=None, rim2=None,angle=45, **kwargs):
        """ groove: depth of groove
            d: diameter
            r: radius
            width: total width of wheel
            angle: angle for cutting groove
            """
        if d is None:
            d=r*2
        if r is None:
            r=d/2

        if  rim1 is None:
            rim1=rim
        if  rim2 is None:
            rim2=rim
        rim=(rim1+rim2)/2

        obj=[]
        if width < rim*2+0.1:
            obj.append(Cylinder(d=d, h=width))
        else:
            if rim>0:
                obj.append(Cylinder(d=d, h=rim1))
                width-=2*rim
            if angle<90:
                maxw=groove*math.tan(angle*math.pi/180)
                if width>=maxw*2:
                    obj.append(Cone(d1=d, d2=d-groove*2, h=maxw))
                    left=width-maxw*2
                    if left>0.01:
                        obj.append(Cylinder(d=d-groove*2, h=left ))
                    obj.append(Cone(d2=d, d1=d-groove*2, h=maxw, color="blue"))
                else:
                    maxw=(width)/2
                    g=maxw/math.tan(angle*math.pi/180)
                    obj.append(Cone(d1=d, d2=d-g*2, h=maxw))
                    obj.append(Cone(d2=d, d1=d-g*2, h=maxw))
            else:
                obj.append(Cylinderl(d=d-rim*2, h=width-rim2))
                
            if rim>0:
                obj.append(Cylinder(d=d, h=rim2))


        super().__init__(*obj,rim=rim, rim1=rim1, rim2=rim2, angle=angle, **kwargs)

def _sprag_clutch_info(width, depth, angle, ext_width, gap):
    """Returns three values:
    ext_l: length of the slanted part of the extension, 
    flat: lenth of flat part at top and bottom, but
        without corr
    cor: how much the flat part has to be shortened or extended
         (depending on wether this is an inward (groove) or outward (ridge) slant)
    """
    ext_l=depth/math.tan(angle*math.pi/180)
    flat=(width-ext_width)/2
    cor=gap/math.tan(angle*math.pi/180/2)
    cor*=0.70
    if ext_l*2+cor*2>ext_width-0.2:
        raise ValueError("RollerClutch not wide enough")

    return (ext_l, flat, cor)

class RollerClutchWheel(Spinner):
    def __init__(self, d, width=10, gap=0.20, angle=45,
                 depth=2, ext_width=7, **kwargs):
        super().__init__(d=d, width=width, gap=gap, angle=angle, 
                         depth=depth, ext_width=ext_width, **kwargs)

    def _base_shape(self,render):
        ext_l, flat, cor=_sprag_clutch_info(self._width, self._depth, self._angle, self._ext_width, self._gap)
        steps=10 if render.preview else 60

        c1 = Path.circle(d=self._d+self._gap,steps=steps).to3d(-0.1)
        c2 = Path.circle(d=self._d+self._gap,steps=steps).to3d(flat-cor)
        c3 = Path.circle(d=self._d+self._gap-2*self._depth,steps=steps).to3d(flat+ext_l-cor)
        c4 = Path.circle(d=self._d+self._gap-2*self._depth,steps=steps).to3d(self._width-flat-ext_l+cor)
        c5 = Path.circle(d=self._d+self._gap,steps=steps).to3d(self._width-flat+cor)
        c6 = Path.circle(d=self._d+self._gap,steps=steps).to3d(self._width+0.1)

        cc=Snake([c1,c2,c3,c4,c5,c6],mintriangle=0.2)
        return cc._base_shape(render)

class RollerClutchOuter(Spinner):
    def __init__(self, d=None, inner=None, width=10, gap=0.2, angle=45, 
                 depth=3, ext_width=7, wheels=3, wheel_d=6, **kwargs):
        """Params:
        d: diameter
        inner: inner diameter for the clutch
        width: width of the clutch
        gap: gap between moving parts
        angle: angle for extrusion
        depth: depth of the extrusion
        ext_width: width of the extrusion
        wheels: number of wheels
        wheel_d: diameter of the wheels
        """
        if d is None:
            d=inner*2
        if inner is None:
            inner=d/2
        super().__init__(d=d, inner=inner, width=width, gap=gap, 
                         angle=angle, depth=depth, ext_width=ext_width,
                         wheels=wheels, wheel_d=wheel_d, **kwargs)

    def _base_shape(self,render):
        c=Cylinder(d=self._d, h=self._width)
        ext_l, flat, cor=_sprag_clutch_info(self._width, self._depth, self._angle, self._ext_width, self._gap)
        steps=20 if render.preview else 120

        c1 = Path.circle(d=self._inner+2*self._gap,steps=steps).to3d(-0.1)
        c2 = Path.circle(d=self._inner+2*self._gap,steps=steps).to3d(flat+cor)
        c3 = Path.circle(d=self._inner+2*self._gap-self._depth*2,steps=steps).to3d(flat+ext_l+cor)
        c4 = Path.circle(d=self._inner+2*self._gap-self._depth*2,steps=steps).to3d(self._width-flat-ext_l-cor)
        c5 = Path.circle(d=self._inner+2*self._gap,steps=steps).to3d(self._width-flat-cor)
        c6 = Path.circle(d=self._inner+2*self._gap,steps=steps).to3d(self._width+0.1)

        cc=Snake([c1,c2,c3,c4,c5,c6],mintriangle=0.1)
        c-=cc

        return c._base_shape(render)

class RollerClutchInner(Spinner):
    def __init__(self, d=None, inner=None, width=10, gap=0.2, angle=45, 
                 depth=3, ext_width=7, wheels=3, wheel_d=6, wheel_gap=None,
                 **kwargs):
        """Params:
        d: diameter
        inner: inner diameter for the clutch
        width: width of the clutch
        gap: gap between moving parts
        angle: angle for extrusion
        depth: depth of the extrusion
        ext_width: width of the extrusion
        wheels: number of wheels
        wheel_d: diameter of the wheels
        """
        if d is None:
            d=inner*2
        if inner is None:
            inner=d/2
        if wheel_gap is None:
            wheel_gap=gap
        super().__init__(d=d, inner=inner, width=width, gap=gap, 
                         angle=angle, depth=depth, ext_width=ext_width,
                         wheels=wheels, wheel_d=wheel_d, wheel_gap=wheel_gap,
                         **kwargs)

    def _base_shape(self,render):
        # this is done in two parts, first the outer with the groove,
        # then the inner part with the ridge
        c=Cylinder(d=self._d, h=self._width)
        ext_l, flat, cor=_sprag_clutch_info(self._width, self._depth, self._angle, self._ext_width, self._gap)

        rangle = RegPolyMath.angle_delta(self._inner/2, self._wheel_d)
        angle=360/self._wheels+0.1
        ind=self._inner-self._wheel_d*2+self._gap*2-self._wheel_gap*4

        steps=20 if render.preview else 60

        cbr=Path.circle(d=self._inner, steps=steps, a1=0, a2=rangle,left=True)
        cl=Path.circle(d=ind-0.1, steps=steps, a2=0, a1=rangle, left=False)
        cb=cbr+cl
        #cb.append([0,0])
        cb._closed=True

        ctr=Path.circle(d=self._inner-self._depth*2, steps=steps, a1=0, a2=rangle,left=True)
        ct=ctr+cl
        ct._closed=True

        cc=[
            cb.to3d(0),
            cb.to3d(flat-cor),
            ct.to3d(flat+ext_l-cor),
            ct.to3d(self._width-flat-ext_l+cor),
            cb.to3d(self._width-flat+cor),
            cb.to3d(self._width)]

        cc=Snake(cc,mintriangle=0.1)


        rollangle=RegPolyMath.angle_delta(self._inner/2,self._wheel_d)
        lockangle=angle-rollangle
        rollsteps=int(rollangle*steps/360)+1
        if rollsteps<2:
            rollsteps=2
        locksteps=int(lockangle*steps/360)+1
        if locksteps<2:
            locksteps=2
        #print("steps:",steps)
        #print("rollangle:",rollangle)
        #print("rollsteps:",rollsteps)
        #print("lockangle:",lockangle)
        #print("locksteps:",locksteps)

        maxadd=self._depth*2
        ic=Path.ra(lambda t: (ind/2+maxadd-maxadd*t/lockangle, t), 0, lockangle-0.1, locksteps)
        ic+=Path.ra(lambda t: (ind/2, t), lockangle, angle, rollsteps)
        oc=Path.ra(lambda t: (ind/2+self._depth+maxadd-maxadd*t/lockangle, t), 0, lockangle-0.1, locksteps)
        oc+=Path.ra(lambda t: (ind/2+self._depth, t), lockangle, angle, rollsteps)
        ic.append([0,0])
        oc.append([0,0])

        xc=[
            ic.to3d(0),
            ic.to3d(flat+cor),
            oc.to3d(flat+ext_l+cor),
            oc.to3d(self._width-flat-ext_l-cor),
            ic.to3d(self._width-flat-cor),
            ic.to3d(self._width)]

        #ocp=[]
        ic=Snake(xc, mincircle=True, mintriangle=0.1)
        return (cc+ic)._base_shape(render)


class RollerClutch(UnionLike, Spinner):
    def __init__(self, d=None, inner=None, width=10, gap=0.2, angle=45, 
                 depth=None, ext_width=7, wheels=5, wheel_d=None, 
                 wheel_gap=None, **kwargs):
        """Params:
        d: diameter
        inner: inner diameter for the clutch
        width: width of the clutch
        gap: gap between moving parts
        angle: angle for extrusion
        depth: depth of the extrusion
        ext_width: width of the extrusion
        wheels: number of wheels
        wheel_d: diameter of the wheels
        """
        if inner is None:
            inner=d/6*5
            if inner<8:
                inner=d-1

        if wheel_d is None:
            wheel_d=d/6

        if depth is None:
            depth=d/30

        if wheel_gap is None:
            wheel_gap=gap


        o1=RollerClutchOuter(d=d, inner=inner, width=width, gap=gap, 
                            angle=angle, depth=depth, ext_width=ext_width,
                            wheels=wheels, wheel_d=wheel_d, **kwargs)

        o=[o1]
        w=RollerClutchWheel(d=wheel_d, width=width, gap=gap,
                             angle=angle, depth=depth, ext_width=ext_width,
                             **kwargs)
        r=inner/2-wheel_d/2-wheel_gap+gap
        i = RollerClutchInner(d=d, inner=inner, width=width, gap=gap, 
                              angle=angle, depth=depth, ext_width=ext_width,
                              wheels=wheels, wheel_d=wheel_d, wheel_gap=wheel_gap,
                              **kwargs)

        da=RegPolyMath.angle_delta(r,wheel_d/2+gap*2)/180*math.pi
        for e in range(wheels):
            a=2*e*math.pi/wheels
            o.append(w.translate(r*math.cos(a-da),r*math.sin(a-da),0))
            o.append(i.rotate(a/math.pi*180))
            

        #b=Box(inner/2,wheel_d,1).translate(0,-wheel_d,width)
        #o.append(b)
        super().__init__(obj=o, d=d, inner=inner, width=width, gap=gap,
                         angle=angle, depth=depth, ext_width=ext_width,
                         wheels=wheels, wheel_d=wheel_d, wheel_gap=wheel_gap,
                         **kwargs)

