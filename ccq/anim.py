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

import matplotlib.pyplot as plt
import numpy as np

from .extrude import Extrude
from .shape3d import CCP_Object
from .geom import Circle, Line, Vec, RegPolyMath, Mtx2d
from .path import Path


class Anim:
    def __init__(self, fn):
        """ fn must return one or more objects to display, taking one arg in (time) """
        self._fn=fn

class Anim2d(Anim):
    def __init__(self, fn):
        """ fn must return one or more 2d curves, taking one arg in (time) """
        super().__init__(fn)

    def on_keypress(self, event):
        if event.key == 'q':
            self.plt.close(event.canvas.figure)
            return

        s=self.step
        if event.key == 'l':
            self.step+=0.1
        if event.key == 'h':
            self.step-=0.1
        if event.key == 'j':
            self.step+=1
        if event.key == 'k':
            self.step-=1
        if s!=self.step:
            self.plot()
            self.plt.show()
            return

    def plot(self):
        #print("plotting using step:",self.step)
        self.ax.clear()
        cs = self._fn(self.step)
        for c in cs:
            c.plot(self.ax)

    def run(self):
        # Create plot
        fig, ax = plt.subplots()

        # Add multiple lines
        #ax.plot(x, y1, label='sin(x)')
        #ax.plot(x, y2, label='cos(x)')
        #ax.plot(x, y3, label='tan(x)')

        # Customize plot
        #ax.set_xlabel('x')
        #ax.set_ylabel('y')
        #ax.set_title('Multiple Lines Plot')
        #ax.legend()
        #ax.grid(True)

        # Show plot
        self.plt=plt
        self.ax=ax
        self.step=0
        self.plot()
        fig.canvas.mpl_connect('key_press_event', self.on_keypress)
        screen_width, screen_height = fig.canvas.get_tk_widget().winfo_screenwidth(), fig.canvas.get_tk_widget().winfo_screenheight()
        fig.set_size_inches(screen_width / fig.dpi, screen_height / fig.dpi, forward=True)

        plt.show()


class Anim3d(Anim):
    def __init__(self, fn):
        """ fn must return one or more 3d curves, taking one arg in (time) """
        super().__init__(fn)
