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
import ccq
import random
import traceback

from .shape3d import CCP_Object, Union, Difference, Noop
from .tag import Tag
from .solid import Box, Cylinder, Cone, RoundHole
from .geom import Vec, Mtx3d


SOCKET_HEAD=1
LOW_HEAD=2
BUTTON_HEAD=3
SOCKET_FLAT=4
SOCKET_SET=5

HEX_NUT=100
SQUARE_NUT=200
LOCK_HEX_NUT=300

class SocketHead(Cylinder):
    def __init__(self, m, h=None, **kwargs):
        super().__init__(d=m*1.9,h=m,**kwargs)

    def maxradius(self):
        return self._r

class LowHead(Cylinder):
    def __init__(self, m, h=None, **kwargs):
        super().__init__(d=m*1.9, h=m/2,**kwargs)

    def maxradius(self):
        return self._r

class SocketFlat(Cone):
    def __init__(self, m, h=None, **kwargs):
        super().__init__(d1=0.01, d2=m*2.5, h=m*2.5/2,**kwargs)
        self._mtx._translate(0,0,-m*2.5/2)

    def maxradius(self):
        return self._r2


class ButtenHead(Cone):
    def __init__(self, m, h=None, **kwargs):
        super().__init__(d1=m*1.9, d2=m, h=m/2,**kwargs)

    def maxradius(self):
        return self._r1



class MScrew(Union):
    def __init__(self, m, h, head=SOCKET_HEAD,**kwargs):
        body=Cylinder(d=m, h=h).translate(0,0,-h)
        super().__init__(body,m=m,h=h,head=head,**kwargs)
        if head==SOCKET_HEAD:
            self._obj.append(SocketHead(m,h))
        elif head==LOW_HEAD:
            self._obj.append(LowHead(m,h))
        elif head==BUTTON_HEAD:
            self._obj.append(ButtenHead(m,h))
        elif head==SOCKET_FLAT:
            self._obj.append(SocketFlat(m,h))

    def cutout(self, clearance=0.1, vertical_clearance=0.5,
               above=0, below=0, **kwargs):
        """ 
        clearance: added to radius, clearance expression
        vertical_clearance: added to height, deprecated
        above: cutout for head if >0, or remove some
        of the hole
        below: 0: cut to end of screw. >0: cut more, <0 cut less
        vertical_clearance: always added after the hole is calculate
                            and only if the hole is below the screw
                            or above the screw (not the head!)
        """

        h = self._h # heigt of screw without head in most casesj
        b = self._h+below
        a = above
        # note: below is positive, even though it goes down
        # and at this point b is the distance from the top
        # to the bottom of the hole

        if a<=-b or b<0 or a<-self._h: # makes no sense??
            return Noop()

        if b>=self._h:
            b+=vertical_clearance

        if self._head==SOCKET_FLAT and a>-self._m/2*1.5:
            limit = self._m/2 * 1.5
            r=[]
            h=[]
            if b > limit:
                r.append(self._m/2)
                r.append(self._m/2)
                h.append(b-limit)
            else:
                r.append(self._m/2*2.5-b)
                h.append(b)
                limit = b
            if a>0:
                r.append(self._m/2*2.5)
                h.append(limit)
                r.append(self._m/2*2.5)
                h.append(a)
            else:
                r.append(self._m/2*2.5+a)
                h.append(limit+a)
            rh= RoundHole(
                    r=r,h=h, **kwargs).translate(0,0,-b)

        else:
            if a<=0:
                rh= RoundHole(r=self._m/2,
                    h=b+a, **kwargs).translate(0,0,-b)
                # single hole needed
            else:
                mx=self._m/2
                if len(self._obj)==2:
                    mx=self._obj[1].maxradius()
                rh= RoundHole(
                    r=[self._m/2, 
                       self._m/2,
                       mx,
                       mx],
                    h=[b,
                       0,
                       a+vertical_clearance],
                    **kwargs).translate(0,0,-b)
        rh._mtx=rh._mtx*self._mtx.copy()
        rh._inflation=clearance
        return rh

    def as_hole(self, inflation=None):
        return self.cutout(clearance=inflation)

# Constants for indexing the list
HEX_THREAD_PITCH = 0
HEX_WIDTH_ACROSS_FLATS_MAX = 1
HEX_WIDTH_ACROSS_FLATS_MIN = 2
HEX_WIDTH_ACROSS_CORNERS_MIN = 3
HEX_THICKNESS_MAX = 4
HEX_THICKNESS_MIN = 5
HEX_THICKNESS_ACT = 6

