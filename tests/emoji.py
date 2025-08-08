#!/usr/bin/env python3
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from tester import Tester
import ccq

c=ccq.Emoji.Squares().extrude()
render=ccq.Render()
Tester("squares", c, 4, render=render);

p=ccq.Emoji.FlagCalifornia()
c=p.extrude()
render=ccq.Render()
Tester("california", c, 25, render=render, plot=p);

p=ccq.Emoji.FlagKorea()
c=p.extrude()
render=ccq.Render()
Tester("korea", c, 4, render=render, plot=p);

Tester.run()
