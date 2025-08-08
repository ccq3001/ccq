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
import math
import matplotlib.pyplot as plt
import numpy as np
import re

from .utils import expose_function, to_python
from .geom import Vec, Mtx3d, Mtx2d, Line, RegPolyMath, Plane, Circle, LineSegment

# points that together form a curve, possibly closed

_weight = [-1/16.0, 9/16.0, 9/16.0, -1/16.0];
_weight0 = [6/16.0, 11/16.0, -1/16.0];
_weight2 = [1/2.0, 1/2.0];

JOIN_BEVEL=1
JOIN_ROUND=2
JOIN_MITER=3
JOIN_MINMITER=3
# for non closed path
CAP_ROUND=10  
CAP_SQUARE=11
CAP_BUTT=12
# for closed path
PATH_BOTH = 21
PATH_LEFT = 22
PATH_RIGHT = 23
PATH_INNER = 24
PATH_OUTER = 25

# Interpolate on an open-ended path, with discontinuity at start and end.
# Returns a point between points i and i+1, weighted. 2d and 3d
def _interpolateOpen(path, i):
    n=len(path)
    if i==0:
        if n==2:
           return (path[i]     * _weight2[0] +
                   path[i + 1] * _weight2[1])
        else:
           return (path[i]     * _weight0[0] +
                  path[i + 1] * _weight0[1] +
                  path[i + 2] * _weight0[2])
    elif i<n-2:
        return (path[i - 1] * _weight[0] +
               path[i]     * _weight[1] +
               path[i + 1] * _weight[2] +
               path[i + 2] * _weight[3])
    elif i<n-1:
        return (path[i - 1] * _weight0[2] +
               path[i]     * _weight0[1] +
               path[i + 1] * _weight0[0])
    else:
        path[i]



# Use this to interpolate for a closed loop.
def _interpolateClosed(path, i):
    n=len(path)
    return (path[(i + n - 1) % n] * _weight[0] +
            path[i]               * _weight[1] +
            path[(i + 1) % n]     * _weight[2] +
            path[(i + 2) % n]     * _weight[3])

# helper function for bezier
def _de_casteljau(points, t):
    while len(points) > 1:
        new_points = []
        for i in range(len(points) - 1):
            new_point = (1 - t) * points[i] + t * points[i + 1]
            new_points.append(new_point)
        points = new_points
    return points[0]

class _SVG_PATH(object):
    _tokenre = re.compile(r'(([mlhvcsqtazMLHVCSQTAZ])|(-?\d*(\.\d*)?([eE][+-]?\d+)?))')
    _spacere = re.compile(r'([mlhvcsqtazMLHVCSQTAZ])(\S)')
    _spacere2 = re.compile(r'(\S)([mlhvcsqtazMLHVCSQTAZ])')
    lens= { "m":2, "l":2, "h":1, "v":1, "c":6, "s":4, "q":4, "t":2, "a":7, "z":0, }

    def __init__(self,path,dist=0.3):
        p=_SVG_PATH._tokenre.sub(r'\1 ',path).replace(","," ")
        p=p.split()
        for n in range(len(p)):
            try:
                p[n]=float(p[n])
            except Exception:
                pass

        self.dist=dist
        self.cur=Path2d()
        self.curves=[self.cur]
        self.last_bezier=None
        self.last_cbezier=None
        lastcmd=""
        while len(p):
            if type(p[0])==str:
                lastcmd=p[0]
                p=p[1:]
            if lastcmd!="C" and lastcmd!="c" and lastcmd!="S" and lastcmd!="s":
                self.last_bezier=None
            if lastcmd!="Q" and lastcmd!="q" and lastcmd!="T" and lastcmd!="t":
                self.last_cbezier=None

            curpos=len(self.cur._points)
            #print("cmd",lastcmd,p[0:_SVG_PATH.lens[lastcmd.lower()]])
            res=getattr(self,lastcmd)(p)
            if curpos>len(self.cur._points):
                curpos=0
            #print(" ->["+str(curpos)+":"+str(len(self.cur._points)-curpos)+"]: ", " ".join([str(x) for x in self.cur._points[curpos:]]))
            p=p[res:]

        if len(self.cur._points)==0:
            self.curves=self.curves[:-1]

    def _unrel(self,p,*pts):
        if len(self.cur._points)==0:
            if len(self.curves)>1:
                prev=self.curves[-2]._points[-1]
            else:
                prev=Vec(0,0)
        else:
            if self.cur._closed:
                prev=self.cur._points[0]
            else:
                prev=self.cur._points[-1]
        for i in pts:
            p[i]+=prev.x
            p[i+1]+=prev.y

    # each commmand must add to the curve, and possibly create
    # a new one. Must return the number of argumets consumed
    # (excluding the command). All arguments should be floats.
    def m(self,p):
        self._unrel(p,0)
        return self.M(p)

    def M(self,p):
        v=Vec(p[0],p[1])
        if len(self.cur._points)==0:
            self.cur._points.append(v)
        else:
            self.cur=Path2d([v])
            self.curves.append(self.cur)
        return 2

    def l(self,p):
        self._unrel(p,0)
        return self.L(p)

    def L(self,p):
        v=Vec(p[0],p[1])
        self.cur._points.append(v)
        return 2

    def h(self,p):
        prev=self.cur._points[-1]
        p[0]+=prev.x
        return self.H(p)

    def H(self,p):
        v=Vec(p[0],self.cur._points[-1].y)
        self.cur._points.append(v)
        return 1

    def v(self,p):
        prev=self.cur._points[-1]
        p[0]+=prev.y
        return self.V(p)

    def V(self,p):
        v=Vec(self.cur._points[-1].x,p[0])
        self.cur._points.append(v)
        return 1

    def c(self,p):
        self._unrel(p,0,2,4)
        return self.C(p)

    def C(self,p):
        v1=Vec(p[0],p[1])
        v2=Vec(p[2],p[3])
        v3=Vec(p[4],p[5])
        self.last_bezier=v2
        self.cur._bezierto([v1,v2,v3],self.dist)
        return 6

    def s(self,p):
        self._unrel(p,0,2)
        return self.S(p)

    def S(self,p):
        if self.last_bezier is None:
            v1=Vec(self.cur._points[-1])
        else:
            v1=self.cur._points[-1]+(self.cur._points[-1]-self.last_bezier)

        v2=Vec(p[0],p[1])
        v3=Vec(p[2],p[3])
        self.last_bezier=v2
        self.cur._bezierto([v1,v2,v3],self.dist)
        return 4

    def q(self,p):
        self._unrel(p,0,2)
        return self.Q(p)

    def Q(self,p):
        v1=Vec(p[0],p[1])
        v2=Vec(p[2],p[3])
        self.last_cbezier=v1
        self.cur._bezierto([v1,v2],self.dist)
        return 4

    def t(self,p):
        self._unrel(p,0)
        return self.T(p)

    def T(self,p):
        if self.last_cbezier is None:
            v1=Vec(self.cur._points[-1])
        else:
            v1=self.cur._points[-1]+(self.cur._points[-1]-self.last_cbezier)

        v2=Vec(p[0],p[1])
        self.last_cbezier=v1
        self.cur._bezierto([v1,v2],self.dist)
        return 2

    def a(self,p):
        self._unrel(p,5)
        return self.A(p)

    def A(self,p):
        rx=p[0]
        ry=p[1]
        angle=p[2]
        large=int(p[3])
        sweep=int(p[4])
        v=Vec([p[5],p[6]])
        self.cur._elliptic_arcto(rx,ry,angle,large,sweep,v,dist=self.dist)
        return 7

    def z(self,p):
        return self.Z(p)

    def Z(self,p):
        self.cur._close()
        return 0

