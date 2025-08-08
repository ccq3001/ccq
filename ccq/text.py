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

import cadquery as cq
from .shape3d import Render, CCP_Object
from .geom import Vec

# find fonts for a unicode endpoint (in hex):
# fc-list :charset=2600

class Text(CCP_Object):
    def __initsig__(self,
        txt: str,
        fontsize: float,
        distance: float,
        cut: bool = True,
        combine = False,
        clean: bool = True,
        font: str = "Arial",
        fontPath = None,
        kind = "regular", # regular, bold, italic
        halign  = "center", # left, center, right
        valign  = "center", # top, center, bottom
                    **kwargs):

        sh = self._base_shape(None)
        bbox = self._base_shape(None).BoundingBox()
        self._bbox=Vec((bbox.xmin,bbox.ymin,bbox.zmin),Vec(bbox.xmax,bbox.ymax,bbox.zmax))
        #print("TEXT: bbox:",bbox.xmin,bbox.ymin,bbox.zmin,bbox.xmax,bbox.ymax,bbox.zmax)


    def _base_shape(self,render):
        text_object = cq.Workplane("XY").text(self._txt,
                      self._fontsize, self._distance,
                      self._cut, self._combine,
                      self._clean, self._font,
                      self._fontPath, self._kind,
                      self._halign, self._valign)
        return text_object.val()




