#!/usr/bin/env python3
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from tester import Tester
import ccq


t=ccq.Text("CQ 2.0 ☀️ \n♔♕♖♗♘♙\n♚♛♜♝♞♟",
           fontsize=10, distance=15,
           fontPath="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
           )
Tester("Text", t, 1)



Tester.run()
