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

from .shape3d import CCP_Object, Union, Difference
from .tag import Tag
from .solid import Box, Cylinder, Sphere, RoundHole
from .geom import Vec

class CSI2Camera(Box):
    def __init__(self, x=17, y=6, z=1.3, color="white",**kwargs):
        super().__init__(x=x,y=y,z=z,color=color,**kwargs)
        self._mtx._translate(0,-1.3,0)

    def cutout(self, clearance=1, h=0):
        cut=Box(x=self._x+2*clearance, y=self._y+2*clearance+h, z=self._z+2*clearance)
        cut._translate(-clearance,-h-clearance,-clearance)._chain(self._mtx)
        return cut

class CSI2MiniCamera(Box):
    def __init__(self, x=22, y=5.5, z=2.6, color="white",**kwargs):
        super().__init__(x=x,y=y,z=z,color=color,**kwargs)
        self._mtx._translate(0,0,0)

    def cutout(self, clearance=1, h=0):
        cut=Box(x=self._x+2*clearance, y=self._y+2*clearance+h, z=self._z+2*clearance)
        cut._translate(-clearance,-h-clearance,-clearance)._chain(self._mtx)
        return cut

class MicroSDHolder(Box):
    def __init__(self, x=15, y=12, z=1.2, color="white",**kwargs):
        super().__init__(x=x,y=y,z=z,color=color,**kwargs)
        self._mtx._translate(-1.3,0,0)

    def cutout(self, clearance=1, h=0):
        cut=Box(x=self._x+2*clearance, y=self._y+2*clearance+h, z=self._z+2*clearance)
        cut._translate(-clearance,-h-clearance,-clearance)._chain(self._mtx)
        return cut

class MicroHDMISocket(Union):
    def __init__(self, x=6.6, y=9,z=3.1, color="white", **kwargs):
        b=Box(x=x-z,y=y,z=z).translate(-x/2+z/2,0,0)
        super().__init__(b,color=color,**kwargs)
        c=Cylinder(d=z,h=y).rotate_x(-90).translate(-x/2+z/2,0,z/2)
        self._obj.append(c)
        self._obj.append(c.translate(x-z,0,0))

    def cutout(self, clearance=1, h=0):
        o=self._obj[0]
        cut=Box(x=o._x+o._z+2*clearance, y=o._y+2*clearance+h, z=o._z+2*clearance)
        h1=h+o._y-clearance
        if h1>0:
            c2=Box(x=13.5+2*clearance, y=h1, z=7.5+2*clearance
                   ).translate(-(13.5-o._x-o._z)/2,+h-h1+clearance,-(7.5-o._z)/2)
            cut+=c2
        cut._translate(-clearance-o._z/2,-h-clearance,-clearance)._chain(o._mtx)._chain(self._mtx)
        cut._name=self._name+"_cutout"
        return cut

class MiniHDMISocket(Union):
    def __init__(self, x=11.3, y=7.5,z=3.4, color="white", **kwargs):
        b=Box(x=x-z,y=y,z=z).translate(-x/2+z/2,0,0)
        super().__init__(b,color=color,**kwargs)
        c=Cylinder(d=z,h=y).rotate_x(-90).translate(-x/2+z/2,0,z/2)
        self._obj.append(c)
        self._obj.append(c.translate(x-z,0,0))

    def cutout(self, clearance=1, h=0):
        o=self._obj[0]
        cut=Box(x=o._x+o._z+2*clearance, y=o._y+2*clearance+h, z=o._z+2*clearance)
        h1=h+o._y-clearance
        if h1>0:
            c2=Box(x=13.5+2*clearance, y=h1, z=7.5+2*clearance
                   ).translate(-(13.5-o._x-o._z)/2,+h-h1+clearance,-(7.5-o._z)/2)
            cut+=c2
        cut._translate(-clearance-o._z/2,-h-clearance,-clearance)._chain(o._mtx)._chain(self._mtx)
        cut._name=self._name+"_cutout"
        return cut

