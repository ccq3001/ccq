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
from .shape3d import CCP_Object, Union, Spinner, UnionLike
from .solid import Cylinder, Cone, Box
from .geom import Circle, Line, Vec, RegPolyMath, Mtx2d, Mtx3d
from .path import Path

# from: escapement/EscMechanics.pdf

class Graham1(Spinner):
    def __init__(self, inner_radius=4.5*25.4/2, outer_radius=6*25.4/2,
                    h=2, rotate=3, width=4, thick=0.5*25.4,**kwargs):
        """ rotate: amount helper lines are turned left and right to get the 
        rotate of the pallets"""
        center_y = math.sqrt(2) * outer_radius
        d=(inner_radius+outer_radius)/2
        mainaxis=Line(Vec(0,center_y, 0),Vec(0,0,1))
        super().__init__(d=d, mainaxis=mainaxis, inner_radius=inner_radius,
                         outer_radius=outer_radius,
                         h=h, rotate=rotate, width=width, thick=thick, **kwargs)



    def d2(self,render):
        center = Vec(self._axis.point.x, self._axis.point.y)
        #print("center:",center)

        # line_l0 and line_r0: center lines
        # line_lo0 and line_ro0: line over center line
        # line_lu0 and line_ru0: line under center line

        line_l0=Line(Vec(0,0),Vec.a(135))
        line_r0=Line(Vec(0,0),Vec.a(45))

        line_lo0=Line(Vec(0,0),Vec.a(135-self._rotate))
        line_ro0=Line(Vec(0,0),Vec.a(45+self._rotate))
        line_lu0=Line(Vec(0,0),Vec.a(135+self._rotate))
        line_ru0=Line(Vec(0,0),Vec.a(45-self._rotate))

        # line_*1 for graham
        line_l1=Line(center,Vec.a(225))
        line_r1=Line(center,Vec.a(-45))

        line_lo1=Line(center,Vec.a(225-self._rotate))
        line_ro1=Line(center,Vec.a(-45+self._rotate))
        line_lu1=Line(center,Vec.a(225+self._rotate))
        line_ru1=Line(center,Vec.a(-45-self._rotate))

        p1=line_lo0.intersect(line_lu1)[0]
        p2=line_lu0.intersect(line_lo1)[0]
        #c=Path.create([p1,p2,p3,p4,p5,p6,p7,p8,p9])

        cout=Circle(center,(p2-center).mag())
        cin=Circle(center,(p1-center).mag())

        p4=center+Vec(0,self._thick/2)
        p3=Line(p4,Vec.a(180+24)).intersect(cout)[1]
        p5=Line(p4,Vec.a(-24)).intersect(cout)[1]

        p6=line_ru0.intersect(line_ru1)[0]
        p7=line_ro0.intersect(line_ro1)[0]
        
        p9=center+Vec(0,-self._thick/2)
        p8=Line(p9,Vec.a(-24)).intersect(cin)[1]
        p10=Line(p9,Vec.a(180+24)).intersect(cin)[1]

        c=Path.circle(center,(center-p2).mag(),a1=p2,a2=p3,left=False,dist=0.5)
        c+=[p4]
        c+=Path.circle(center,(center-p6).mag(),a1=p5,a2=p6,left=False,dist=0.5)
        c+=Path.circle(center,(center-p7).mag(),a1=p7,a2=p8,left=True,dist=0.5)
        c._circleto(p9,p10,r=50)
        c._points=c._points[:-1]
        #c+=[p9]
        c+=Path.circle(center,(center-p1).mag(),a1=p10,a2=p1,left=True,dist=0.5)
        c._closed=True

        m=Mtx2d().rotate(1,center)
        return c.apply(m)

    def _base_shape(self,render):
        c=self.d2(render)
        return Extrude(c._points,h=self._width)._base_shape(render)