# Dictionary with nominal size as keys and lists as values
metric_hex_nuts = {
    1.6: [0.35,  3.2, 3.02, 3.41,   1.3,  1.05, 1.3],
    2:   [0.4,   4,   3.82, 4.32,   1.6,  1.35, 1.6],
    2.5: [0.45,  5,   4.82, 5.45,   2,    1.75, 2],
    3:   [0.5,   5.5, 5.32, 6.01,   2.4,  2.15, 2.3],
    4:   [0.7,   7,   6.78, 7.66,   3,    2.9,  3],
    5:   [0.8,   8,   7.78, 8.79,   4.7,  4.4,  4.7],
    6:   [1,    10,   9.78, 11.05,  5.2,  4.9,  5.2],
    8:   [1.25, 13,  12.73, 14.38,  6.8,  6.44, 6.8],
    10:  [1.5,  16,  15.73, 17.77,  8.4,  8.04, 8.4],
    12:  [1.75, 18,  17.73, 20.03, 10.8, 10.37,10.8],
    14:  [2,    21,  20.67, 23.35, 12.8, 12.1, 12.8],
    16:  [2,    24,  23.67, 26.75, 14.8, 14.1, 14.8],
    20:  [2.5,  30,  29.16, 35.03, 18,   16.9, 18],
    24:  [3,    36,  35,    39.55, 21.5, 20.2, 21.5],
    30:  [3.5,  46,  45,    50.85, 25.6, 24.3, 25.6],
    36:  [4,    55,  53.8,  60.78, 31,   29.4, 31],
    42:  [4.5,  65,  63.1,  71.3,  34,   32.4, 34],
    48:  [5,    75,  73.1,  82.6,  38,   36.4, 38],
    56:  [5.5,  85,  82.8,  93.56, 45,   43.4, 45],
    64:  [6,    95,  92.8, 104.86, 51,   49.1, 51],
}

SQ_WIDTH_ACROSS_FLATS = 0
SQ_THICKNESS = 1
SQ_THREAD_PITCH = 2
SQ_WIDTH_ACROSS_CORNERS = 3
def calculate_e(s):
    return math.sqrt(2) * s 
square_nuts = {
    3: [5.5, 2, 0.5, calculate_e(5.5)],
    4: [7,   2, 0.7, calculate_e(7)],
    5: [8,   3, 0.8, calculate_e(8)],
    5: [11,  4, 0.8, calculate_e(11)],
    6: [10,  3, 1,   calculate_e(10)],
}