@expose_function
class Path(object):
    def __init__(self,points=None, closed=False):
        if self.__class__==Path:
            raise ValueError("Path is an abstract base class")
        if points is None:
            points=[]
        self._points=[ Vec(p) for p in points]
        self._closed=closed

    @staticmethod
    def stroke_endcap(p1, p2, stroke_width=1, cap=CAP_BUTT, dist=1):
        """ returns a curve from right to left of the line p1 - p2, useful as an endcap"""   
        v=(p2-p1).norm()*(stroke_width/2)
        vback=-v
        vleft=v.rotate(90)
        vright=v.rotate(-90)
        a1=v.angle(Vec(1,0))
    
        if cap==CAP_ROUND:
            c=Path.circle_tangent(p1+vright,p1+vright+vback,p1+vback, dist=dist)
            c._circleto(p1+vback+vleft,p1+vleft)
            return c
        if cap==CAP_SQUARE:
            return Path2d([p1+vright,p1+vright+vback,p1+vback+vleft,p1+vleft])
        else:
            return Path2d([p1+vright,p1+vleft])

    def stroke_join(c1,c2,p1,p2,p3,stroke_width=1,join=JOIN_BEVEL,miter_limit=4.0, dist=1):
        """Given a stroke curve so far to p1, add one segment p1-p2, assuming that 
        it gets followed by a segment p2-p3. if c2 is none this is an open curve, otherwise
        c1 is the left and c2 the right side"""
        v1=(p2-p1).norm()*(stroke_width/2)
        v1_left=v1.rotate(90)
        v1_right=v1.rotate(-90)

        v2=(p3-p2).norm()*(stroke_width/2)
        v2_left=v2.rotate(90)
        v2_right=v2.rotate(-90)

        line1_left=Line(p1+v1_left,v1)
        line2_left=Line(p2+v2_left,v2)
        line1_right=Line(p1+v1_right,v1)
        line2_right=Line(p2+v2_right,v2)

        angle=v1.angle_rad(-v2)
        if angle<0.01 or angle>3.13:
            c1._points.append(p2+v1_left)
            if c2 is None:
                c1._points.insert(0,p2+v1_right)
            else:
                c2._points.append(p2+v1_right)
            return

        lim=1/math.sin(angle/2)

        leftp=line1_left.intersect(line2_left)[0]
        rightp=line1_right.intersect(line2_right)[0]
        dleft=(leftp-p1).mag()
        dright=(rightp-p1).mag()

        if abs(dleft-dright)<0.01 or ((join==JOIN_MITER or join==JOIN_MINMITER) and lim<miter_limit):
            c1._points.append(leftp)
            if c2 is None:
                c1._points.insert(0,rightp)
            else:
                c2._points.append(rightp)

        elif join==JOIN_MINMITER:
            extp=p2+((p2-p1).norm()+(p2-p3).norm()).norm()*miter_limit
            if dleft>dright:
                c1._points.append(line1_left.project(extp))
                c1._points.append(line2_left.project(extp))
                if c2 is None:
                    c1._points.insert(0,rightp)
                else:
                    c2._points.append(rightp)
                    
            else:
                c1._points.append(leftp)
                if c2 is None:
                    c1._points.insert(0,line1_right.project(extp))
                    c1._points.insert(0,line2_right.project(extp))
                else:
                    c2._points.append(line1_right.project(extp))
                    c2._points.append(line2_right.project(extp))

        elif join==JOIN_ROUND:
            if dleft>dright:
                c1._points+=Path.circle_tangent(p2+v1_left,leftp,p2+v2_left, dist=dist)._points
                if c2 is None:
                    c1._points.insert(0,rightp)
                else:
                    c2._points.append(rightp)
                    
            else:
                c1._points.append(leftp)
                if c2 is None:
                    c1._points[:0]=Path.circle_tangent(p2+v2_right,rightp,p2+v1_right, dist=dist)._points
                else:
                    c2._points+=Path.circle_tangent(p2+v1_right,rightp,p2+v2_right, dist=dist)._points

        else:
            if dleft>dright:
                c1._points.append(p2+v1_left)
                c1._points.append(p2+v2_left)
                if c2 is None:
                    c1._points.insert(0,rightp)
                else:
                    c2._points.append(rightp)
                    
            else:
                c1._points.append(leftp)
                if c2 is None:
                    c1._points.insert(0,p2+v1_right)
                    c1._points.insert(0,p2+v2_right)
                else:
                    c2._points.append(p2+v1_right)
                    c2._points.append(p2+v2_right)


    def stroke(c, stroke_width, cap=CAP_ROUND, join=JOIN_MITER, select=PATH_BOTH, miter_limit=4.0, dist=1):
        """
        Computes the stroke outline of a given path with specified line cap and join styles.

        Parameters:
            points (list of tuples): The original path as a list of (x, y) tuples.
            stroke_width (float): The width of the stroke.
            cap (int): Line cap style CAP_BUTT, CAP_ROUND or CAP_SQUARE.
            join (int): Line join style JOIN_BEVEL, JOIN_ROUND or JOIN_MITER.
            closed_path (bool): Whether the path is closed.
            miter_limit (float): The miter limit ratio (for 'miter' joins).

        Returns:
            list of Vec: The stroke outline as a list of (x, y) tuples.
        """
        if type(c) == list:
            return [Path.stroke(x, stroke_width, cap, join, select, miter_limit, dist) for x in c]
        c.check()
        if c._closed:
            c1=Path2d([])
            c2=Path2d([])
            for i in range(len(c._points)-2):
                Path.stroke_join(c1,c2,c._points[i],c._points[i+1],c._points[i+2],stroke_width, join, miter_limit, dist=dist)
            Path.stroke_join(c1,c2,c._points[-2],c._points[-1],c._points[0],stroke_width, join, miter_limit, dist=dist)
            Path.stroke_join(c1,c2,c._points[-1],c._points[0],c._points[1],stroke_width, join, miter_limit, dist=dist)

            if select == PATH_LEFT:
                c1._closed=True
                res  = c1
            elif select == PATH_RIGHT:
                c2._closed=True
                res  = c2
            elif select == PATH_OUTER:
                b1=c1.bbox()
                b2=c2.bbox()
                if b1[1][0]>b2[0][1]:
                    res  = c1
                else:
                    res  = c2
                res._closed=True
            elif select == PATH_INNER:
                b1=c1.bbox()
                b2=c2.bbox()
                if b1[1][0]<b2[0][1]:
                    res  = c1
                else:
                    res  = c2
                res._closed=True
            else:
                p = c1._points[0]+(c1._points[-1]-c1._points[0]).norm()*0.001
                c1._points.append(p)
                p = c2._points[0]+(c2._points[-1]-c2._points[0]).norm()*0.001
                c1._points.append(p)
                c1._points+=c2._points[::-1]
                c1._closed=True
                res=c1
            #res._closed=True
        elif select == PATH_BOTH:
            res=Path.stroke_endcap(c._points[0], c._points[1], stroke_width, cap, dist=dist)
            for i in range(len(c._points)-2):
                Path.stroke_join(res,None,c._points[i],c._points[i+1],c._points[i+2],stroke_width, join, miter_limit, dist=dist)
            e=Path.stroke_endcap(c._points[-1], c._points[-2], stroke_width, cap, dist=dist)
            res+=e
            res._closed=True

        else:
            res=Path.stroke_endcap(c._points[0], c._points[1], stroke_width, cap, dist=dist)
            c1=Path2d([res._points[-1]])
            c2=Path2d([res._points[0]])
            for i in range(len(c._points)-2):
                Path.stroke_join(c1,c2,c._points[i],c._points[i+1],c._points[i+2],stroke_width, join, miter_limit, dist=dist)
            e=Path.stroke_endcap(c._points[-1], c._points[-2], stroke_width, cap, dist=dist)
            c1._points.append(e._points[0])
            c2._points.append(e._points[-1])
            if select ==PATH_LEFT or select ==PATH_INNER:
                res=c1
            else:
                res=c2

        return res

    @staticmethod
    def create(points, closed=False):
        if len(points[0])==2:
            return Path2d(points, closed)
        else:
            return Path3d(points, closed)

    @staticmethod
    def svg_polygon(path,dist=0.3):
        """Create polygon path as  per the svg definition"""
        p=_SVG_PATH._tokenre.sub(r'\1 ',path).replace(","," ")
        p=p.split()
        p=[(float(v),float(v2)) for v,v2 in zip(p[::2],p[1::2])]
        return Path2d(p, closed=True)

    @staticmethod
    def svg_path(path,dist=0.3):
        """Create curves from an svg path, without taking into account
        colors, stroke width, etc. Every move command starts a new curve,
        and a list of all the curves is returned. Note that the y
        axis is generally inverted to svg, so most likely the image
        will be upside down and needs to be mirrored at the x axis."""
        p=_SVG_PATH(path,dist)
        return p.curves
            

    @staticmethod
    def elliptic_arc(start, rx, ry, angle, large_arc_flag, sweep_flag, end, points=None, dist=None):
        """
        Generate points along an elliptical arc.
        
        Parameters:
        start, Starting point coordinates
        rx, ry: Radii of the ellipse
        angle: Rotation of the ellipse in degrees
        large_arc_flag: 1 for large arc, 0 for small arc
        sweep_flag: 1 for clockwise, 0 for counterclockwise
        end: End point coordinates
        points: Number of points to generate along the arc
        
        Returns:
        List of (x, y) coordinates along the arc
        """
        if points is None:
            points=20
        elif points is not None:
            dist=None

        # Convert angle to radians
        angle_rad = np.radians(angle)
        
        # Step 1: Transform to origin and rotate to align with coordinate axes
        dx = (start.x - end.x) / 2
        dy = (start.y - end.y) / 2
        
        # Rotate points to eliminate ellipse rotation
        x1 = np.cos(angle_rad) * dx + np.sin(angle_rad) * dy
        y1 = -np.sin(angle_rad) * dx + np.cos(angle_rad) * dy
        
        # Ensure radii are large enough
        rx = abs(rx)
        ry = abs(ry)
        lambda2 = (x1 * x1) / (rx * rx) + (y1 * y1) / (ry * ry)
        if lambda2 > 1:
            rx *= np.sqrt(lambda2)
            ry *= np.sqrt(lambda2)

        # Step 2: Compute center parameters
        sign = -1 if large_arc_flag == sweep_flag else 1
        sq = ((rx * rx * ry * ry) - (rx * rx * y1 * y1) - (ry * ry * x1 * x1)) / \
             ((rx * rx * y1 * y1) + (ry * ry * x1 * x1))
        sq = 0 if sq < 0 else sq
        coef = sign * np.sqrt(sq)
        
        cx1 = coef * ((rx * y1) / ry)
        cy1 = coef * (-(ry * x1) / rx)
        
        # Step 3: Transform back to get center coordinates
        cx = np.cos(angle_rad) * cx1 - np.sin(angle_rad) * cy1 + (start.x + end.x) / 2
        cy = np.sin(angle_rad) * cx1 + np.cos(angle_rad) * cy1 + (start.y + end.y) / 2
        
        # Step 4: Calculate start and end angles
        start_angle = np.arctan2((y1 - cy1) * rx, (x1 - cx1) * ry)
        end_angle = np.arctan2((-y1 - cy1) * rx, (-x1 - cx1) * ry)
        
        # Adjust angles based on sweep flag
        if sweep_flag == 0 and end_angle > start_angle:
            end_angle -= 2 * np.pi
        elif sweep_flag == 1 and end_angle < start_angle:
            end_angle += 2 * np.pi
            
        # Generate points along the arc
        angle_range = np.linspace(start_angle, end_angle, points)
        r = []
        if dist is not None:
            x0 = cx + rx * np.cos(angle_range[0]) * np.cos(angle_rad) - \
                     ry * np.sin(angle_range[0]) * np.sin(angle_rad)
            y0 = cy + rx * np.cos(angle_range[0]) * np.sin(angle_rad) + \
                     ry * np.sin(angle_range[0]) * np.cos(angle_rad)
            x1 = cx + rx * np.cos(angle_range[1]) * np.cos(angle_rad) - \
                     ry * np.sin(angle_range[1]) * np.sin(angle_rad)
            y1 = cy + rx * np.cos(angle_range[1]) * np.sin(angle_rad) + \
                     ry * np.sin(angle_range[1]) * np.cos(angle_rad)
            v0 = Vec(x0, y0)
            v1 = Vec(x1, y1)
            d=(v1-v0).mag()
            dlen=d*len(angle_range)
            points=int(dlen/dist)+1
            angle_range = np.linspace(start_angle, end_angle, points)
        
        for theta in angle_range:
            # Parametric equation of rotated ellipse
            x_point = cx + rx * np.cos(theta) * np.cos(angle_rad) - \
                     ry * np.sin(theta) * np.sin(angle_rad)
            y_point = cy + rx * np.cos(theta) * np.sin(angle_rad) + \
                     ry * np.sin(theta) * np.cos(angle_rad)
            r.append(Vec(x_point, y_point))
        
        if (r[-1]-end).mag()>0.01:
            r.append(end)
        else:
            r[-1]=end
        return Path2d(r)

    @staticmethod
    def circle(center=Vec(0,0), r=1, d=None, a1=0, a2=360, steps=60, dist=None, left=None):
        """ circle around 0, x/y plane, counter clock, starting at x=1, y=0 
            number of steps for full round, a1 and a2 can be Vec(), in which case
            the angle will be calculated from those points to the center.
            if left is True the segment starts a a1 and goes left (couter clock wise), if left is False
            it goes right, and if it is None it goes from a1 to a2.
            if a1 and a2 are Vec the Vec.angle function is used with a
            Vec(1,0)"""
        res=[]
        if d is not None:
            r=d/2

        if type(center)==list:
            center=Vec(center)
        if type(center)==Circle:
            r=center.radius
            center=center.center

        if type(a1)==list:
            a1=Vec(a1)
        if type(a1)==Vec:
            #print("a1:",a1,Vec(1,0).angle_left(a1-center))
            a1=Vec(1,0).angle_left(a1-center)
        if type(a2)==list:
            a2=Vec(a2)
        if type(a2)==Vec:
            #print("a2:",a2,Vec(1,0).angle_left(a2-center))
            a2=Vec(1,0).angle_left(a2-center)

        if left is not None:
            a1=a1%360
            a2=a2%360
            if left:
                if a2<a1:
                    a2+=360
            else:
                if a1<a2:
                    a1+=360

            
        if dist is not None:
            s = RegPolyMath.angle_delta(r,dist) # max angle between two points of the circle
            s = math.ceil(math.fabs(a2-a1)/s)
        else:
            s=math.ceil(math.fabs(a2-a1)*steps/360.0)
        incr=(a2-a1)/s
        #print("a1:",a1," a2:",a2," s:",s," incr:",incr)

        pos=a1
        if a1+360==a2:
            a2-=0.015
        while (incr>0 and pos<=a2+0.01) or (incr<0 and pos>=a2-0.01):
            res+=[Vec(math.cos(pos/180*math.pi)*r, math.sin(pos/180*math.pi)*r)+center]
            pos+=incr
            
        if center.dim==2:
            return Path2d(res, True if a1==0 and a2==360 else False)
        else:
            res=[[i.x, i.y, 0] for i in res]
            return Path3d(res, True if a1==0 and a2==360 else False)

    @staticmethod
    def circle_tangent(p1, p2, p3, r=None, dist=1):
        """add a circle between p1 and p3 such that p1/p2 and p2/p3 are tangents
        to the circle. If r is not set or bigger than the largest possible radius,
        the largest possible radius is used. Works in 2d and 3d. Dist: max distance
        between two points of the circle"""

        p1=Vec(p1)
        p2=Vec(p2)
        p3=Vec(p3)
        l1=Line.pp(p2,p1)
        l3=Line.pp(p2,p3)

        m = Line.pv(p2, l1.vec.norm()+l3.vec.norm())

        alpha=l1.vec.angle(l3.vec)/2 # half angle between two sides
        r1=(p1-p2).mag()*math.tan(alpha*math.pi/180)
        r3=(p3-p2).mag()*math.tan(alpha*math.pi/180)

        # r is radius of circlke
        rmax=min(r1,r3)
        if r is None or r>rmax:
            r=rmax

        #print("r1:",r1)
        #print("r3:",r3)

        cd = r/math.sin(alpha*math.pi/180)   # distance to center of circle from p2
        d = cd * math.cos(alpha*math.pi/180)  # distance from p2 to start and end of circle on sides
        cangle = 180-2*alpha-0.1 # angle for full arc, we deduct 0.1 degree so that the first
        # and last point will not be the same as p1 and p3
        #print("r=",r,"alpha:",alpha, "cd:",cd)

        center = p2+m.vec.norm()*cd
        #print("center:",center)

        # for the points we rotate the neg vector of the m line with radius r from
        # -cange/2 to cangle/2, using the norm of the plane p1, p2, p3 as the rotation
        # axis (in 2d we always rotate along x)
        axis=None
        rv=-m.vec.norm()*r # vector to rotate 
        #print("rv:",rv, r)
        rangle = RegPolyMath.angle_delta(r,dist) # max angle between two points of the circle
        points = max(math.ceil(cangle/rangle),5)

        if p1.dim==3:
            # axis for rotation
            axis=Plane.ppp(p1,p2,p3).norm

        res = []

        for p in range(points+1):
            alpha=cangle*p/points-cangle/2
            if p1.dim==2:
                v=rv.rotate(alpha)
            else:
                v=rv.rotate(alpha, axis)
            res+=[center+v]

        if (p1-res[0]).mag()>(p1-res[-1]).mag():
            res=res[::-1]
        res=[p1]+res+[p3]

        return Path.create(res)


    @staticmethod
    def arc_tangent(p1, p2, p3, dist=1):
        """Add an ellipse (kind of, it is more  a circle squished to fit into
        the points, which is not the same as a real ellipse, use the elliptic_arc
        for a real ellipse))
        between p1 and p3, with p2 being the center"""

        #print("p1:",p1," p2:",p2," p3:",p3)
        x = p1 - p2
        y = p3 - p2

        c = p2 + x + y

        #print("x:",x)
        #print("y:",y)
        #print("c:",c)

        pt = math.ceil((x.mag()+y.mag())/dist)
        
        res = []
        for p in range(pt+1):
            a = (p/pt)*math.pi/2

            res+=[ c-math.cos(a)*y-math.sin(a)*x ]

        return Path.create(res)


    @staticmethod
    def bezier_curve(points, dist=1):
        """return a bezier curve using all points, and create a point
        at least every dist. first and last point are the start and end
        and all other points are control points."""
        points=[Vec(p) for p in points]
        l = 0
        for i in range(len(points) - 1):
            l += (points[i + 1] - points[i]).mag()

        nump = math.ceil(l / dist)
        curve_points = [_de_casteljau(points, t/nump) for t in range(nump + 1)]
        return Path.create(curve_points)

    @staticmethod
    def spoke_hole(n, inner_r, outer_r, width=1, fillet=None, dist=1):
        """Create the hole to cut out from a wheel to get spokes"""

        winner=RegPolyMath.angle_delta(inner_r,width/2)
        wouter=RegPolyMath.angle_delta(outer_r,width/2)
        angle_inner=360/n
        angle_outer=360/n
        if fillet is not None:
            if fillet*2>outer_r-inner_r:
                fillet=(outer_r-inner_r)/2
            mf = RegPolyMath.delta_angle(inner_r, angle_inner-winner*2) /2
            if fillet>mf:
                fillet=mf
            dinner=RegPolyMath.angle_delta(inner_r,fillet)
            douter=RegPolyMath.angle_delta(outer_r,fillet)
            c=Path2d([Vec((inner_r+outer_r)/2,width/2),Vec(inner_r+fillet,width/2)])
            c2=Path.circle(r=inner_r, a1=winner+dinner, a2=angle_inner-winner-dinner, dist=dist)
            c._merge_circle(c2,dist=dist,r=fillet)

            v1=Vec(inner_r,width/2)
            v1._rotate(angle_inner-winner-winner)
            v2=Vec(outer_r,width/2)
            v2._rotate(angle_inner-wouter-wouter)
            v1f=v1+(v2-v1).norm()*fillet
            v2f=v2+(v1-v2).norm()*fillet
            c2=Path2d([v1f,v2f])
            c._merge_circle(c2,dist=dist,r=fillet)
            c2=Path.circle(r=outer_r, a1=angle_outer-douter-wouter, a2=douter+wouter, dist=dist)
            c._merge_circle(c2,dist=dist,r=fillet)
            c2=Path2d([Vec((inner_r+outer_r)/2,width/2),Vec(inner_r+fillet,width/2)])
            c._merge_circle(c2,dist=dist,r=fillet)
            c._points=c._points[1:-2]
            c._closed=True
        else:
            c=Path.circle(r=inner_r, a1=winner, a2=angle_inner-winner, dist=dist)
            c+=Path.circle(r=outer_r, a1=angle_outer-wouter, a2=wouter, dist=dist)
            c._closed=True
        return c

    @staticmethod
    def helix(r=None, r1=None, r2=None, steps=None, dist=None,
              left=True, z=1, a1=0, a2=360):
        """Helix starting with r1 and ending with r2, r1 at a1 and 
        r2 at a2, one round changes height by z. If dist is given
        it calculates the angle at max(r1,r2) and uses it for all points.
        z is the offset per full rotation
        """
        if r1 is None and r2 is None:
            r1=r 
            r2=r
        if r1 is None:
            r1=1
        if r2 is None:
            r2=1
        
        rev=False
        if a1>a2:
            rev=True
            a1,a2=a2,a1
            left = not left

        if steps is None and dist is None:
            dist=1

        if steps is None:
            mr=max(r1,r2)
            d=RegPolyMath.angle_delta(mr,dist)
            steps=int((a2-a1)/d)

        zm=(a2-a1)/360

        pts=[]
        for s in range(steps):
            if left:
                a=a1+s*(a2-a1)/(steps-1)
            else:
                a=a1-s*(a2-a1)/(steps-1)
            if r1>r2:
                r=r1-s*(r2-r1)/(steps-1)
            else:
                r=r1+s*(r2-r1)/(steps-1)

            zs=s*z*(a2-a1)/(steps-1)/360

            p=Vec(math.cos(a/180*math.pi)*r, math.sin(a/180*math.pi)*r, zs)
            pts.append(p)

        if rev:
            pts=pts[::-1]

        return Path.create(pts)


    @staticmethod
    def fibonacci_sphere(samples, r=1):
        points = []
        phi = math.pi * (math.sqrt(5.) - 1.)  # golden angle in radians

        for i in range(samples):
            y = 1 - (i / float(samples - 1)) * 2  # y goes from 1 to -1
            radius = math.sqrt(1 - y * y)  # radius at y

            theta = phi * i  # golden angle increment

            x = math.cos(theta) * radius
            z = math.sin(theta) * radius

            points.append(r*Vec(x, y, z))

        return Path.create(points)


    @staticmethod
    def arch_spiral(a1=None, a2=None, r1=None, r2=None, steps=None, dist=None, 
                    left=True, A=0, B=1, astart=None):
        """create archimedes spiral, start at either angle a1 or radius r1,
        end at a2 or r2, use steps or use points about dist distance.
        astart is the angle where the spiral starts. If not set it starts at a1
        steps: how many angular steps, steps=360 == 1 point per degree
        Formula: r = A + B * angle """

        if r1 is None and a1 is None:
            a1=0
        if r1 is not None and a1 is None:
            a1=(r1-A)/B
        if r2 is None and a2 is None:
            a2=0
        if r2 is not None and a2 is None:
            a2=(r2-A)/B

        if astart is None:
            acorrect=0
        else:
            acorrect=astart-a1

        rev=False
        if a1>a2:
            rev=True
            a1,a2=a2,a1

        if steps is None and dist is None:
            steps=360

        a=a1
        p=[]
        while a<=a2:
            r = A + B * a
            at = a+acorrect
            if rev == left:
                at=acorrect-a

            p.append(Vec(math.cos(at/180*math.pi)*r, math.sin(at/180*math.pi)*r))
            if steps is not None:
                a+=360/steps
            else:
                if r<5:
                    d=10
                if dist>r:
                    d=45
                else:
                    d=RegPolyMath.angle_delta(r,dist)
                    if d>45:
                        d=45
                a+=d

        if rev:
            p=p[::-1]
        return Path.create(p)


    @staticmethod
    def log_spiral(a1=None, a2=None, r1=None, r2=None, steps=None, dist=None, 
                    left=True, A=1, B=math.pi/180, BASE=2.718281828, astart=0):
        """create archimedes spiral, start at either angle a1 or radius r1,
        end at a2 or r2, use steps or use points about dist distance.
        astart is the angle where the spiral starts.
        Formula: r = A * BASE^(B * angle)

        r/A = BASE^(B*angle)
        log_base(r/A) = B * angle
        log(r/A)/(log(BASE)*B) = angle

        """
        if r1 is None and a1 is None:
            a1=0
        if r1 is not None and a1 is None:
            a1=math.log(r1/A)/math.log(BASE)/B
        if r2 is None and a2 is None:
            a2=0
        if r2 is not None and a2 is None:
            a2=math.log(r2/A)/math.log(BASE)/B

        if astart is None:
            acorrect=0
        else:
            acorrect=astart-a1

        rev=False
        if a1>a2:
            rev=True
            a1,a2=a2,a1

        if steps is None and dist is None:
            steps=360

        a=a1
        p=[]
        while a<=a2:
            r = A * math.pow(BASE,B*a)
            at = a+acorrect
            if rev == left:
                at=acorrect-a

            p.append(Vec(math.cos(at/180*math.pi)*r, math.sin(at/180*math.pi)*r))
            if steps is not None:
                a+=360/steps
            else:
                if r<5:
                    d=10
                if dist>r:
                    d=45
                else:
                    d=RegPolyMath.angle_delta(r,dist)
                    if d>45:
                        d=45
                a+=d

        if rev:
            p=p[::-1]
        return Path.create(p)

    @staticmethod
    def golden_spiral(a1=None, a2=None, r1=None, r2=None, steps=None, dist=None, left=True, astart=0):
        golden_ratio = (1 + math.sqrt(5)) / 2
        return Path.log_spiral(a1, a2, r1, r2, steps, dist, left=left, B=1/90, BASE=golden_ratio, astart=astart)

    @staticmethod
    def xy(f=lambda t: (t,t), t1=0, t2=1, steps=10):
        """ Create a 2d curve from a lambda function that returns (x,y) as a vector or a list"""
        p=[]
        t=t1
        delta=(t2-t1)/steps
        
        while t<=t2:
            p.append(Vec(f(t)))
            t+=delta

        return Path.create(p)

    @staticmethod
    def ra(f=lambda t: (t,t), t1=0, t2=1, steps=10):
        """ Create a 2d curve from a lambda function that returns polar coordiates (r,a) as a vector or a list"""
        p=[]
        t=t1
        delta=(t2-t1)/steps
        
        while t<=t2:
            r,a=f(t)
            p.append(Vec(math.cos(a/180*math.pi)*r, math.sin(a/180*math.pi)*r))
            t+=delta

        return Path.create(p)


    @staticmethod
    def xyz(f=lambda t: (t,t, t), t1=0, t2=1, steps=10):
        """ Create a 3d curve from a lambda function that returns (x,y,z) as a vector or a list"""
        p=[]
        t=t1
        delta=(t2-t1)/steps
        
        while t<=t2:
            p.append(Vec(f(t)))
            t+=delta

        return Path.create(p)

    @staticmethod
    def trapezoid(l1=1, l2=None, h=1, offset=None):
        """ Create a trapzoid with the lower left point at 0,0.
        if l2 is not given it is set to l1, if offset is None
        the two lines are centered"""
        if l2 is None:
            l2=l1
        if offset  is None:
            offset=l1/2-l2/2
        c=Path.create([Vec(0,0),Vec(l1,0),Vec(l2+offset,h),Vec(offset,h)])
        #c=Path.create([Vec(0,0),Vec(l1,0),Vec(l1,h),Vec(0,h)])
        c._closed=True
        return c

    @staticmethod
    def merge(c1, c2=None, width=0.01):
        """merge two closed path that should not overlap. If c1 is a list and c2
        is none all Path2d in c1 are merged. Algorithm: Find closest
        point and connect those with a narrow path. Only for 2d path."""
        if type(c1)==Path2d and c2 is None:
            return c1

        if type(c1)==list and c2 is None:
            res=c1[0]
            for i in range(1,len(c1)):
                res=Path.merge(res,c1[i],width)
            return res

        if type(c1)!=Path2d or type(c2)!=Path2d:
            raise Exception("Can only merge 2d paths")

        if not c1._closed or not c2._closed:
            raise Exception("Can only merge closed paths")

        closest=c1.closest(c2)
        if closest is None:
            return None
        
        p1=closest[0] # index of point on path 1
        p2=closest[3] # index of point on path 2
        p1c=closest[1] # coordinates of point on path 1
        p2c=closest[4] # coordinates of point on path 2
        ppd=(p1c-p2c).mag() # distance between the two points

        p1prev=(p1-1)%len(c1._points)
        p1next=(p1+1)%len(c1._points)
        p2prev=(p2-1)%len(c2._points)
        p2next=(p2+1)%len(c2._points)

        p1prev_c=c1._points[p1prev]
        p2prev_c=c2._points[p2prev]
        p1next_c=c1._points[p1next]
        p2next_c=c2._points[p2next]

        # step one: get a small path of witdh and check if it intersects with the left
        # and right line segment on p1 and p2 respecively. If so replace p on that side with 
        # the two intersections`
        normvec=(p1c-p2c).perp().norm()*width*0.5
        line1=Line(p1c+normvec, p2c-p1c)
        line2=Line(p1c-normvec, p2c-p1c)

        p1segprev=LineSegment(p1c,p1prev_c)
        p1segnext=LineSegment(p1c,p1next_c)
        p1prev_inter=p1segprev.intersect(line1)
        p1next_inter=p1segnext.intersect(line2)
        if len(p1prev_inter)==0 and len(p1next_inter)==0:
            # no intersection with the segments, most likely we just need
            # to swap the lines
            l=line1
            line1=line2
            line2=l
            p1prev_inter=p1segprev.intersect(line1)
            p1next_inter=p1segnext.intersect(line2)

        if len(p1prev_inter)==1 and len(p1next_inter)==0:
            # only one segment intersects (well, both probably intersect with the same
            # line, check which one is closer to the other path and use that
            p1next_inter=LineSegment(p1c,p1next_c).intersect(line1)
            if len(p1next_inter)>0 and (p2c-p1next_inter[0]).mag()<(p2c-p1prev_inter[0]).mag():
                l=line1
                line1=line2
                line2=l
                p1prev_inter=[p1c]
            else:
                p1next_inter=[p1c]
        if len(p1prev_inter)==0 and len(p1next_inter)==1:
            # only one segment intersects (well, both probably intersect with the same
            # line, check which one is closer to the other path and use that
            p1prev_inter=LineSegment(p1c,p1prev_c).intersect(line2)
            if len(p1prev_inter)>0 and (p2c-p1prev_inter[0]).mag()<(p2c-p1next_inter[0]).mag():
                p1next_inter=[p1c]
                l=line1
                line1=line2
                line2=l
                swapped=True
            else:
                p1prev_inter=[p1c]

        p1left=None
        p1right=None

        c1start=None
        c1end=None

        if len(p1prev_inter)==1 and len(p1next_inter)==1:
            # good, we can replace p1 with those two points
            p1left=p1prev_inter[0]
            c1start=c1._points[:p1]
            c1start.append(p1left)

            p1right=p1next_inter[0]
            c1end=[p1right]
            c1end+=c1._points[p1+1:]
        else:
            # need different option?
            raise ValueError("p1 is strange")

        p2prev_inter=LineSegment(p2c,p2prev_c).intersect(line1)
        p2next_inter=LineSegment(p2c,p2next_c).intersect(line2)
        swapped=False
        if len(p2prev_inter)==0 and len(p2next_inter)==0:
            # no intersection with the segments, most likely we just need
            # to swap the lines
            l=line1
            line1=line2
            line2=l
            p2prev_inter=LineSegment(p2c,p2prev_c).intersect(line1)
            p2next_inter=LineSegment(p2c,p2next_c).intersect(line2)
            swapped=True

        if len(p2prev_inter)==1 and len(p2next_inter)==0:
            # only one segment intersects (well, both probably intersect with the same
            # line, check which one is closer to the other path and use that
            p2next_inter=LineSegment(p2c,p2next_c).intersect(line1)
            if len(p2next_inter)>0 and (p1c-p2next_inter[0]).mag()<(p1c-p2prev_inter[0]).mag():
                p2prev_inter=[p2c]
                swapped=True
            else:
                p2next_inter=[p2c]
        if len(p2prev_inter)==0 and len(p2next_inter)==1:
            # only one segment intersects (well, both probably intersect with the same
            # line, check which one is closer to the other path and use that
            p2prev_inter=LineSegment(p2c,p2prev_c).intersect(line2)
            if len(p2prev_inter)>0 and (p1c-p2prev_inter[0]).mag()<(p1c-p2next_inter[0]).mag():
                p2next_inter=[p2c]
                swapped=True
            else:
                p2prev_inter=[p2c]


        if len(p2prev_inter)==1 and len(p2next_inter)==1:
            # good, we can proceed
            p2left=p2prev_inter[0]
            p2right=p2next_inter[0]
            if swapped:
                c1start.append(p2right)
                c1start+=c2._points[p2+1:]
                c1start+=c2._points[:p2]
                c1start.append(p2left)
                c1start+=c1end
            else:
                c1start.append(p2left)
                c1start+=c2._points[0:p2][::-1]
                c1start+=c2._points[p2+1:][::-1]
                c1start.append(p2right)
                c1start+=c1end

            res=Path.create(c1start,closed=True)
            return res

        raise ValueError("p2 is strange")


    def __len__(self):
        return len(self._points)

    def __iter__(self):
        return iter(self._points)

    def append(self,p):
        self._points.append(p)

    def closest(self,pt):
        """return the index, coordinates and distance  of the point that is closest to the given p.
        if pt is a curve it returns in addition the index and coordinats of the pt curve as 4th
        and 5th element."""

        if len(self._points)==0:
            return None

        if type(pt)==type(self):
            if len(pt._points)==0:
                return None
            best=0
            res=self.closest(pt._points[0])
            for p in range(1,len(pt._points)):
                v=self.closest(pt._points[p])
                if v[2]<res[2]:
                    best=p 
                    res=v

            return (res[0],res[1],res[2],best,pt._points[best])
        else:
            cur=0
            curd=(self._points[0]-pt).magsq()
            for i in range(1,len(self._points)):
                d=(self._points[i]-pt).magsq()
                if d<curd:
                    cur=i
                    curd=d
            return (cur, self._points[cur], math.sqrt(curd))
    
    def furthest(self,pt):
        """return the index, coordinates and distance  of the point that is furthest from the given pt"""
        if len(self._ponts)==0:
            return None
        cur=0
        curd=(self._points[0]-pt).magsq()
        for i in range(1,len(self._points)):
            d=(self._points[i]-pt).magsq()
            if d>curd:
                cur=i
                curd=d
        return (cur, self._points[cur], math.sqrt(curd))



    def __getitem__(self, key):
        if isinstance(key, int):
            # Handle single integer index
            return Vec(self._points[key])
        elif isinstance(key, slice):
            # Handle slice object
            return self.__class__(self._points[key.start:key.stop:key.step], False)
        else:
            raise TypeError("Invalid argument type")

    def __eq__(self, other):
        return self._points == other._points and self._closed == other._closed

    def __ne__(self, other):
        return not self == other

    def __iadd__(self,x):
        if type(x) == type(self):
            if x._closed!=self._closed:
                raise ValueError("Can only add closed curves that are both closed or open")
            if x._closed:
                c=Path.merge(self, x)
                self._points=c._points
            else:
                if len(self._points)>0 and len(x._points)>0 and (Vec(self._points[-1])-Vec(x._points[0])).mag()<0.001:
                    self._points += x._points[1:]
                else:
                    self._points += x._points
                return self
        elif type(x)==list and type(x[0])!=list and type(x[0])!=Vec:
            self._points.append(x)
            return self
        elif type(x)==list:
            self._points += x
            return self
        elif type(x)==Vec:
            self._points += [x]
            return self
        else:
            return NotImplemented

    def __add__(self,x):
        return self.copy().__iadd__(x)

    def __radd__(self,x):
        if type(x)==list and len(x)==0:
            return self.copy()
        if type(x)==list and type(x[0])!=list:
            res=self.__class__([x], self._closed)
        elif type(x)==Vec:
            res=self.__class__([x], self._closed)
        else:
            res=self.__class__(x, self._closed)
        res+=self
        return res

    def _close_bezier(self, delta=None, delta1=None, delta2=None, dist=0.5, cross=False):
        """same as merge_bezier but for closing the curve"""

        # craete new curve with the first two points of the curve, then removes
        # the last two points of the resulting curve
        c=Path.create([self._points[0],self._points[1]])
        self._merge_bezier(c, delta=delta, delta1=delta1, delta2=delta2, dist=dist, cross=cross)
        self._points=self._points[:-2]
        self._closed=True
        return self

    def _merge_bezier(self, other, delta=None, delta1=None, delta2=None, dist=0.5, cross=False):
        """Merge two curves, using a bezier curve. The 4 points used 
        are:
        - last and first point of self and other respectively
        - extending the line at last  and first straight from the previous
          point until the two lines meet or are closest, the exact point chosed
          is either delta away from that point (if delta<0), or delta away
          from the last/first point if delta is > 0/.
        - delta1 overrides delta for self, delta2 for other
        - with cross set to True the closest points between the lines will be added too
          (this only works in 3d)
        """
        if delta1 is None:
            delta1=delta
        if delta2 is None:
            delta2=delta

        p0=self._points[-1]
        p0p=self._points[-2]

        p3=other._points[0]
        p3p=other._points[1]

        l1=Line.pp(p0p,p0)
        l2=Line.pp(p3,p3p)
        if l1.vec.dim==2:
            p1=l1.intersect(l2)[0]
            p2=p1
            cross=False
        else:
            inter=l1.closest(l2)
            p1=inter[0]
            if len(inter)==1:
                p2=inter[0]
            else:
                p2=inter[1]
            px=(p1+p2)/2


        d1=(p1-p0).mag()
        if delta1 is None or (delta1>0 and d1<=delta1) or (delta1<0 and -delta1>=d1):
            pass
        else:
            if delta1<0:
                delta1=d1-delta1
            p1=p0+(p1-p0).norm()*delta1

        d2=(p2-p3).mag()
        if delta2 is None or (delta2>0 and d2<=delta2) or (delta2<0 and -delta2>=d2):
            pass
        else:
            if delta2<0:
                delta2=d2-delta2
            p2=p3+(p2-p3).norm()*delta2

        if p1==p2:
            p=[p0,p1,p3]
            if cross:
                p=[p0,px,p3]
        else:
            p=[p0,p1,p2,p3]
            if cross:
                p=[p0,p1,px,p2,p3]

        c=Path.bezier_curve(p, dist=dist)

        self._points+=c._points[1:]+other._points[1:]
        return self


    def _close_circle(self, r=None, dist=0.5):
        """same as merge_circle but for closing the curve"""

        # craete new curve with the first two points of the curve, then removes
        # the last two points of the resulting curve
        c=Path.create([self._points[0],self._points[1]])
        self._merge_circle(c, r=r, dist=dist)
        self._points=self._points[:-2]
        self._closed=True
        return self


    def _merge_circle(self, other, r=None, dist=0.5):
        """Merge two curves, using a cirlce and tangents to the end
        of self and the beginning of other. Works best with 2d curves,
        or 3d curves where the two tangents are in the same plane. both
        curves need at least 2 points"""
        l1=Line.pp(self._points[-2], self._points[-1])
        l2=Line.pp(other._points[0], other._points[1])
        if self.dim()==2:
            p=l1.intersect(l2)[0]
        else:
            (p1,p2)=l1.closest(l2)
            p=(p1+p2)/2
        self._circleto(p, other._points[0], r=r, dist=dist)
        self._points+=other._points[1:]
        return self

    def _toa(self,x):
        """convert point to absolute values using p[-1] as zero"""
        v=self._points[-1]
        if type(x)==list:
            v=Vec(v)
        if type(x)==list:
            x=Vec(x)
        return v+x

    def _lineto(self,x):
        if type(x)==self.__class__:
            self+=x._points
        else:
            self+=x
        return self

    def _line_extend(self,d):
        """add a point that extends the line formed by the last two
        points by d"""
        p=self._points[-2]
        c=self._points[-1]
        n=d*(c-p).norm()
        self._points.append(c+n)

    def _rlineto(self,x):
        return self._lineto(self._toa(x))

    def _circleto(self,p1, p2, r=None, dist=1):
        self+=Path.circle_tangent(Vec(self._points[-1]),p1,p2,r=r, dist=dist)._points[1:]
        return self

    def _rcircleto(self,p1, p2, r=None, dist=1):
        return self._circleto(self._toa(p1),self._toa(p2),r=r,dist=dist)

    def _arcto(self,p1, p2, dist=1):
        self+=Path.arc_tangent(self._points[-1],p1,p2,dist=dist)
        return self

    def _rarcto(self,p1, p2, dist=1):
        return self._circleto(self._toa(p1),self._toa(p2), dist=dist)

    def _elliptic_arcto(self, rx, ry, angle, large_arc_flag, sweep_flag, pt, points=None, dist=None):
        """Add elliptic arc of order len(pts)+1"""
        c=Path.elliptic_arc(self._points[-1], rx, ry, angle, large_arc_flag, sweep_flag, pt, points, dist)
        self+=c
        return self

    def _bezierto(self, pts, dist=1):
        """Add bezier curve of order len(pts)+1"""
        c=Path.bezier_curve([self._points[-1]]+pts,dist=dist)
        self+=c
        return self

    def _rbezierto(self, pts, dist=1):
        """Add bezier curve of order len(pts)+1, pts are relative to p[-1]"""
        px=[self._toa(p) for p in pts]
        return self._bezierto(px, dist=dist)

    def _smooth_bezierto(self, pts, s=None, dist=1):
        """Bezier curve with with point p[-1] and second one [p-1]+s(p[-1]-p[-2]).norm()"""
        p1=self._points[-1]
        p2=self._points[-2]
        if s==None or s<0:
            s=(p1-p2).mag()
        #print("points:",p1, p2, p1+(p1-p2).norm()*s, s)
        c=Path.bezier_curve([p1,p1+(p1-p2).norm()*s]+pts,dist=dist)
        self+=c
        return self

    def _rsmooth_bezierto(self, pts, s=None, dist=1):
        """Bezier curve of order len(pts)+2, with with point p[-1] and second one 
          [p-1]+s(p[-1]-p[-2]).norm(), points are relative to p[-1]"""
        px=[self._toa(p) for p in pts]
        return self._smooth_bezierto(px, s=s, dist=dist)

    def _bezier3to(self,p1, p2, dist=1):
        """Add bezier curve of order 3"""
        self+=Path.bezier_curve([self._points[-1],p1,p2],dist=dist)
        return self

    def _rbezier3to(self,p1, p2, dist=1):
        """Add bezier curve of order 3, pts are relative to p[-1]"""
        return self._bezier3to(self._points[-1],self._toa(p1),self._toa(p2),dist=dist)

    def _bezier4to(self,p1, p2, p3, dist=1):
        """Add bezier curve of order 4"""
        self+=Path.bezier_curve([self._points[-1],p1,p2,p3],dist=dist)
        return self

    def _rbezier4to(self,p1, p2, p3, dist=1):
        """Add bezier curve of order 4, pts are relative to p[-1]"""
        return self._bezier3to(self._points[-1],self._toa(p1),self._toa(p2),self._toa(p3),dist=dist)

    def _bezier5to(self,p1, p2, p3, p4, dist=1):
        """Add bezier curve of order 5"""
        self+=Path.bezier_curve([self._points[-1],p1,p2,p3,p4],dist=dist)
        return self

    def _rbezier5to(self,p1, p2, p3, p4, dist=1):
        """Add bezier curve of order 5, pts are relative to p[-1]"""
        return self._bezier3to(self._points[-1],self._toa(p1),self._toa(p2),self._toa(p3),self._toa(p4),dist=dist)

    def _reverse(self):
        self._points=self._points[::-1]
        return self

    def dim(self):
        return len(self._points[0])

    def copy(self):
        return self.__class__(copy.deepcopy(self._points), self._closed)

    def _close(self):
        if self._closed:
            return self
        if len(self._points)>1:
            if (self._points[0]-self._points[-1]).mag()<0.001:
                self._points=self._points[:-2]
        self._closed=True
        return self

    def _open(self):
        self._closed=False
        return self

    def is_closed(self):
        return self._closed

    def is_open(self):
        return not self._closed

    def __str__(self):
        pts=[str(p) for p in self._points]
        pts=""
        for i in range(len(self._points)):
            pts+=f"{i:3d} "+str(self._points[i])+"\n"
        if self.is_closed():
            return "Path[\n"+pts+"]"
        else:
            return "Path(\n"+pts+")"

    def __repr__(self):
        return to_python(self)

    def _round(self,r=None, dist=1):
        res=Path2d()
        if self._closed:
            res._points=[(self._points[0]+self._points[1])/2]
        else:
            res._points=[self._points[0]]

        for i in range(1, len(self._points)-1):
            n=(self._points[i]+self._points[i+1])/2
            #print("i:",i,"-1:",res._points[i-1],"0:",self._points[i],"n:",n)
            res._circleto(self._points[i], n, r=r, dist=dist)
            #print("res:",res)

        if self._closed:
            n=(self._points[-1]+self._points[0])/2
            #print("i:",i,"-1:",res._points[i-1],"0:",self._points[i],"n:",n)
            res._circleto(self._points[-1], n, r=r, dist=dist)
            res._circleto(self._points[0], res._points[0], r=r, dist=dist)
            res._points=res._points[:-1]
        else:
            res._points.append(self._points[-1])

        self._points=res._points


    def _smooth(self,n=1):
        """  
        from https://github.com/teejaydub/tjw-scad
        Spline implementation based on Kit Wallace's smoothing, from:
        http://kitwallace.tumblr.com/post/84772141699/smooth-knots-from-coordinates
        which was in turn from Oskar's notes at:
        http://forum.openscad.org/smooth-3-D-curves-td7766.html
        n: number of times to run the smooth algo
        """
        for _ in range(n):
            res=[]
            if self._closed:
                for i in range(len(self._points)):
                    res+=[self._points[i],
                          _interpolateClosed(self._points, i)]
            else:
                for i in range(len(self._points)-1):
                    res+=[self._points[i],
                          _interpolateOpen(self._points, i)]
                res+=[self._points[-1]]
            self._points=res

        return self

    def _dotify(self, dist=1):
        """Add points at approximatly the given distance between any
        two points that are further apart than dist"""
        res=[self._points[0]]
        if self._closed:
            self._points+=[self._points[0]]
        for n in range(len(self._points)):
            d=(self._points[n]-self._points[n-1]).mag()
            if d>dist*1.5:
                pts=math.ceil(d/dist)
                v = (self._points[n]-self._points[n-1])/pts
                for p in range(pts):
                    res+=[self._points[n-1]+v*p]
            res+=[self._points[n]]

        if self._closed:
            res=res[:-1]
        self._points=res
        return self

    def _mindist(self, dist=0.1):
        """Remove points so that no two points are closer than dist, leave at least 3 points"""
        res=[self._points[0]]
        if self._closed:
            self._points+=[self._points[0]]

        for n in range(len(self._points)):
            if (res[-1]-self._points[n]).mag()>=dist or (len(res)+len(self._points)-n)<4:
                res+=[self._points[n]]

        if self._closed:
            res=res[:-1]
        self._points=res
        return self

    def __eq__(self, other):
        if type(other) == self.__class__:
            return np.allclose(self._points, other._points) and self._closed == other._closed
        else:
            return NotImplemented

    def __ne__(self, other):
        return not self.__eq__(other)

    def analyze(self):
        """print info about curve"""
        res=f"Path: len:{len(self._points)}, closed:{self._closed}\n"
        for i in range(len(self._points)):
            res+=f"{i}. {self._points[i]}"
            if i==0:
                if self._closed:
                    res+=f"  d:{(self._points[-1]-self._points[0]).mag()}"
            else:
                res+=f"  d:{(self._points[i-1]-self._points[i]).mag()}"

            res+="\n"
        return res

    def __rmul__(self, other):
        pts=[]
        for p in self._points:
            pts.append(other*Vec(p))

        c=Path.create(pts)
        c._closed=self._closed
        return c

