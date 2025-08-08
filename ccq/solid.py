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
from .shape3d import Render, CCP_Object, Spinner, Union
from .geom import Line, Vec, Mtx3d
from .path import Path2d, CAP_BUTT, JOIN_ROUND, PATH_RIGHT, JOIN_MITER, JOIN_BEVEL, JOIN_MINMITER
from .mesh import Snake

class Box(CCP_Object):
    def __init__(self,x=1,y=None,z=None,center=None,**kwargs):
        """Create a new box

        params:
            x: width
            y: height
            z: depth
            center: center the box
            """
        if y is None:
            y = x
        if z is None:
            z = x
        bbox=[Vec(0,0,0),Vec(x,y,z)]
        if center is not None and center:
            bbox=[Vec(-x/2,-y/2,-z/2),Vec(x/2,y/2,z/2)]

        super().__init__(x=x,y=y,z=z,center=center,bbox=bbox,**kwargs)

    def _base_shape(self,render):
        infl = render.eval(self._inflation,self)
        r = cq.Solid.makeBox(self._x+infl*2,self._y+infl*2,self._z+infl*2)
        if self._center:
            r = r.translate([-self._x/2-infl,-self._y/2-infl,-self._z/2-infl])
        elif infl!=0:
            r = r.translate([-infl,-infl,-infl])
        return r

    def as_hole(self, inflation=None):
        return self.inflation(inflation)

    @staticmethod
    def for_bbox(bbox):
        x = bbox[1].x - bbox[0].x
        y = bbox[1].y - bbox[0].y
        z = bbox[1].z - bbox[0].z
        return Box(x=x,y=y,z=z).translate(bbox[0].x,bbox[0].y,bbox[0].z)

class Wedge(CCP_Object):
    def __init__(self,dx,dy,dz,xmin,zmin,xmax,zmax,**kwargs):
        """dx/dz define back rectangle, while dy the hight of the wedge
             when looking at x/z as the bottom. xmin/zmin are the coordindates
             of the top rectangle close to the y-axis, while xmax/zmax
             define the other corner"""
        bbox=[Vec(min(xmin,0),0,min(zmin,0)),Vec(max(dx,xmax),dy,max(dz,zmax))]
        super().__init__(dx=dx,dy=dy,dz=dz,xmin=xmin,zmin=zmin,xmax=xmax,zmax=zmax,bbox=bbox**kwargs)

    def _base_shape(self,render):
        r = cq.Solid.makeWedge(self._dx,self._dy,self._dz,
                               self._xmin,self._zmin,
                               self._xmax,self._zmax)
        return r

class Torus(Spinner):
    def __init__(self,r1, r2, **kwargs):
        mainaxis = Line(Vec(0,0,-r2/2),Vec(0,0,r2))
        bbox=[Vec(-r1-r2,-r1-r2,-r2),Vec(r1+r2,r1+r2,r2)]
        super().__init__(r=r1+r2, r1=r1, r2=r2, bbox=bbox, mainaxis=mainaxis, **kwargs)

    def _base_shape(self,render):
        r = cq.Solid.makeTorus(self._r1,self._r2)
        return r
#
class Cone(Spinner):
    def __init__(self,r1=None, r2=None, d1=None, d2=None, h=1, wedgeAngle=360,center=None,**kwargs):
        r1=r1 if r1 is not None else d1/2
        r2=r2 if r2 is not None else d2/2
        d1=2*r1
        d2=2*r2
        if r1<0 or r2<0:
            raise ValueError("a Cone needs positive radius")
        r=max(r1,r2)
        d=max(d1,d2)
        bbox=[Vec(-r,-r,-h/2 if center else 0),Vec(r,r,h/2 if center else h)]
        mainaxis = Line(Vec(0,0,0),Vec(0,0,h))
        super().__init__(d=d, mainaxis=mainaxis, r1=r1, r2=r2, h=h, bbox=bbox, width=h, wedgeAngle=wedgeAngle, center=center,**kwargs)

    def _base_shape(self,render):
        r1=max(self._r1,0.01)
        r2=max(self._r2,0.01)
        if abs(r1-r2)<0.02:
            r = cq.Solid.makeCylinder(r1,self._h,angleDegrees=self._wedgeAngle)
        else:
            r = cq.Solid.makeCone(r1,r2,self._h,angleDegrees=self._wedgeAngle)
        if self._center:
            r = r.translate([0,0,-self._h/2])
        return r

    def as_hole(self, inflation=None):
        """Does not work if wedgeAngle is not 360"""
        h=RoundHole(r1=self._r1, r2=self._r2, h=self._h, inflation=inflation)
        if self._center:
            h._translate(0,0,-self._h/2)
        h._mtx*=self._mtx
        return h

