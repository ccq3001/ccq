#!/usr/bin/env python3
import sys
import os
import math
import json
import unittest
import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from ccq import Render, Vec, Mtx3d, Plane, Circle, Line, Mtx2d, from_json, to_json 

class TestVec(unittest.TestCase):
    def setUp(self):
        self.v1 = Vec(1, 2, 3)
        self.v2 = Vec(4, 5, 6)
        self.scalar = 2

    def test_addition(self):
        result = self.v1 + self.v2
        expected = Vec(5, 7, 9)
        self.assertEqual(result, expected)
        v=self.v1.copy()
        v+=self.v2
        self.assertEqual(v, expected)
        self.assertNotEqual(v, self.v1)

    def test_circle(self):
        v1=Vec(0,0)
        v2=Vec(1,1)
        v3=Vec(0,2)
        v=Vec.circle_center(v1,v2,v3)
        self.assertEqual(v, Vec(0,1))

        v1=Vec(0,0,0)
        v2=Vec(1,1,1)
        v3=Vec(0,2,2)
        v=Vec.circle_center(v1,v2,v3)
        self.assertEqual(v, Vec(-0.5,1,1))

        points = [Vec(0, 0), Vec(1, 1), Vec(2, 2), Vec(-1, 1), Vec(0, 2)]
        r = Vec.mincircle(*points)
        #print("r:",r)
        self.assertEqual(r[0], Vec(0.5, 1.5))

        v1=Vec(0,0,0)
        v2=Vec(0,0,2)
        v3=Vec(1,0,1)
        v4=Vec(0,1,1)
        v=Vec.sphere_center(v1,v2,v3,v4)
        self.assertEqual(v, Vec(0,0,1))


        points = [
            Vec(0, 0, 0), Vec(1, 1, 1), Vec(-1, -1, -1), Vec(-1, 1, 0),
            Vec(1, 0, 1), Vec(0, 0, 1), Vec(-1, 0, -1), Vec(1, -1, 1)
        ]
        r = Vec.mincircle(*points)
        self.assertEqual(r[0], Vec(0, 0, 0))


    def test_json(self):
        j=json.dumps(to_json(self.v1))
        v=from_json(json.loads(j))
        self.assertEqual(v, self.v1)

    def test_python(self):
        p=repr(self.v1)
        r=repr(self.v1)
        self.assertEqual(r, p)
        v=eval(r)
        self.assertEqual(v, self.v1)

    def test_subtraction(self):
        result = self.v1 - self.v2
        expected = Vec(-3, -3, -3)
        self.assertEqual(result, expected)

    def test_scalar_multiplication(self):
        result = self.v1 * self.scalar
        expected = Vec(2, 4, 6)
        self.assertEqual(result, expected)

        result = self.scalar * self.v1
        expected = Vec(2, 4, 6)
        self.assertEqual(result, expected)

        v=self.v1.copy()
        v*=self.scalar
        self.assertEqual(v, expected)
        self.assertNotEqual(v, self.v1)

    def test_dot_product(self):
        result = self.v1.dot(self.v2)
        expected = 32  # 1*4 + 2*5 + 3*6
        self.assertEqual(result, expected)

        result = self.v1 * self.v2
        self.assertEqual(result, expected)

    def test_neg(self):
        v = -self.v1
        expected = Vec(-1, -2, -3)
        self.assertEqual(v, expected)

    def test_cross_product(self):
        result = self.v1.cross(self.v2)
        expected = Vec(-3, 6, -3)  # (2*6 - 3*5, 3*4 - 1*6, 1*5 - 2*4)
        self.assertEqual(result, expected)

    def test_angle(self):
        v1=Vec(1,0,0)
        v2=Vec(0,2,3)
        self.assertAlmostEqual(v1.angle(v2), 90)
        self.assertAlmostEqual(Vec.angle(v1,v2), 90)

        v1=Vec(1,0)
        v2=Vec(0,-1)
        self.assertAlmostEqual(v1.angle(v2), 90)
        self.assertAlmostEqual(v1.angle_left(v2), 270)
        self.assertAlmostEqual(v1.angle_right(v2), 90)
        v2=Vec(0,1)
        self.assertAlmostEqual(v1.angle(v2), 90)
        self.assertAlmostEqual(v1.angle_left(v2), 90)
        self.assertAlmostEqual(v1.angle_right(v2), 270)

    def test_mag(self):
        result = self.v1.mag()
        expected = math.sqrt(14)  # sqrt(1^2 + 2^2 + 3^2)
        self.assertAlmostEqual(result, expected)

    def test_normalize(self):
        result = self.v1.norm()
        norm = self.v1.mag()
        expected = Vec(1/norm, 2/norm, 3/norm)
        self.assertAlmostEqual(result.x, expected.x)
        self.assertAlmostEqual(result.y, expected.y)
        self.assertAlmostEqual(result.z, expected.z)