@expose_function
class Path2d(Path):
    def __init__(self,points=None,closed=False):
        super(Path2d,self).__init__(points,closed)
    
    def plot(self, ax=None):
         
        nax=ax
        if nax is None:
            plt.close('all')
            plt.figure()
            nax = plt.gca()
        x= [x[0] for x in self]
        y= [x[1] for x in self]
        if self._closed:
            x+=[self._points[0][0]]
            y+=[self._points[0][1]]
        # Plot the points
        #print("x:",x)
        #print("y:",y)
        scatter = plt.scatter(x, y, s=10)
        plt.xlabel('X')
        plt.ylabel('Y')

        nax.plot(x, y, '-', color='blue', alpha=0.5, zorder=0)  
        nax.set_aspect('equal') 
        nax.grid(True, linestyle=':', color='gray', alpha=0.5) 

        if ax is None:
            plt.show()
            plt.figure()

    def plots(curves, colors=None):
        plt.close('all')
        plt.figure()
        ax = plt.gca()

        # Predefined colors
        cls = plt.cm.get_cmap('hsv', len(curves))  # Create a colormap

        for index, instance in enumerate(curves):
            x = [point[0] for point in instance]
            y = [point[1] for point in instance]
            if instance._closed:
                x += [instance._points[0][0]]
                y += [instance._points[0][1]]

            # Plot the points and lines with a different color for each instance
            if colors is not None and index<len(colors):
                color=colors[index]
            else:
                color = cls(index)  # Get a unique color from the colormap
            ax.scatter(x, y, s=10, color=color)
            ax.plot(x, y, '-', color=color, alpha=0.5, zorder=0)

        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        ax.set_aspect('equal')
        ax.grid(True, linestyle=':', color='gray', alpha=0.5)

        plt.show()
        plt.figure()

    def check(self):
        for i in range(len(self._points)-1):
            if self._points[i]==self._points[i+1]:
                raise ValueError("ERROR: Path2d has duplicate points at index "+str(i+1)+": "+str(self._points[i]))

    def _apply(self, m):
        """ apply a transformation matrix """
        self._points=[ m.transform_point(x) for x in self._points]
        return self

    def _rotate(self,a):
        m = Mtx2d(rot=a)
        self._apply(m)
        return self

    def _mirror_x(self):
        m = Mtx2d().mirror_x()
        self._apply(m)
        return self

    def _mirror_y(self):
        m = Mtx2d().mirror_y()
        self._apply(m)
        return self

    def _translate(self,x,y=None):
        m = Mtx2d().translate(x,y)
        self._apply(m)
        return self

    def to3d(self, z=0):
        p = [[x[0], x[1], z] for x in self._points]
        return Path3d(p, self._closed)

    def bbox(self):
        minx = min([x[0] for x in self._points])
        miny = min([x[1] for x in self._points])
        maxx = max([x[0] for x in self._points])
        maxy = max([x[1] for x in self._points])
        return (Vec(minx,miny),Vec(maxx,maxy))