class MNut(Difference):
    # for 1.6, 2, 2.5, 3, 4, 5: (maxd, height)
    #_hex=[(1.6,1.6),(2,2),(2.5,2.5),(3,3),(4,4),(5,5)]
    def __init__(self, m, offset=0, form=HEX_NUT, t=None, d=None, rotate=0, **kwargs):
        """Create nut
        parameters:
        'm': either a MScrew, or a number (diameter of screw)
        'offset': ignored if m is a number, otherweise if positive 
                  distance from top of screw to nut, or bottom of screw
                  to nut if negative.
        'form'  : either HEX_NUT, SQUARE_NUT or LOCK_HEX_NUT,
        't'     : thickness of nut, usually set automatically
        'd'     : diameter of nut, corner-to-corner, usually set
                  automatically.
        'rotate : rotation angle for nut, similar to polygons, so
                  1: rotates by one corner, 0.5 by half of that.
                  This will affect the cutout rotation too
        """
        screw=None
        mtx=ccq.Mtx3d()
        if type(m)==MScrew:
            screw=m
            m=screw._m
            mtx=screw._mtx.copy()


        if form==HEX_NUT or form==LOCK_HEX_NUT:
            c=6;
            if int(m)-m==0 and int(m) in metric_hex_nuts:
                dd=metric_hex_nuts[int(m)][HEX_WIDTH_ACROSS_CORNERS_MIN]
                hh=metric_hex_nuts[int(m)][HEX_THICKNESS_ACT]
            elif m in metric_hex_nuts:
                dd=metric_hex_nuts[m][HEX_WIDTH_ACROSS_CORNERS_MIN]
                hh=metric_hex_nuts[m][HEX_THICKNESS_ACT]
            else:
                raise ValueError("Invalid hex nut dimensions")
            if form==LOCK_HEX_NUT:
                hh*=1.8
        elif form==SQUARE_NUT:
            c=4
            if int(m)-m==0 and int(m) in square_nuts:
                dd=square_nuts[int(m)][SQ_WIDTH_ACROSS_CORNERS]
                hh=square_nuts[int(m)][SQ_THICKNESS]
            else:
                raise ValueError("Invalid square nut dimensions")
        else:
            raise ValueError("Invalid nut form")
        t=t if t is not None else hh
        d=d if d is not None else dd

        if screw is not None:
            if offset<0:
                offset=screw._h+offset-t
            mtx._translate(0,0,-t-offset)
        if rotate>0:
            mtx=ccq.Mtx3d()._rotate_z(360/c*rotate)*mtx

        super().__init__(ccq.RegPolygon(points=c,start=0.5,d=d,h=t),
                         ccq.Cylinder(d=m, h=t+1).translate(0,0,-0.5),
                         form=form, screw=screw, offset=offset,
                         t=t, m=m, mtx=mtx, **kwargs)

    def cutout(self, clearance=0.1, depth=0, above=None, below=None, hole_rot=0,
               cutout_top=None, cutout_top_rotate=None,
               cutout_bottom=None, cutout_bottom_rotate=None,):
        """ Create a hole for a nut

        Parameters
        ----------
        clearance : float
            The clearance around the nut, left, right, above and below,
        depth : float
            The depth of the cutout of the nut needs to slide into a slot
        above : float
            The length of the screw hole from the top of the nut up
            default: to top of screw, or nothing if no screw is given
        below : float
            The length of the screw hole from the bottom of the nut down
        hole_rot : float
            The rotation of the hole, useful when there is a cutout for the hole
            for horizontal holes
        hole_cutout:
            passed to RoundHoles as the cutout
        """
        r_small = self._obj[0].radius(0.5)+clearance
        r_large = self._obj[0].long_radius(r_small)
        t = self._obj[0]._h+2*clearance
        y = r_large * 2
        if self._form==SQUARE_NUT:
            y = r_small * 2
        p = ccq.RegPolygon(points=self._obj[0]._points,start=0.5,r=r_large,h=t)
        b = ccq.Box(x=r_small*2,y=r_large+depth,z=t).translate(-r_small,0,0)
        above_len=above
        if above is None and self._screw is not None:
            above_len = self._offset

        res = p+b
        if above_len is not None and above_len > 0:
            if self._screw is not None:
                above_hole=self._screw.cutout(clearance=clearance,vertical_clearance=0,
                                         above=above_len-self._offset,
                                         below=-self._screw._h+self._offset,
                                         cutout=r_small*2,
                                         cutout_top=cutout_top,
                                         cutout_top_rotate=cutout_top_rotate)
                above_hole._chain(self._mtx.inverse())._translate(0,0,clearance)
            else:
                above_hole=ccq.RoundHole(d=self._m+clearance*2,
                                         h=above_len,cutout=r_small*2,
                                         cutout_top=cutout_top, cutout_top_rotate=cutout_top_rotate).translate(0,0,t)
            above_hole._layer_norm=set()
            res+=above_hole

        below_len = below
        if below is None and self._screw is not None:
            below_len = self._screw._h - self._offset - t + 2*clearance

        if below_len is not None and below_len > 0:
            below_hole=ccq.RoundHole(d=self._m+clearance*2,h=below_len,cutout=r_small*2,
                                     cutout_top=cutout_bottom,
                                     cutout_top_rotate=cutout_bottom_rotate).rotate_x(180)
            below_hole._layer_norm=set()
            res+=below_hole

        res._translate(0, 0, -clearance)
        res._layer_norm[Vec(0,0,1)]=t
        res._layer_norm[Vec(0,0,-1)]=0
        return res._chain(self._mtx)


class MWasher(Difference):
    def __init__(self, m, h=None, d=None, **kwargs):
        h=h if h is not None else m/5
        d=d if d is not None else m*2
        super().__init__(ccq.Cylinder(d=d,h=h),
                         ccq.Cylinder(d=m, h=h+1).translate(0,0,-0.5),
                         **kwargs)


class MNail(Union):
    def __init__(self, d, h, head_d=None, head_h=None, **kwargs):
        objs= [Cylinder(d=d, h=h-d).translate(0,0,d),
               Cone(h=d, d2=d, d1=0.01)]

        if head_d is not None and head_h is not None:
            objs.append(Cylinder(d=head_d, h=head_h).translate(0,0,h-head_h))

        super().__init__(*objs, d=d, h=h, head_d=head_d, head_h=head_h, **kwargs)
