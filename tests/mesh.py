#!/usr/bin/env python3
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from tester import Tester
import ccq

points = [
    (0, 0, 0),
    (10, 0, 0),
    (10, 10, 0),
    (0, 10, 0),
    (0, 0, 10),
    (10, 0, 10),
    (10, 10, 10),
    (0, 10, 10)
]
triangles = [
    (0, 1, 2), (0, 2, 3),   # Bottom face
    (4, 5, 6), (4, 6, 7),   # Top face
    (0, 1, 5), (0, 5, 4),   # Side face 1
    (1, 2, 6), (1, 6, 5),   # Side face 2
    (2, 3, 7), (2, 7, 6),   # Side face 3
    (3, 0, 4), (3, 4, 7)    # Side face 4
]

m=ccq.Mesh(points, triangles)
Tester("BoxMesh", m, 1);

points+=[ccq.Vec(5,5,-5), ccq.Vec(5,5,15)]
m=ccq.Mesh(points)
Tester("BoxMeshConvex", m, 1);

s0=ccq.Sphere(r=1).color("green")
b=(s0+s0.translate(5,0,0)+s0.translate(2.5,5,0)).toMesh().hull().minsize(2)
Tester("Hull", b, 1);


prism3=[ [[0,0,0],[5,0,10],[10,0,0]],
         [[-1,6,0],[5,5,12],[11,5,0]],
         [[-5,12,0],[5,12,12],[15,12,0]]]

p=ccq.Snake(prism3)
Tester("Prism3", p, 1);

prism4=[ [[0,0,0],[0,0,5],[5,-1,5],[5,0,0]],
         [[0,10,0],[0,10,8],[8,11,8],[8,10,0]],
         [[0,15,0],[0,15,8],[8,19,8],[8,19,0]],
         [[0,16,0],[0,16,8],[0,19,8],[0,19,0]],
         [[-5,16,0],[-5,16,8],[-9,19,8],[-9,19,0]],
         [[-5,-8,0],[-5,-8,8],[-9,-10,8],[-9,-10,3]],
         [[-4,-8,0],[-4,-8,8],[0,-10,8],[0,-10,3]],
        ]

p=ccq.Snake(prism4,closed=True)
Tester("Prism4", p, 1);


c1=ccq.Path.circle(r=10,steps=30).to3d(0)
c2=ccq.Path.circle(r=10,steps=30).to3d(1)
c3=ccq.Path.circle(r=8,steps=30).to3d(2)
c4=ccq.Path.circle(r=8,steps=30).to3d(3)
c5=ccq.Path.circle(r=10,steps=30).to3d(4)
c6=ccq.Path.circle(r=10,steps=30).to3d(5)

#p=ccq.Snake([c1,c2,c3,c4,c5,c6],closed=False)
cc=[c1,c2,c3,c4,c5,c6]

p=ccq.Snake(cc)
Tester("Prism5", p, 1)

triangle=ccq.Path.create([[-1,0],[1,0],[0,1]])
sn=ccq.Path.create([[0,0,0],[0,10,0],
                     [10,10,0],
                     [10,10,10],
                     [10,0,10],[10,0,0]
                     ],
                    closed=True)
rot=[10,20,30,40,50,60,70,80]
rot=None
p=ccq.SnakeExtrude(triangle,sn, 
                   rot=rot, mintriangle=0.2)
Tester("SnakeExt1", p, 1)


triangle=ccq.Path.create([[-5,0],[2,0],[2,1],[-5,0.1]])
sn=ccq.Path.helix(r=20,z=20,a1=100, a2=180, dist=3)
p=ccq.SnakeExtrude(triangle,sn, mintriangle=0.2, orientation="fixed")
Tester("SnakeHelix", p, 1)

triangle=ccq.Path.create([[-1,0],[1,0],[0,5]])
#sn=ccq.Path.circle(center=ccq.Vec(20,0,0),r=20, dist=5, a1=180, a2=90)
#sn._circleto(ccq.Vec(40,20,0), ccq.Vec(40,20,20),dist=5)
#sn._rotate_y(-40)
sn=ccq.Path.helix(r=20,z=50,a1=100, a2=580, dist=3)
p=ccq.SnakeExtrude(triangle,sn, mintriangle=0.2, orientation="upright")
Tester("SnakeUp", p, 1)

sn=ccq.Path.circle(r=20,a1=0, a2=270, dist=3).to3d(z=0).rotate_y(90)
p=ccq.SnakeExtrude(triangle,sn, mintriangle=0.2, orientation="upright")
Tester("SnakeCircle", p, 1)


Tester.run()