class Cylinder(Spinner):
    def __init__(self,r=None,d=None,h=1,wedgeAngle=360,center=None,**kwargs):

        r=r if r is not None else d/2
        if r<0:
            raise ValueError("Cylinder radius cannot be negative")
        bbox=[Vec(-r,-r,-h/2 if center else 0),Vec(r,r,h/2 if center else h)]
        super().__init__(r=r, h=h, width=h, wedgeAngle=wedgeAngle, center=center, bbox=bbox, **kwargs)

        if center:
            self._points["z"] = Vec(0,0,-1)*h
            self._points["Z"] = Vec(0,0,1)*h/2
        else:
            self._points["z"] = Vec(0,0,0)
            self._points["Z"] = Vec(0,0,1)*h
        self._points["y"] = Vec(0,-1,0)*r
        self._points["Y"] = Vec(0,1,0)*r
        self._points["x"] = Vec(-1,0,0)*r
        self._points["X"] = Vec(1,0,0)*r

    def as_hole(self, inflation=None):
        """Does not work if wedgeAngle is not 360"""
        h=RoundHole(r=self._r, h=self._h, inflation=inflation)
        if self._center:
            h._translate(0,0,-self._h/2)
        h._mtx*=self._mtx
        return h

    def _base_shape(self,render):
        r = cq.Solid.makeCylinder(self._r,self._h,angleDegrees=self._wedgeAngle)
        if self._center:
            r = r.translate([0,0,-self._h/2])
        return r

class Sphere(Spinner):
    def __init__(self,r=None,d=None,angleBottom=-90,angleTop=90,angleWedge=360,**kwargs):
        if r is None:
            if d is None:
                r=1
            else:
                r=d/2

        h1=r*math.sin(angleBottom*math.pi/180)
        h2=r*math.sin(angleTop*math.pi/180)
        bbox=[Vec(-r,-r,h1),Vec(r,r,h2)]
        mainaxis = Line(Vec(0,0,h1),Vec(0,0,h2-h1))
        super().__init__(r=r,mainaxis=mainaxis, width=h2-h1, bbox=bbox,
                         angleBottom=angleBottom,angleTop=angleTop,angleWedge=angleWedge,**kwargs)

    def as_hole(self, inflation=None):
        """Warning: does not work correctly if angleWedge is not 360"""
        h=Sphere(r=self._r, angleBottom=self._angleBottom, angleTop=self._angleTop,
                 angleWedge=self._angleWedge, inflation=inflation)
        h._mtx=self._mtx.copy()
        return h

    def _base_shape(self,render):
        infl = render.eval(self._inflation,self)
        angleTop=self._angleTop
        angleBottom=self._angleBottom
        r=self._r
        if infl!=0:
            d=math.sin(angleTop*math.pi/180)*r
            d+=infl
            d/=(r+infl)
            if d>=1:
                a=90
            else:
                a=math.asin(d)/math.pi*180
            angleTop=a

            d=math.sin(angleBottom*math.pi/180)*r
            d-=infl
            d/=(r+infl)
            if d<=-1:
                a=-90
            else:
                a=math.asin(d)/math.pi*180
            angleBottom=a
                
        return cq.Solid.makeSphere(radius=self._r+infl,
                                   angleDegrees1=angleBottom,
                                   angleDegrees2=angleTop,
                                   angleDegrees3=self._angleWedge)