class MicroUSBSocket(Union):
    def __init__(self, x=8, y=6.8,z=3, color="white", **kwargs):
        b=Box(x=x-z,y=y,z=z).translate(-x/2+z/2,0,0)
        super().__init__(b,color=color,**kwargs)
        c=Cylinder(d=z,h=y).rotate_x(-90).translate(-x/2+z/2,0,z/2)
        self._obj.append(c)
        self._obj.append(c.translate(x-z,0,0))
        self._translate(0,0,-0.2)

    def cutout(self, clearance=1, h=0):
        o=self._obj[0]
        cut=Box(x=o._x+o._z+2*clearance, y=o._y+2*clearance+h, z=o._z+2*clearance)
        h1=h+o._y-clearance
        if h1>0:
            c2=Box(x=13.5+2*clearance, y=h1, z=7.5+2*clearance
                   ).translate(-(13.5-o._x-o._z)/2,+h-h1+clearance,-(7.5-o._z)/2)
            cut+=c2
        cut._translate(-clearance-o._z/2,-h-clearance,-clearance)._chain(o._mtx)._chain(self._mtx)
        cut._name=self._name+"_cutout"
        return cut


class USBCSocket(Union):
    def __init__(self, x=9, y=8.7, z=3.3, color="white", **kwargs):
        b=Box(x=x-z,y=y,z=z).translate(-x/2+z/2,0,0)
        super().__init__(b,color=color,**kwargs)
        c=Cylinder(d=z,h=y).rotate_x(-90).translate(-x/2+z/2,0,z/2)
        self._obj.append(c)
        self._obj.append(c.translate(x-z,0,0))

    def cutout(self, clearance=1, h=0):
        o=self._obj[0]
        cut=Box(x=o._x+o._z+2*clearance, y=o._y+2*clearance+h, z=o._z+2*clearance)
        h1=h+o._y-clearance-2.5
        if h1>0:
            c2=Box(x=12+2*clearance, y=h1, z=7.5+2*clearance
                   ).translate(-(12-o._x-o._z)/2,+h-h1+clearance,-(7.5-o._z)/2)
            cut+=c2
        cut._translate(-clearance-o._z/2,-h-clearance,-clearance)._chain(o._mtx)._chain(self._mtx)
        cut._name=self._name+"_cutout"
        return cut

class EthernetSocket(Difference):
    def __init__(self, x=16, y=21.5, z=13.5, color="white",**kwargs):
        b=Box(x=x,y=y,z=z)
        super().__init__(b,color=color,**kwargs)
        cut=Box(z=8.7,x=12,y=y).translate(2,-1,1)
        self._mtx._translate(-x/2,0,0)
        self._obj.append(cut)

    def cutout(self, clearance=1, h=0):
        o=self._obj[0]
        cut=Box(x=o._x+2*clearance, y=o._y+2*clearance+h, z=o._z+2*clearance)
        cut._translate(-clearance,-h-clearance,-clearance)._chain(self._mtx)
        return cut

    def as_holes(self,inflation=None):
        return self._obj[0].as_holes(inflation)

class DualUSBSocket(Difference):
    def __init__(self, x=13.5, y=17.5, z=16.5, color="white",**kwargs):
        b=Box(x=x,y=y,z=z)
        super().__init__(b,color=color,**kwargs)
        cut=Box(z=2.5,x=12.5,y=y).translate(0.5,-1,1.2)
        self._mtx._translate(-x/2,0,0)
        self._obj.append(cut)
        self._obj.append(cut.translate(0,0,9))
        cut=Box(z=1,x=12.5,y=y).translate(0.5,-1,4.5)
        self._obj.append(cut)
        self._obj.append(cut.translate(0,0,9))
        cut=Box(z=4.3,x=0.8,y=y).translate(0.5,-1,1.2)
        self._obj.append(cut)
        self._obj.append(cut.translate(0,0,9))
        self._obj.append(cut.translate(12.5-0.8,0,0))
        self._obj.append(cut.translate(12.5-0.8,0,9))

    def cutout(self, clearance=1, h=0):
        o=self._obj[0]
        cut=Box(x=o._x+2*clearance, y=o._y+2*clearance+h, z=o._z+2*clearance)
        cut._translate(-clearance,-h-clearance,-clearance)._chain(self._mtx)
        return cut

    def as_holes(self,inflation=None):
        return self._obj[0].as_holes(inflation)

