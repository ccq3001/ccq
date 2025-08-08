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
import cadquery as cq
from .shape3d import Render, CCP_Object
from .geom import Vec

class Extrude(CCP_Object):
    def __init__(self,points,h, angle=0,**kwargs):
        minx=points[0][0]
        miny=points[0][1]
        maxx=minx
        maxy=miny
        for p in points:
            minx=min(minx,p[0])
            miny=min(miny,p[1])
            maxx=min(maxx,p[0])
            maxy=min(maxy,p[1])

        bbox=[Vec(minx,miny,0),
              Vec(maxx,maxy,h)]
        super().__init__(points=points,bbox=bbox,h=h,angle=angle,**kwargs)

    def _base_shape(self,render):
        profile = cq.Workplane("XY").polyline(self._points).close()
        if self._angle is None or self._angle == 0:
            solid = profile.extrude(self._h, self._angle)
        else:
            solid = profile.twistExtrude(self._h, self._angle)
        return solid.val()

class Revolve(CCP_Object):
    def __initsig__(self,points,angle=360,**kwargs):
        pass

    def _base_shape(self,render):
        profile = cq.Workplane("XY").polyline(self._points).close()
        solid = profile.revolve(self._angle)
        return solid.val()

class IrregularPolygon(CCP_Object):
    """ Create an irregular polygon
    :param angles: list of angles
    :param r: radius
    :param d: diameter (ignored if r is set)
    :param h: height
    :param rot: rotate (in points, so 1 is a no-op for a full polygon)
    :param wedge: if non full circle: connect endpoints to 0/0 or not
    :param angle: rotation angle for the extrusion
    """
    def __initsig__(self,angles,r=None,d=None,h=1,
                    rot=0, wedge=True, angle=0,**kwargs):
        self._bbox=[Vec(-self._r,-self._r,0),Vec(self._r,self._r,self._h)]

    def _base_shape(self,render):
        r=self._r
        if r is None:
            r=self._d/2
        pnt = []
        for a in self._angles:
            pnt.append([math.cos(a)*r,math.sin(a)*r])

        n=Extrude(pnt,h=self._h,angle=self._angle)
        return n.base_shape(render)


class RegPolygon(CCP_Object):
    """ Create a regular polygon
    :param points: number of points of the polygon, can be a float, which will create a small last segment
    :param r: radius
    :param d: diameter (ignored if r is set)
    :param h: height
    :param start: start (in points, can be float)
    :param end: end (in points, can be float), 
    :param rot: rotate (in points, so 1 is a no-op for a full polygon)
    :param wedge: if non full circle: connect endpoints to 0/0 or not
    :param angle: rotation angle for the extrusion
    """
    
    def __initsig__(self,points,r=None,d=None,h=1,start=0, end=None, rot=0, wedge=True, angle=0,**kwargs):
        if points<=2:
            raise ValueException("need more than 2 points")
        if r is None and d is None:
            r=1
        if r is None:
            r = d/2
        if end is not None:
            if end<start:
                x=start
                start=end
                end=x
            if end-start>=points:
                end = None
            end = end % points

        start = start % points
        if end is not None and end<start:
            end+=points

        self._d = r*2
        self._r=r
        self._h = h
        self._start = start
        self._end = end
        self._rot = rot
        self._points = points
        self._angle = angle
        self._wedge = wedge
        self._bbox=[Vec(-self._r,-self._r,0),Vec(self._r,self._r,self._h)]

    def segment_angle(self):
        return 360/self._points

    def triangle_angle(self):
        return 90-180/self._points

    def radius(self,point,h=0):
        """ radius at given angle in points and height"""
        point -= self._rot
        point -= self._angle*(h*self._h)
        point = point %1
        if point<0.001 or point>0.999:
            return self._r
        a = (point % 1)*2*math.pi/self._points

        b = math.pi*(0.5-1/self._points)
        g = math.pi - b - a

        r1 = math.sin(b)*self._r/math.sin(g)
        return r1

    def as_hole(self, inflation=None):
        return self.inflation(inflation)

    def short_radius(self,long_radius=None):
        if long_radius is None:
            long_radius = self._r
        a=math.pi/self._points
        return math.cos(a)*long_radius

    def long_radius(self,short_radius=None):
        if short_radius is None:
            return self._r
        a=math.pi/self._points
        return short_radius/math.cos(a)

    def _point(self,point,h=None):
        """return coordinate of p (in points) and h
        :param point: angle with 0 being at start
        :param h: height of the point, takes twisting into account, 1: top"""
        if type(point)==str and h is None:
            return super().point(point)
        r = self.radius(point,h)
        point += self._rot
        ang=2*math.pi*point/self._points
        ang+=h*self._angle/180*math.pi
        #ang= self._angle*(h*self._h)
        return Vec(math.cos(ang)*r,math.sin(ang)*r,h)
        
    def _base_shape(self,render):
        pnt=[]
        infl = render.eval(self._inflation,self)
        rd=self._r
        if infl!=0:
            rd=self.long_radius(self.short_radius()+infl)
        if self._end is None and int(self._points)==self._points:
            for p in range(self._points):
                pnt.append([math.cos(2*math.pi*(p-self._start)/self._points)*rd,math.sin(2*math.pi*(p-self._start)/self._points)*rd])
        else:
            if not self._wedge:
                pnt.append([0,0])
            first=int(self._start)
            if int(self._start)!=self._start:
                a = (self._start-int(self._start))*2*math.pi/self._points
                r1 = self.radius(self._start+self._rot)
                #print("a=",a,"r1=",r1," @",self._start)
                pnt.append([math.cos(2*math.pi*(self._start+self._rot)/self._points)*r1,math.sin(2*math.pi*(self._start+self._rot)/self._points)*r1])
                first+=1

            #print("first:",first,"end:",int(self._end))
            for p in range(first,int(self._end)):
                pnt.append([math.cos(2*math.pi*(p+self._rot)/self._points)*rd,math.sin(2*math.pi*(p+self._rot)/self._points)*rd])

            if int(self._end)!=self._end:
                a = (self._end-int(self._end))*2*math.pi/self._points
                r1 = rd * math.cos(a)
                pnt.append([math.cos(2*math.pi*(self._end+self._rot)/self._points)*r1,math.sin(2*math.pi*(self._end+self._rot)/self._points)*r1])

        #print("pnt:",pnt)

        n=Extrude(pnt,h=self._h+infl*2,angle=self._angle)
        res=n.base_shape(render)
        if infl!=0:
            res = res.translate([0,0,-infl])
        return res