# Mostly round hole, depends on orientation,
# add two layers that first create a rectangular, then square hole
# and finally the round hole (for very large hole this might require
# a few more layers before making it round.
# Holes that are almost horizontal will have the top changed to 
# not have an overhang of more than render.overhang_angle
# cutout<=d simply closes the hole with one layer if it is less than d
# otherwise will create a horixontal hole of the given size, and 
# then a square layer, and on top the round hole
# cutout_top does the same but on the top if the hole gets inverted
# clearance is added to the radius, vertical clearance at the
# top and bottom if cutout!=0
class RoundHole(CCP_Object):
    def __init__(self, r=None, d=None, 
                 r1=None, r2=None, d1=None, d2=None, cutout=None, h=1,
                 cutout_top=None, cutout_top_rotate=0,
                 **kwargs):
        if r is None:
            if d is not None:
                r = d/2
            elif r1 is not None:
                r = r1
            elif d1 is not None:
                r = d1/2
            else:
                raise ValueError
        if type(r)!=list:
            if r2 is None:
                if d2 is not None:
                    r2 = d2/2
                else:
                    r2=r
            r=[r,r2]
            h=[h]

        maxr=max(r)
        sumh=sum(h)
        bbox=[Vec(-maxr,-maxr,0),Vec(maxr,maxr,sumh)]
        super().__init__(r=r, h=h, cutout=cutout, bbox=bbox,
                         cutout_top=cutout_top, cutout_top_rotate=cutout_top_rotate,
                         **kwargs)
        self._layer_norm[Vec(0,0,1)]=0
        self._layer_norm[Vec(0,0,-1)]=sumh

    def as_hole(self, inflation=None):
        return self.inflation(inflation)

    def _base_shape(self,render):
        infl = render.eval(self._inflation,self)
        dz=0  # offset of cylinder
        dhigh=0 # to be removed from top portion
        sq=None
        h=self._h.copy()
        r=self._r.copy()
        if infl!=0:
            xy=[Vec(r[0],-infl)]
            sh=0
            for i in range(len(h)):
                if xy[-1]!=Vec(r[i],sh):
                    xy.append(Vec(r[i],sh))
                sh+=h[i]
            xy.append(Vec(r[-1],sh))
            xy.append(Vec(r[-1],sh+infl))
            path=Path2d(xy)
            stroke=path.stroke(infl*2,cap=CAP_BUTT, join=JOIN_MINMITER, select=PATH_RIGHT,miter_limit=infl, dist=3)
            
            #Path2d.plots([path,stroke])
            h=[]
            r=[stroke._points[0][0]]
            for i in range(1,len(stroke._points)):
                h.append(stroke._points[i][1]-stroke._points[i-1][1])
                r.append(stroke._points[i][0])

            if self._cutout_top is not None or self._cutout is not None:
                h=h[1:-1]
                r=r[1:-1]

        if not render.preview:
            #vcyl = points in the direction of the cylinder
            #vcyl = render.current_mtx.rotation()*(self._mtx.rotation()*Vec(0,0,1))
            vcyl = render.cur_vector(self._mtx, Vec(0,0,1))
            #print("cur:",render.current_mtx,"_mtx:",self._mtx)
            aup=vcyl.angle(render.plate.norm)
            sq=None

            # lets check if the cylinder is vertical upright
            if aup < 0.1 or aup > 179.9:
                # lowpos is the lower center of the cylinder
                #lowpos = render.current_mtx*(self._mtx*Vec(0,0,0))
                lowpos = render.cur_pos(self._mtx, Vec(0,0,0))
                sumh=sum(h)
                highpos = render.cur_pos(self._mtx, Vec(0,0,sumh))
                lf = render.layerheight_at(lowpos) if aup<0.1 else render.layerheight_at(highpos)
                rem=sumh-lf
                corr = math.ceil(rem/render.layerheight)*render.layerheight-rem
                sumh+=corr
                if corr>0:
                    # only use first step if it is the only non zero one
                    for i in range(1,len(h)):
                        if h[i]>0:
                            h[i]+=corr
                            corr=0
                            break
                    if corr>0:
                        h[0]+=corr

                if aup<0.1 and self._cutout is not None:
                    # vertical: if cutout==0 remove one layer hight 
                    if self._cutout<=2*r[0]:
                        dz=lf
                    else:
                        dz = lf+render.layerheight
                        sq = Box(self._cutout,r[0]*2+0.02, lf+0.02).translate(-self._cutout/2,-r[0]-0.01,-0.01)
                        sq += Box(r[0]*2+0.02,r[0]*2+0.02, render.layerheight+0.02).translate(-r[0]-0.01,-r[0]-0.01,lf-0.01)
                # fall through
                if aup > 179.9 and self._cutout_top is not None:
                    if self._cutout_top<=2*r[0]:
                        dhigh=lf+render.layerheight
                    else:
                        dhigh = lf+render.layerheight
                        sq = Box(self._cutout_top,r[-1]*2+0.02, lf+0.02).translate(-self._cutout_top/2,-r[-1]-0.01,sumh-lf-0.01)
                        sq += Box(r[-1]*2+0.02,r[-1]*2+0.02, render.layerheight+0.02).translate(-r[-1]-0.01,-r[-1]-0.01,sumh-lf-render.layerheight-0.01)
                        if self._cutout_top_rotate:
                            sq._rotate_z(self._cutout_top_rotate)

            elif aup>90-render.overhang_angle and aup<90+render.overhang_angle:
                perp=vcyl.perp_plane(render.plate.norm)
                if perp.angle(render.plate.norm) > 90:
                    perp = -perp
                v0 = render.orig_vector(self._mtx,perp)
                #sq=Sphere(0.5).translate(v0*5)
                # v0 is now the vector pointing up from 0/0/0 in the original coordinate system
                #print("v0:",v0,"perp:",perp)

                rmax=max(r)
                cl=0.01
                cnt=math.ceil(math.pi/math.acos((rmax-cl/10)/rmax))
                cnt=min(cnt,100)
                stp=(360-2*render.overhang_angle)/cnt

                sumh=-0.01
                snake=[]
                for rind in range(len(r)):
                    rc=r[rind]
                    rpoint = rc/math.cos(render.overhang_angle*math.pi/180)
                    d=rpoint-rc
                    x=math.tan(render.overhang_angle*math.pi/180)*d
                    vperp=Vec(-v0[1],v0[0],0).norm()*x
                    v = v0*rc
                    v.z=sumh
                    
                    ring=[v-vperp,v+vperp]
                    for a in range(0,cnt+1):
                        rt = Mtx3d().rotate_z(+render.overhang_angle+stp*a)
                        p = rt*v0*rc
                        p.z=sumh
                        ring.append(p)

                    snake.append(ring)
                    #print("ring:",ring)

                    if rind!=len(r)-1:
                        sumh+=h[rind]
                        if rind==0:
                            sumh+=0.01
                        if rind==len(r)-2:
                            sumh+=0.01

                sq=Snake(snake)
                if infl>0 and self._cutout is None and self._cutout_top is None:
                    sq._translate(0,0,-infl)
                return sq.shape(render)
                #sq = ccq.Extrude(line,h=h)
                # if cutout!=0 add two layers

        u = Union()
        hsum=0
        for rind in range(len(r)-1):
            r1=r[rind]
            r2=r[rind+1]
            hs=h[rind]
            hs-=dz
            if rind==len(r)-2:
                hs-=dhigh
            if hs>0:
                c=Cone(r1=r1, r2=r2, h=hs+0.02).translate(0,0,-0.01+dz+hsum)

                if len(h)==1:
                    if sq is not None:
                        c+=sq
                    if infl>0 and self._cutout is None and self._cutout_top is None:
                        c._translate(0,0,-infl)
                    return c.shape(render)
            u+=c
            hsum+=hs+dz
            dz=0

        if sq is not None:
            u+=sq
        if infl>0 and self._cutout is None and self._cutout_top is None:
            u._translate(0,0,-infl)
        return u.shape(render)


    def _base_shape_id(self, render):
        mid=super()._base_shape_id(render)
        if not render.preview:
            m=self._mtx.chain(render.current_mtx)
            mid+="\t"+str(m)
        return mid

