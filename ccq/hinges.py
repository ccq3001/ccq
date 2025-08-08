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

from .shape3d import Render, CCP_Object, Spinner, Union
from .solid import Cylinder, Box
from .geom import Mtx3d


class BarrelHinge(CCP_Object):
    def __init__(self, inner_d=2, outer_d=4, elems=None, thick=2, thick1=None, thick2=None,
                 delta=0, delta1=None, delta2=None, barrelclearance=0.15,
                 horizontalclearance=0.15, fixlen=None, len=None, len1=None, len2=None, maxbarrel=None, width=10,
                 angle=180, maxangle=180, maxangle_clearance=0.05,
                 **kwargs):
        """ Create a barrel hinge, flat with rotation around y-axis
        and to by printed in that orientation, it cannot be flipped
        easily, and must be printed without support.
        inner_d: inner diameter of the barrel
        outer_d: outer diameter of the barrel
        width: width of hinge
        len: length of each side, measured from center
        maxbarrel: max length of one barrel 
        fixlen: length of fixed elements
        elems: number of barrel elements (instead of maxbarrel)
        thick: thickness of hinge
        delta: distance from center to start of full hinge
        barrelclearance: distance between inner and outer barrel
        horizontalclearance: distance between inner and outer barrel
        angle: angle between hinge parts, 180 is default and flat, best for printing
        maxangle: how far the hinge can be opened, no effect if <=180
        maxangle_clearance: how much space left when full opening the hinge
        """


        if fixlen is None:
            if width>inner_d*8:
                fixlen=inner_d*2
            else:
                fixlen=width/4

        if maxbarrel is None and elems is None:
            maxbarrel=outer_d*3

        if elems is None:
            elems=math.ceil((width-fixlen-horizontalclearance/2)/(fixlen+maxbarrel))
        if len is None:
            len=outer_d*2
        if len1 is None:
            len1=len
        if len2 is None:
            len2=len

        if thick1 is None:
            thick1=thick
        if thick2 is None:
            thick2=thick
        if delta1 is None:
            delta1=delta
        if delta2 is None:
            delta2=delta


        super().__init__(inner_d=inner_d, outer_d=outer_d, elems=elems, thick1=thick1,
                         thick2=thick2, barrelclearance=barrelclearance,
                         horizontalclearance=horizontalclearance,len1=len1,len2=len2,
                         fixlen=fixlen, maxbarrel=maxbarrel, width=width,
                         delta1=delta1, delta2=delta2, angle=angle, maxangle=maxangle,
                         maxangle_clearance=maxangle_clearance,**kwargs)

    def hole2(self):
        """Return cut for additional material on the second hinge part"""
        sz=(self._width-self._fixlen+self._horizontalclearance)/self._elems
        bl=sz-self._horizontalclearance-self._fixlen
        barrel=Cylinder(d=self._outer_d+2*self._barrelclearance,h=self._width+self._horizontalclearance*2).translate(0,0,-self._horizontalclearance).rotate_z(self._angle-180)

        u=barrel

        fix=Box(y=self._outer_d*2,x=self._delta2,z=bl+2*self._horizontalclearance,
                ).translate(-self._delta2,-self._outer_d/2,self._fixlen-self._horizontalclearance)

        barrelcut= Box(y=self._thick1+self._outer_d+self._maxangle_clearance,x=3*self._len2,z=bl+2*self._horizontalclearance
                       ).translate(0,self._outer_d/2-self._thick1-self._outer_d,-self._horizontalclearance).rotate_z(self._maxangle-180)

        bcuts=barrelcut.translate(0,0,self._fixlen)
        for e in range(self._elems+1):
            if e<self._elems:
                u+=fix.translate(0,0,e*sz)
            if e>1:
                bcuts+=barrelcut.translate(0,0,(e-1)*sz+self._fixlen)

        if self._maxangle>180:    
            u+=bcuts

        return u.rotate_x(-90)

    def hole1(self):
        """Return cut for additional material on the firstj hinge part"""
        sz=(self._width-self._fixlen+self._horizontalclearance)/self._elems
        bl=sz-self._horizontalclearance-self._fixlen
        barrel=Cylinder(d=self._outer_d+2*self._barrelclearance,h=self._width+self._horizontalclearance*2).translate(0,0,-self._horizontalclearance).rotate_z(self._angle-180)

        u=barrel

        f2=Box(y=self._outer_d*2,x=self._delta1,z=self._fixlen-self._horizontalclearance
               ).translate(0,-self._outer_d/2,0
               )._rotate_z(self._angle-180)

        fixcut=Box(y=self._outer_d+self._maxangle_clearance,x=3*self._len1,z=self._fixlen+self._horizontalclearance 
                   ).translate(-3*self._len1,-self._outer_d/2,-self._horizontalclearance
                   ).rotate_z(180-self._maxangle
                   )._rotate_z(self._angle-180)

        fcuts=fixcut
        for e in range(self._elems+1):
            u+=f2.translate(0,0,e*sz)
            fcuts+=fixcut.translate(0,0,e*sz)

        if self._maxangle>180:    
            u+=fcuts

        return u.rotate_x(-90)

    def _base_shape(self,render):
        ci=Cylinder(d=self._inner_d,h=self._width)
        #cl=Cylinder(d=self._outer_d,h=self._fixlen-self._horizontalclearance/2)

        u=ci #+Cylinder(d=9,h=self._horizontalclearance)
        sz=(self._width-self._fixlen+self._horizontalclearance)/self._elems
        bl=sz-self._horizontalclearance-self._fixlen
        barrelcut= Box(y=self._thick1+self._outer_d+self._maxangle_clearance,x=3*self._len2,z=bl+2*self._horizontalclearance
                       ).translate(0,self._outer_d/2-self._thick1-self._outer_d,-self._horizontalclearance).rotate_z(self._maxangle-180)
        barrel=((Cylinder(d=self._outer_d,h=bl)
                 +Box(y=self._thick1,x=self._len1,z=bl).translate(0,self._outer_d/2-self._thick1,0)
                 )
                -Cylinder(d=self._inner_d+2*self._barrelclearance,h=bl+1).translate(0,0,-0.5)
               ).rotate_z(self._angle-180)

        fix=(Cylinder(d=self._outer_d,h=self._fixlen-self._horizontalclearance)
             +Box(y=self._thick2,x=self._len2,z=self._fixlen-self._horizontalclearance).translate(-self._len2,self._outer_d/2-self._thick2,0))
        fixcut=Box(y=self._outer_d+self._maxangle_clearance,x=3*self._len1,z=self._fixlen+self._horizontalclearance 
                   ).translate(-3*self._len1,-self._outer_d/2,-self._horizontalclearance).rotate_z(180-self._maxangle)

        #print("elems:",self._elems, "thick:",self._thick1, self._thick2, "d:",self._inner_d, self._outer_d)
        fcuts=fixcut
        bcuts=barrelcut.translate(0,0,self._fixlen)
        for e in range(self._elems+1):
            u+=fix.translate(0,0,e*sz)
            fcuts+=fixcut.translate(0,0,e*sz)
            if e>0:
                u+=barrel.translate(0,0,(e-1)*sz+self._fixlen)
                if e>1:
                    bcuts+=barrelcut.translate(0,0,(e-1)*sz+self._fixlen)
        #bcuts._show=True

        b1=Box(x=self._len2-self._delta2,y=self._thick2,z=self._width).translate(-self._len2,self._outer_d/2-self._thick2,0)
        b2=Box(x=self._len1-self._delta1,y=self._thick1,z=self._width
               ).translate(self._delta1,self._outer_d/2-self._thick1,0)
        if self._maxangle>180:    
            b1=b1-bcuts
            b2=b2-fcuts
        b2._rotate_z(self._angle-180)
        #b2=b2-fcuts
        c=Cylinder(d=self._outer_d+self._barrelclearance*2,h=self._width+1).translate(0,0,-0.5)
        u+=(b1+b2)-c

        return u.rotate_x(-90).shape(render)