class EscapeWheel1(CCP_Object):
    def __initsig__(self, inner_radius=4.5*25.4/2, outer_radius=6*25.4/2,
                    teeth=30, a1=15, a2=25, width=4, **kwargs):
        self._d=inner_radius*2
        self._center=Vec(0,0,0)
        self._axis=Line(Vec(0,0,0),Vec(0,0,1))
        pass

    def d2(self,render):


        cin=Circle(Vec(0,0),self._inner_radius)
        cout=Circle(Vec(0,0),self._outer_radius)

        p1=Vec(-self._inner_radius,0)
        l1=Line(p1,Vec.a(180-self._a2))
        p2=cout.intersect(l1)[1]
        a=p2.angle(Vec(1,0))
        a-=RegPolyMath.angle_delta(self._outer_radius,render.nozzle)
        p3=cout.point(a)

        l1=Line(p3,Vec.a(-self._a1))
        p4=cin.intersect(l1)[0]

        c1=Path.create([p1,p2,p3,p4])
        c=c1.copy()

        for i in range(self._teeth-1):
            c+=c1.rotate((-1-i)*360/self._teeth)
        c._closed=True
        return c

    def _base_shape(self,render):
        c=self.d2(render)
        return Extrude(c._points,h=self._width)._base_shape(render)

class NailAxis(UnionLike,Spinner):
    """Square axis with two nails, that will be showing 'delta' under the axis,
    offset1 and offset2 are distance of the nails from the two ends of the axis"""
    def __init__(self, x, y, z, nail, offset1=None, offset2=None,
                 delta=None, clearance=0.2):
        if delta is None:
            delta=z/2
        base = Box(x, y, z)
        if offset1 is None:
            offset1=nail._head_d
        if offset2 is None:
            offset2=offset1
        d=math.sqrt((delta+z)*(delta+z)+x*x/4)
        mainaxis=Line(Vec(offset1,0,0),Vec(1,0,0))
        n=nail.color("gray")
        n2=nail.color("gray").translate(x-offset1-offset2,0,0)
        cut1=Box(offset1+nail._head_d/2+clearance*2, nail._head_d+clearance*2, n._head_h+clearance*2)
        cut1=cut1.translate(-clearance-offset1,
                            -nail._head_d/2-clearance,
                            nail._h-clearance-n._head_h)
        bcut1=Box(offset1+nail._d/2+clearance*2, nail._d+clearance*2, n._h+clearance*2)
        bcut1=bcut1.translate(-clearance-offset1,
                            -nail._d/2-clearance,
                            -clearance)
        cut2=Box(offset2+nail._head_d/2+clearance*2, nail._head_d+clearance*2, n._head_h+clearance*2)
        cut2=cut2.translate(x-offset1-offset2-nail._head_d/2-clearance,
                            -nail._head_d/2-clearance,
                            nail._h-clearance-n._head_h)
        bcut2=Box(offset2+nail._d/2+clearance*2, nail._d+clearance*2, n._h+clearance*2)
        bcut2=bcut2.translate(x-offset1-offset2-nail._d/2-clearance,
                            -nail._d/2-clearance,
                            -clearance)
        base=base.translate(-offset1,-y/2,delta)
        base=base-cut1-cut2-bcut1-bcut2

        bbox=(Vec(-offset1,-y/2,0),Vec(x-offset1,y/2,z+delta))
        super().__init__(mainaxis=mainaxis, d=d, obj=[base, n, n2], bbox=bbox, delegate=base, nail=nail, offset1=offset1, offset2=offset2, delta=delta)

class PendulumAttach1(Spinner):
    def __init__(self, diam=0.5*25.4+0.3,**kwargs):
        b=Vec(diam+3, diam+3, 3*diam+2)
        b=0.5*b
        bbox=[-b,b]
        super().__init__(d=diam*2, bbox=bbox, mainaxis=Line(Vec(0,0,0),Vec(0,0,1)), diam=diam,
                         **kwargs)
        self._mtx._rotate_x(-90)

    def _base_shape(self,render):
        bb=self._bbox[1]
        b=Box(bb.x*2,bb.y*2,bb.z*2,center=True)
        c=Cylinder(d=self._diam, h=self._diam*1.5+1).translate(0,0,-self._diam*1.5-1)
        c1=Cylinder(d=3,h=self._diam).rotate_x(90).translate(0,0,-self._diam)

        return (b-c-c1)._base_shape(render)