@expose_function
class Path3d(Path):
    def __init__(self,points=[],closed=False):
        super(Path3d,self).__init__(points,closed)

    def plot(self, ax=None):
        nax = ax
        if ax is None:
            plt.close('all')
            fig = plt.figure()
            nax = fig.add_subplot(111, projection='3d')



         # Show the plot
        x= [x[0] for x in self]
        y= [x[1] for x in self]
        z= [x[2] for x in self]
        if self._closed:
            x+=[self._points[0][0]]
            y+=[self._points[0][1]]
            z+=[self._points[0][2]]
        # Plot the points
        scatter = nax.scatter(x, y, z)
        nax.plot(x, y, z, '-', color='blue', alpha=0.5, zorder=0)  
        nax.set_aspect('equal') 
        plt.xlabel('X')
        plt.ylabel('Y')
        #nax.set_zlabel('Z')

        if ax is None:
            plt.show()
            plt.figure()

    def _apply(self, m):
        """ apply a transformation matrix """
        self._points=[ m.transform_point(x) for x in self._points]
        return self

    def _rotate_x(self,a):
        m = Mtx3d()._rotate_x(a)
        self._apply(m)
        return self

    def _rotate_y(self,a):
        m = Mtx3d()._rotate_y(a)
        self._apply(m)
        return self

    def _rotate_z(self,a):
        m = Mtx3d()._rotate_z(a)
        self._apply(m)
        return self

    def bbox(self):
        minx = min([x[0] for x in self._points])
        miny = min([x[1] for x in self._points])
        minz = min([x[2] for x in self._points])
        maxx = max([x[0] for x in self._points])
        maxy = max([x[1] for x in self._points])
        maxz = max([x[2] for x in self._points])
        return (Vec(minx,miny,minz),Vec(maxx,maxy,maxz))

class Stroke(object):
    def __init__(self, path, width: float, join=JOIN_BEVEL, cap=CAP_SQUARE, select=PATH_BOTH, miter_limit=4):
        self._path=path
        self._width=width
        self._join=join
        self._cap=cap
        self._select=select
        self._miter_limit=miter_limit

    def path(self):
        return Path.stroke(self._path, self._width, join=self._join, cap=self._cap, select=self._select, miter_limit=self._miter_limit)