class TestLine(unittest.TestCase):
    def test_intersect(self):
        l1 = Line.pp(Vec(0,0), Vec(10,0))
        l2 = Line.pp(Vec(3,5), Vec(3,4))

        self.assertEqual(l1.intersect(l2), [Vec(3, 0)])
        self.assertEqual(l2.intersect(l1), [Vec(3, 0)])

        l1 = Line.pp(Vec(0,0), Vec(-1,-1))
        l2 = Line.pp(Vec(3,5), Vec(3,4))
        self.assertEqual(l1.intersect(l2), [Vec(3, 3)])
        self.assertEqual(l2.intersect(l1), [Vec(3, 3)])

    def test_proj(self):
        l = Line.pp(Vec(0,4), Vec(10,4))
        p = l.project(Vec(10,10))
        self.assertEqual(p, Vec(10,4))
        p = l.project(Vec(10,-10))
        self.assertEqual(p, Vec(10,4))

        l = Line.pp(Vec(0,0), Vec(-2,-2))
        p = l.project(Vec(10,0))
        self.assertTrue(p, Vec(5,5))

    def test_json(self):
        l = Line(Vec(0,-3), Vec(10,0))
        j = json.dumps(to_json(l))
        l2 = from_json(json.loads(j))
        self.assertEqual(l, l2)

    def test_python(self):
        l = Line(Vec(0,-3), Vec(10,0))
        p = repr(l)
        l2 = eval(p)
        self.assertEqual(l, l2)

    def test_closest(self):
        l1 = Line(Vec(0,0,2), Vec(0,4,0))
        l2 = Line(Vec(3,4,3), Vec(-5,0,0))
        res=l1.closest(l2)
        self.assertEqual(res[0], Vec(0,4,2))
        self.assertEqual(res[1], Vec(0,4,3))

    def test_mtx(self):
        l1 = Line(Vec(0,0,2), Vec(0,4,0))
        m=Mtx3d().translate(1,2,3)
        r1=m*l1
        self.assertEqual(r1, Line(Vec(1,2,5), Vec(0,4,0)))
        m=m.rotate_z(30)
        r2=m*l1
        self.assertAlmostEqual(r2,Line(point=Vec(-0.13397459621556118,2.232050807568877,5.0),vec=Vec(-1.9999999999999998,3.464101615137755,0.0)))

class TestMtx3d(unittest.TestCase):
    def test_mult(self):
        m1 = Mtx3d()
        m2 = Mtx3d()
        result = m1 * m2
        expected = Mtx3d()
        self.assertEqual(result, expected)

        m1._translate(1, 2, 3)
        v=[1,1,1]
        v=m1*v
        self.assertEqual(v, [2,3,4])

        v=Vec(1,1,1)
        v=m1*v
        self.assertEqual(v, [2,3,4])

    def test_json(self):
        m = Mtx3d()
        m._rotate(15,Vec(1,2,3))
        m._translate(-1,2,3)

        j = json.dumps(to_json(m))
        m2=from_json(json.loads(j))
        self.assertEqual(m, m2)

    def test_python(self):
        m = Mtx3d()
        m._rotate(15,Vec(1,2,3))
        m._translate(-1,2,3)

        p = repr(m)
        m2 = eval(p)
        self.assertEqual(m, m2)

    def test_mtxsc(self):
        m = Mtx3d()
        x = m*12

        self.assertEqual(x, 12)
        m._rotate(15,Vec(1,2,3))
        x = m*12
        self.assertEqual(x, 12)

        m._scale(2,2,2)
        x = m*12
        self.assertAlmostEqual(x, 24)

    def test_rotate(self):
        m = Mtx3d()
        m1=m.rotate_x(15)
        m2=m.rotate(15,Vec(1,0,0))
        self.assertEqual(m1,m2)

        m1=m.rotate_y(15)
        m2=m.rotate(15,Vec(0,1,0))
        self.assertEqual(m1,m2)

        m1=m.rotate_z(15)
        m2=m.rotate(15,Vec(0,0,1))
        self.assertEqual(m1,m2)

        m=Mtx3d()
        m._rotate_v1v2(Vec(1,0,0), Vec(0,0,1))
        print("MM:",m.axis_rotations())


    def test_xyz(self):
        c=Mtx3d(x=Vec(1,0,0), y=Vec(0,1,0))
        self.assertEqual(c.z,Vec(0,0,1))
        c=Mtx3d(z=Vec(0,0,1), y=Vec(0,1,0))
        self.assertEqual(c.x,Vec(1,0,0))
        c=Mtx3d(x=Vec(1,0,0), z=Vec(0,0,1))
        self.assertEqual(c.y,Vec(0,1,0))

        nc=c.rotate_to(z=Vec(1,0,0))
        self.assertAlmostEqual((nc.x-Vec(0,0,-1)).mag(),0)
        self.assertEqual(nc.y,Vec(0,1,0))
        self.assertAlmostEqual((nc.z-Vec(1,0,0)).mag(),0 )

        #c=Mtx3d(x=Vec(2,1,0), y=Vec(0,3,1), z=Vec(0,0,4))
        #v=Vec(1,1,1)

    def test_rotate_around(self):
        v1 = Vec(1, 0, 0)
        v2 = Vec(0, 1, 0)
        v3 = Vec(0, 0, 1)
        m=Mtx3d()
        m._rotate_around(v1,v2,v3)