class PinHeader(Union):
    def __init__(self, x=1, y=1, pitch=2.54, cover_height=2.7, pin_len=10.5, pin_height=8.5,**kwargs):
        super().__init__(x=x,y=y,cover_height=cover_height,pitch=pitch,pin_len=pin_len,pin_height=pin_height,**kwargs)
        b=Box(x=(x)*pitch,y=(y)*pitch,z=cover_height).color("black")
        super().__init__(b,**kwargs)
        pin=Box(x=pitch/10,y=pitch/10,z=pin_height).translate(pitch*(0.5+1/20),pitch*(0.5+1/20),-pin_len+pin_height).color("gold")
        for dx in range(x):
            for dy in range(y):
                self._obj.append(pin.translate(pitch*dx, pitch*dy, 0))
        self._mtx._translate(-pitch/2,-pitch/2,0)

    def cutout(self, clearance=1, h=0):
        o=self._obj[0]
        hh = h if h>=0 else -h;
        cut=Box(x=o._x+2*clearance, y=o._y+2*clearance, z=o._z+2*clearance+hh)
        cut._translate(-clearance,-clearance,-clearance+(h if h<0 else 0))._chain(self._mtx)
        return cut


class PCB(Union):
    # holes: x, y, d
    def __init__(self, x, y, z=1.4, holes=[],color="green",screwargs=None, nutargs=None, **kwargs):
        b=Box(x=x,y=y,z=z).color(color)
        bbox=b.bbox()
        diff=Difference(b)
        diff.tag('PREVIEW')
        super().__init__(diff, x=x, y=y, z=z, bbox=bbox, screwargs=screwargs,nutargs=nutargs,holes=holes,**kwargs)
        self.tag('PREVIEW')
        s=None
        scl=None
        n=None
        ncl=None
        self.kwargs["screws"]=[]
        self.kwargs["nuts"]=[]
        #print("PCB nutargs:",nutargs,screwargs)
        if screwargs is not None:
            s=screwargs.copy()
            scl=screwargs["type"]
            del s["type"]

            if nutargs is not None:
                n=nutargs.copy()
                ncl=nutargs["type"]
                del n["type"]

        for i in holes:
            diff.append(Cylinder(d=i[2],h=z*2).translate(i[0],i[1],-z/2))
            if s is not None:
                w=None
                if "m" not in s:
                    w=i[2]
                    if w<2:
                        s["m"]=1
                    elif w<2.5:
                        s["m"]=2
                    elif w<3:
                        s["m"]=2.5
                    else:
                        s["m"]=int(w)

                sc=scl(**s).translate(i[0],i[1],z)
                self._screws.append(sc)
                self.append(sc)
                if w is not None:
                    del s["m"]
                if n is not None:
                    nu=ncl(sc,**n)
                    self.append(nu)
                    self._nuts.append(nu)

    def as_hole(self,inflation=None):
        """Return the PCB such that it can be used to remove
        material from surrounding to fit into it."""
        return self._obj[0]._obj[0].as_hole(inflation)

    def get_screws(self,screwclass,**kwargs):
        """return screws using the class passed in, useful to show where they go in a model"""
        u=Union()
        for i in self._holes:
            u._obj.append(screwclass(**kwargs).translate(i[0],i[1],self._obj[0]._z))
        return u
    
class NVMeBaseDUO(Union):
    def __init__(self,**kwargs):
        super().__init__(
                PCB(x=56,y=88.2,z=1.4,
                    holes=[(3.5,4.5,2.7),
                           (56-3.5,4.5,2.7),
                           (3.5,58+4.5,2.7),
                           (56-3.5,58+4.5,2.7),
                           ]),
                **kwargs)