class RectBracket(Union):
    """A bracket to hold some square box in place, the bracket goes along the x axis.
       0/0 is the corner of the original box/the opening"""
    def __init__(self, w=1, h=1, wide=None, thick=1, feet=None, holes=0, d=2, **kwargs):
        """
        A bracket to hold some square box in place
        w: width of the box to hold
        h: height of the box to hold
        wide: how wide the bracket should be
        thick: thickness of bracket
        feet: length of feet
        holes: number of holes for each foot for screws or other connectors,
                should be 0, 1 or 2
        d: diameter of holes
        """

        if wide is None:
            wide=w*0.25
        if feet is None:
            feet=wide

        top=Box(x=w+thick,y=wide,z=thick).translate(-thick/2,0,h)
        v1=Box(x=thick,y=wide,z=h+thick)._translate(-thick,0,0)
        v2=v1.translate(thick+w);
        f1=Box(x=feet+thick,y=wide,z=thick)
        f1._translate(-feet-thick,0,0)
        if holes==1:
            f1._connectors=[Mtx3d()._translate(f1._point("Z"))]
        elif holes==2:
            f1._connectors=[Mtx3d()._translate(f1._point("Z"))._translate(0,-feet/4,0),
                            Mtx3d()._translate(f1._point("Z"))._translate(0,feet/4,0)]
        f2=f1.translate(feet+w+thick)

        super().__init__(top,v1,v2,f1,f2,w=w, h=h, wide=wide, thick=thick, feet=feet, holes=holes, d=d, **kwargs)
        self._connectors=f1.connections()+f2.connections()