class TestMtx2d(unittest.TestCase):
    def test_mult(self):
        m1 = Mtx2d()
        m2 = Mtx2d()
        result = m1 * m2
        expected = Mtx2d()
        self.assertEqual(result, expected)

        m1._translate(1, 2)
        v=[1,1]
        v=m1*v
        self.assertEqual(v, [2,3])

        v=Vec(1,1)
        v=m1*v
        self.assertEqual(v, [2,3])

    def test_json(self):
        m = Mtx2d()
        m._rotate(15)
        m._translate(-1,2)

        j = json.dumps(to_json(m))
        m2=from_json(json.loads(j))
        self.assertEqual(m, m2)

    def test_python(self):
        m = Mtx2d()
        m._rotate(15)
        m._translate(-1,2)

        p = repr(m)
        m2 = eval(p)
        self.assertEqual(m, m2)

class TestCircle(unittest.TestCase):
    def test_python(self):
        c=Circle(Vec(1,1.5), 2)
        p=repr(c)
        c2=eval(p)
        self.assertEqual(c,c2)

    def test_json(self):
        c=Circle(Vec(1,1.5), 2)
        j=json.dumps(to_json(c))
        c2=from_json(json.loads(j))
        self.assertEqual(c,c2)

class TestPlane(unittest.TestCase):
    def setUp(self):
        self.v1 = Vec(1, 1, 1)
        self.v2 = Vec(1, 2, 3)
        self.plane = Plane(self.v1, self.v2)

    def test_distance(self):
        result = self.plane.distance(Vec(1, 1, 1))
        expected = 0
        self.assertAlmostEqual(result, expected)
        v = Vec(1, 1, 1)+Vec(0.5,1,1.5)
        result = self.plane.distance(v)
        expected = Vec(0.5,1,1.5).mag()
        self.assertAlmostEqual(result, expected)

    def test_intersect(self):
        v1 = Vec(1, 1, 1)
        v2 = Vec(0, 0, 1)
        p1 = Plane(v1, v2)
        l1 = Line(Vec(0,0,0),Vec(1,1,1))
        self.assertAlmostEqual(p1.intersect(l1)[0], Vec(1,1,1))


    def test_json(self):
        j=json.dumps(to_json(self.plane))
        p=from_json(json.loads(j))
        self.assertEqual(p, self.plane)

    def test_python(self):
        p=repr(self.plane)
        p2=eval(p)
        self.assertEqual(p2, self.plane)

    def test_translate(self):
        p = Plane(Vec(0, 0, 0), Vec(1, 1, 1))
        r=p.translate(2)
        self.assertAlmostEqual(r.point, Vec(2, 2, 2)/math.sqrt(3))
        self.assertEqual(r.norm, Vec(1, 1, 1).norm())
        p._translate(2)
        self.assertAlmostEqual(p.point, Vec(2, 2, 2)/math.sqrt(3))
        self.assertEqual(p.norm, Vec(1, 1, 1).norm())

class TestRender(unittest.TestCase):
    def test_layers(self):
        r = Render(plate=Plane(Vec(0, 0, 0), Vec(0, 0, 1)),)
        r.layerheight = 0.2
        r.firstlayer= 0.3

        self.assertEqual(r.plate.distance(Vec(0,0,0)),0)
        self.assertEqual(r.layer_at(Vec(0,0,0)), 0)
        self.assertEqual(r.plate.distance(Vec(0,0,0.1)),0.1)
        self.assertEqual(r.layer_at(Vec(0,0,0.1)), 0)
        self.assertEqual(r.layer_at(Vec(0,0,0.2)), 0)
        self.assertEqual(r.plate.distance(Vec(0,0,0.3)),0.3)
        self.assertEqual(r.layer_at(Vec(0,0,0.3)), 1)


if __name__ == '__main__':
    unittest.main()