class RPiZ(Union):
    def __init__(self,header=False, screwargs=None,nutargs=None,**kwargs):
        super().__init__(
                PCB(x=30,y=65,z=1.4,
                    holes=[(3.5,3.5,2.7),
                           (30-3.5,3.5,2.7),
                           (3.5,65-3.5,2.7),
                           (30-3.5,65-3.5,2.7),
                           ],
                    screwargs=screwargs, nutargs=nutargs),
                    bbox=[Vec(0,0,0),Vec(30,65,5)],
                **kwargs)
        self.parts["pcb"]=self._obj[-1]
        self.tag(Tag.PREVIEW)
        self.tag(Tag.PCB)
        if header:
            self+=PinHeader(x=2,y=20).translate(-2.54/2+3.5,7+2.54/2,1.4)
            self.parts["pins"]=self._obj[-1]
        self+=MicroSDHolder().rotate_z(0).translate(8,0,1.4)
        self.parts["microsd"]=self._obj[-1]
        self+=MiniHDMISocket().rotate_z(90).translate(30.3,12.4,1.4)
        self.parts["minihdmi"]=self._obj[-1]
        self+=MicroUSBSocket().rotate_z(90).translate(30.3,41.4,1.4)
        self.parts["microusb2"]=self._obj[-1]
        self+=MicroUSBSocket().rotate_z(90).translate(30.3,54,1.4)
        self.parts["microusb1"]=self._obj[-1]
        self+=CSI2Camera().rotate_z(180).translate(15+8.5,65,1.4)
        self.parts["csi"]=self._obj[-1]
        self._holes=self._obj[0]._holes
        self._screws=self._obj[0]._screws
        self._nuts=self._obj[0]._nuts
        self.tag_all(Tag.PCB)

    def get_screws(self,screwclass,**kwargs):
        return self._obj[0].get_screws(screwclass,**kwargs)


class RPi5(Union):
    def __init__(self,screwargs=None,nutargs=None,**kwargs):
        #print("rpi nutargs:",nutargs)
        super().__init__(
                PCB(x=56,y=85,z=1.4,
                    holes=[(3.5,3.5,2.7),
                           (56-3.5,3.5,2.7),
                           (3.5,58+3.5,2.7),
                           (56-3.5,58+3.5,2.7),
                           ],
                    screwargs=screwargs, nutargs=nutargs),
                    bbox=[Vec(-1,-2,-2),Vec(57,87.5,22)],
                **kwargs)
        self.tag(Tag.PREVIEW)
        self.parts["pcb"]=self._obj[-1]
        self+=EthernetSocket().rotate_z(180).translate(45.8,67+21.5,1.4)
        self.parts["ethernet"]=self._obj[-1]
        self+=DualUSBSocket().rotate_z(180).translate(9,67+17.5+3,1.4)
        self.parts["usb1"]=self._obj[-1]
        self+=DualUSBSocket().rotate_z(180).translate(26.9,67+17.5+3,1.4)
        self.parts["usb2"]=self._obj[-1]
        self+=PinHeader(x=2,y=20).translate(-2.54/2+3.5,7+2.54/2,1.4)
        self.parts["pins"]=self._obj[-1]
        self+=USBCSocket().rotate_z(90).translate(56+2+1.3,11.2,1.4)
        self.parts["usbc"]=self._obj[-1]
        self+=MicroHDMISocket().rotate_z(90).translate(56+2.7,25.8,1.4)
        self.parts["microhdmi1"]=self._obj[-1]
        self+=MicroHDMISocket().rotate_z(90).translate(56+2.7,39.2,1.4)
        self.parts["microhdmi2"]=self._obj[-1]
        self+=MicroSDHolder().rotate_z(0).translate(22.6,0,-1.2)
        self.parts["microsd"]=self._obj[-1]
        self._holes=self._obj[0]._holes
        self._screws=self._obj[0]._screws
        self._nuts=self._obj[0]._nuts
        self.tag_all(Tag.PCB)

    def get_screws(self,screwclass,**kwargs):
        return self._obj[0].get_screws(screwclass,**kwargs)

class RPiCameraV21Lense(Box):
    def __init__(self, x=8.5, y=8.5, z=5.5, color="black",**kwargs):
        super().__init__(x=x,y=y,z=z,color=color,**kwargs)

    def cutout(self, clearance=1, h=5):
        cut=RoundHole(r=3+clearance,h=h)
        cut._translate(self._x/2, self._y/2, self._z)
        return cut


