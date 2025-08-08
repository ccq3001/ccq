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
import numpy as np

from .shape3d import CCP_Object, Union, Difference
from .tag import Tag
from .geom import Vec
from .screws import MScrew, MNut, SOCKET_FLAT
from .mesh import Snake
from .solid import Box, Cylinder
from .extrude import Extrude, Revolve

# boxes should include four parameters:
# inner_width, inner_depth and inner_height for inner dimensions
# these are used by function that calculate box sizes based on what need to go into the box

class SlidingCover(Union):
    # slider is in % opf thickness
    def __init__(self, width=None, depth=None, height=None,
                          inner_width=None, inner_depth=None, inner_height=None,
                    slider=0.8, thick=1.6, bumpheight=0.6,clearance=0.1,
                    screwm=None,**kwargs):
        if width is None:
            width=inner_width+2*thick
        if depth is None:
            depth=inner_depth+2*thick
        if height is None:
            height=inner_height+2*thick
        bbox=(Vec(0,0,0),Vec(width,depth,height))
        super().__init__(
                width=width, depth=depth, height=height,
                slider=slider, thick=thick, bumpheight=bumpheight,clearance=clearance,
                bbox=bbox, **kwargs
        )
        bot=Box(x=width, y=depth, z=thick)
        front=Box(x=width, y=thick, z=height-thick-clearance/2)
        co=None
        if screwm is not None:
            sw=screwm*3
            slen=sw*2

            screw=MScrew(screwm,h=sw*3,head=SOCKET_FLAT).translate(0,0,thick-clearance
                                   ).translate(width/2,thick+sw/2,height-thick)

            nut=MNut(screw,offset=screwm+thick);
            co=nut.cutout(depth=10,above=10)

            if slen>height-thick-clearance:
                sn=Box(x=sw, y=sw, z=height-thick-clearance/2).translate(width/2-sw/2,thick,0)
            else:
                h=height-thick-clearance/2-sw*2
#                snake=[[[0,-0.1,0],[sw,-0.5,0],[sw,0.1,0],[0,0.1,0]],
#                       [[0,-0.1,sw],[sw, -0.5  ,sw],[sw,sw,sw],[0,sw,sw]]]
#                       #[[0,-0.1,2*sw],[sw, -0.5  ,2*sw],[sw,sw,2*sw],[0,sw,2*sw]]]
                snake=[[[0,-0.1,0],[sw,-0.1,0],[sw,0.1,0],[0,0.1,0]],
                       [[0,-0.1,sw],[sw, -0.1  ,sw],[sw,sw,sw],[0,sw,sw]],
                       [[0,-0.1,2*sw],[sw, -0.1  ,2*sw],[sw,sw,2*sw],[0,sw,2*sw]]]
                sn=Snake(snake).translate(width/2-sw/2,thick-0.1,h)

            #sn._mesh=True
            #co._mesh=True
            ddd=sn-co
            #ddd._mesh=True
            front+=ddd
            #front+=sn

            #screw.tag('PREVIEW')
            #nut.tag('PREVIEW')
            #front+=screw+nut
            #co.tag('SHOW')
            #front-=co


        back=Box(x=width, y=thick, z=height).translate(0,depth-thick,0)
        left=Box(x=thick, y=depth-thick, z=height)
        right=left.translate(width-thick,0,0)
        bot.tag('BOX').tag('BOX_BOTTOM')
        front.tag('BOX').tag('BOX_FRONT')
        back.tag('BOX').tag('BOX_BACK')
        left.tag('BOX').tag('BOX_LEFT')
        right.tag('BOX').tag('BOX_RIGHT')

        top=Box(x=width-thick*2-clearance*2, y=depth-clearance-thick, z=thick)
        #:top=top-Box(width/2,y=3,z=min(thick-0.4,thick*2/3)+1).translate(width/4-thick-clearance,thick,thick-min(thick-0.4,thick*2/3))

        # Groove to open slider
        if screwm is None:
            liftdepth=min(depth/2-thick,15)
            liftheight=min(thick-0.4,thick*2/3)
            lifttr= [[0,0],[0,liftdepth+1],[liftheight,liftdepth],[liftheight,0]]
            lift=Extrude(lifttr,thick*6).rotate_y(90).rotate_x(180).translate(width/2-thick*4,liftdepth+2*thick+(0 if co is None else thick*3),thick-liftheight+0.001)

            top=top-lift
            # bump/stopper
            if bumpheight>0:
                btriangle=[[0,0],[0,thick],[bumpheight,0],[0,0]]
                bump=Extrude(btriangle,thick*4).rotate_y(90).translate(width/2-thick*3,thick+clearance,0.001)
                top=top+bump

        top=top.translate(thick+clearance,0,height-thick)
        if co is not None:
            top-=co

        top.tag('BOX_TOP')

        e=(math.sqrt(2)+1)*clearance;

        triangle=[[0,0],[thick*slider,0],[thick*slider,clearance],[0,thick*slider+clearance],[0,0]];
        cut_triangle=[[0,0],[thick*slider,0],[thick*slider,e],[0,thick*slider+e],[0,0]];


        x=Extrude(triangle,depth-clearance-thick)
        x.tag('BOX_TOP')
        xright=x.rotate_x(90).translate(width-thick-clearance-0.001,depth-clearance-thick,height-thick)
        xleft=x.rotate_x(90).rotate_z(180).translate(thick+clearance+0.001,0,height-thick)

        xcut=Extrude(cut_triangle,depth+2*clearance)
        xcutright=xcut.rotate_x(90).translate(width-thick-0.001,depth,height-thick-clearance/2)
        right=right-xcutright
        right.tag('BOX').tag('BOX_RIGHT')

        xcutleft=xcut.rotate_x(90).rotate_z(180).translate(thick+0.001,-0.001,height-thick-clearance/2)
        left=left-xcutleft
        left.tag('BOX').tag('BOX_LEFT')


        r=Revolve(triangle,90).rotate_x(90)
        r.tag('BOX_TOP')
        rleft=r.rotate_z(90).translate(thick+clearance+0.001,depth-clearance-thick-0.001,height-thick)
        rright=r.translate(width-thick-clearance-0.001,depth-clearance-thick-0.001,height-thick)

        bx=Extrude(triangle,width-2*clearance-2*thick).rotate_x(90).rotate_z(90).translate(thick+clearance,depth-clearance-thick-0.001,height-thick)
        bx.tag('BOX_TOP')
        bxcut=Extrude(cut_triangle,width-2*thick).rotate_x(90).rotate_z(90).translate(thick,depth-thick-0.001,height-thick-clearance/2)
        r=Revolve(cut_triangle,90).rotate_x(90)
        rleft_cut=r.rotate_z(90).translate(thick+0.001,depth-thick-0.001,height-thick-clearance/2)
        rright_cut=r.translate(width-thick-0.001,depth-thick-0.001,height-thick-clearance/2)
        back=back-bxcut-rleft_cut-rright_cut
        back.tag('BOX').tag('BOX_BACK')

        self._mtx._translate(-thick,-thick,-thick)
        self["front"]=front
        self["back"]=back
        self["left"]=left
        self["right"]=right
        self["bot"]=bot
        self["top"]=top

        #front._mesh=True
        self._obj=[bot,front,back,left,right,top,xleft,xright,rright,rleft,bx]

