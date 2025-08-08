#!/usr/bin/env python3
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from tester import Tester
import ccq

m3=ccq.MScrew(3,10)
m2=ccq.MScrew(2,10,head=ccq.SOCKET_FLAT).translate(8,0,0)
m25=ccq.MScrew(2.5,10,head=ccq.BUTTON_HEAD).translate(16,0,0)
m4=ccq.MScrew(3,10,head=ccq.LOW_HEAD).translate(24,0,0)
m5=ccq.MScrew(5,10,head=ccq.SOCKET_SET).translate(32,0,0)

b=m3+m2+m25+m4+m5
bx=ccq.Box(40,5,20).translate(-4,0,-12)
bx=(bx-m3.cutout(above=3)-m2.cutout(above=3)-m25.cutout(above=3)-m4.cutout(above=3)-m5.cutout(above=3))
b+=bx.translate(0,10,0)
Tester("MScrews", b, 40)

n1=ccq.MNut(2,form=ccq.HEX_NUT)
n2=ccq.MNut(3,form=ccq.HEX_NUT)
n3=ccq.MNut(4,form=ccq.HEX_NUT)
n4=ccq.MNut(3,form=ccq.SQUARE_NUT)
n5=ccq.MNut(4,form=ccq.SQUARE_NUT)

b=n1+n2.translate(8,0,0)+n3.translate(8,8,0)+n4.translate(0,8,0)+n5.translate(16,8)
Tester("MNuts", b.translate(0,20,0), 20)

w1=ccq.MWasher(2)
w2=ccq.MWasher(3)
w3=ccq.MWasher(4)
w4=ccq.MWasher(4,h=15)
b=w1+w2.translate(8,0,0)+w3.translate(8,8,0)+w4.translate(0,8,0)
Tester("MWasher", b.translate(0,-20,0), 12)

b=ccq.Box(7,7,1).translate(-3.5,-3.5,10)
b2=b-ccq.RoundHole(r=3,h=20,cutout=8).rotate_z(33).translate(0,0,10).show(True)
u2=b2
for r in range(1,13):
    u2+=b2.rotate_x(r*30).translate(r*8,0,0)

#c=ccq.Union(u,u2).rotate_y(20)

render=ccq.Render(plate=ccq.Plane(ccq.Vec(0,0,0),ccq.Vec(0,1,0)))
render.overhang_angle=45
Tester("Holes", u2, 35, render=render)


u=ccq.Union()
b2=ccq.RoundHole(r=3,r2=1,h=20,cutout=8).rotate_z(33).translate(0,0,10)
for n in range(1,10,3):
    u+=b2.rotate_x(n*36)
    if n!=0 and n!=5:
        u+=b2.rotate_y(n*36)
    if n==2 or n==3 or n==7 or n==8:
        u+=b2.rotate_y(n*36).rotate_z(45)
        u+=b2.rotate_y(n*36).rotate_z(-45)
Tester("ConeHole", u, 13)

b0=ccq.RoundHole(r=[3,3,4,5],h=[4,0,1],cutout=8)
b1=b0.rotate_y(90).translate(0,10,0)
b2=b0.rotate_y(25).translate(0,20,0)
u=b0+b1+b2
Tester("MultiSegmentHole", u, 13)

m3=ccq.MScrew(3,20,head=ccq.SOCKET_FLAT)
n1=ccq.MNut(m3, form=ccq.SQUARE_NUT,offset=8.20,rotate=0.0)
c=n1.cutout(depth=10,above=15,below=10,cutout_top=30,cutout_bottom=30,cutout_bottom_rotate=30.0)
#bb=ccq.Box(4,4,12).translate(0,10,-20)

u=m3+n1 +c.translate(0,10,0)
u._translate(0,0,20)._rotate_x(0)
Tester("NutCut", u, 23)

Tester.run()