class RPiCameraV21(Union):
    def __init__(self,screwargs=None,nutargs=None,**kwargs):
        x=25
        y=24
        z=1.4
        super().__init__(
                PCB(x=x,y=y,z=z,
                    holes=[(9.3,2,2),
                           (x-2,2,2),
                           (9.3,y-2,2),
                           (x-2,y-2,2),
                           ],
                    screwargs=screwargs, nutargs=nutargs),
                    bbox=[Vec(0,0,-2.6),Vec(x,y,7)],
                **kwargs)
        self.tag(Tag.PREVIEW)
        self.parts["pcb"]=self._obj[-1]
        self.tag(Tag.PCB)
        self+=CSI2MiniCamera().rotate_z(90)
        self._obj[-1]._translate_to("yZ",self._obj[0].point("xz"))
        self.parts["csi"]=self._obj[-1]
        c=RPiCameraV21Lense().translate(5,y/2-8.5/2,z)
        self+=c
        self.parts["camera"]=self._obj[-1]
        self._holes=self._obj[0]._holes
        self._screws=self._obj[0]._screws
        self._nuts=self._obj[0]._nuts
        self.tag_all(Tag.PCB)

    def get_screws(self,screwclass,**kwargs):
        return self._obj[0].get_screws(screwclass,**kwargs)

class RPi5DUalNVME(Union):
    def __init__(self,screwargs=None, nutargs=None,**kwargs):
        super().__init__( RPi5(screwargs=screwargs, nutargs=nutargs),**kwargs)
        self._obj.append(NVMeBaseDUO().translate(0,-1,-12-1.4))
        self.parts=self._obj[0].parts

        self._holes=self._obj[0]._holes
        self._screws=self._obj[0]._screws
        self._nuts=self._obj[0]._nuts
        self.tag(Tag.PREVIEW)

        r=self._obj[0]._bbox
        self._bbox=[r[0]+Vec(-2,-3,-13.4-r[0].z),r[1]+Vec(0,0,0)]

    def get_screws(self,screwclass,**kwargs):
        return self._obj[0].get_screws(screwclass,**kwargs)


class BoxForPcb(Union):
    def __init__(self,boxclass, pcb, boxclassarg={}, rotate=0,delta_min=None, delta_max=None,
                 nutcase=Vec(None,None,5),**kwargs):
        """Create a box for a pcb, expects pcb to have _bbox defined,
           and screws
           nutcaseheight is the height of the part that houses the nut"""
        self.pcb=pcb
        self.rotate=rotate
        self.delta_min=delta_min
        self.delta_max=delta_max
        r=pcb._bbox
        if nutcase is None:
            x=None
            y=None,
            z=5
        else:
            x=nutcase.x
            y=nutcase.y
            z=nutcase.z
        if z is None:
            z=5
        if len(pcb._nuts)>0:
            x=pcb._nuts[0]._m*4
            y=pcb._nuts[0]._m*4

        nutcase=Vec(x,y,z)

        inner = r[1]-r[0]
        #print("inner:",inner,r[0])
        box=boxclass(inner_width=inner.x,inner_height=inner.z+z,inner_depth=inner.y, **boxclassarg
                     ).translate(r[0].x, r[0].y, r[0].z-z)
        bbox=box.bbox()
        # fixme: add rotate, at least for 90, 180 and 270
        super().__init__(box,pcb=pcb, bbox=bbox, delegate=box, delta_min=delta_min, delta_max=delta_max,
                         nutcase=nutcase,**kwargs)
        ns=pcb._nuts
        for nut in ns:
            s=Box(nutcase.x,nutcase.y,nutcase.z+0.1)
            s._mtx=nut._mtx.copy()
            s._mtx.matrix[2][3]=0
            s._translate(-r[0].x-nutcase.x/2+box._thick, -r[0].y-nutcase.y/2+box._thick, +box._thick-0.1)
            #s._translate(0-box._thick, 0-box._thick, +box._thick)
            #s._mtx.matrix[1][3]=box._thick
            #s._mtx.matrix[0][3]=box._thick
            s.tag('BOX')
            box.append(s)

        self["box"]=box
        self["pcb"]=pcb

#        if ns is not None:
#            print("NS:",ns)
