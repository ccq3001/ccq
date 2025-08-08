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

from typing import List, Union, Iterator
import math
import numpy as np
import random
import re

from .utils import expose_function, to_python

# some polygon calculations
class RegPolyMath:
    def __init__(self,n,r=1):
        self.n=n
        self.r=r

    @staticmethod
    def from_inner_outer(outer,inner):
        """Return a regular polynom with radius r, such that the
        inner radius is at least inner"""
        n=ceil(math.pi/math.acos(inner/outer))
        return RegPolyMath(n,outer)


    def inner_radius(self):
        """
        Calculate the inner radius of a polygon with given outer radius.
        :param outer: The outer radius of the polygon.
        :return: The inner radius of the polygon.
        """
        return self.r / (2 * math.sin(math.pi / self.n))

    def angle(self):
        return 360 / self.n

    @staticmethod
    def angle_delta(r, d):
        """assuming a circle of radius r and two points on the cirlce
        a distance d apart, return the angle between the two points
        at the center of the cirlce in degrees"""
        if d>2*r:
            d=0.49*r
        alpha = 2 * math.asin(d / (2*r))
        return alpha * 180 / math.pi

    @staticmethod
    def delta_angle(r, angle):
        """return distance between two points at radius r from the center
        and angle in degrees between them"""
        alpha = angle * math.pi / 180
        return 2 * r * math.sin(alpha / 2)

# vector or point
@expose_function
class Vec:
    """A class for 2D and 3D points and vectors. Many operations that
    expect a `Vec()` calls will also work if a list of ints or floats
    is used, making the source easier to read."""
    def __init__(self, values: Union['Vec', List[float], List[int]], *arg):
        if len(arg)>0:
            self.values=[values]+list(arg)
        elif isinstance(values, Vec):
            self.values = values.values.copy()
        else:
            self.values = list(values)

    @staticmethod
    def centroid(*args) -> "Vec":
        """calculate the geometrix center of a set of points"""
        l=[]
        for a in args:
            if type(a)!=Vec:
                a=Vec(a)
            l.append(a.values)
        return Vec(np.mean(l, axis=0))

    @staticmethod
    def mincircle(*points):
        """Find the center and radius of the smallest enclosing circle,
        uses the Welzl algorithm"""
        if len(points[0])==2:
            r=Vec._mincircle_2d(list(points))
            return r
        elif len(points[0])==3:
            r= Vec._mincircle_3d(list(points))
            return r
        raise ValueError("mincircle can only be used with 2D and 3D points")

    @staticmethod
    def _mincircle_2d(P, R=[], eps=1e-6):
        if len(P)==0 or len(R) == 3:
            if len(R) == 0:
                return Vec(0, 0), 0
            elif len(R) == 1:
                return R[0], eps
            elif len(R) == 2:
                center = Vec((R[0][0] + R[1][0]) / 2, (R[0][1] + R[1][1]) / 2)
                return center, (center-R[0]).mag()
            else:
                center = Vec.circle_center(R[0], R[1], R[2])
                return center, (center-R[0]).mag()

        idx = random.randint(0, len(P) - 1)
        p = P[idx]
        P[idx], P[-1] = P[-1], P[idx]

        center, radius = Vec._mincircle_2d(P[:-1], R=R, eps=eps)

        if (p-center).mag() <= radius:
            return center, radius

        return Vec._mincircle_2d(P[:-1], R=R + [p], eps=eps)

    @staticmethod
    def _mincircle_3d(P, R=[], eps=1e-6):
        if not P or len(P)==0 or len(R) == 4:
            if len(R) == 0:
                return Vec(0, 0, 0), 0
            elif len(R) == 1:
                return R[0], eps
            elif len(R) == 2:
                center = Vec(((R[0][i] + R[1][i]) / 2 for i in range(3)))
                return center, (center-R[0]).mag()
            elif len(R) == 3:
                # Find center of circle through 3 points
                center = Vec.circle_center(*R)
                return center, (center-R[0]).mag()
            else:
                center = Vec.sphere_center(*R)
                if center is None:
                    # Handle coplanar case
                    return Vec._mincircle_3d(P, R[:3], eps)
                return center, (center-R[0]).mag()

        idx = random.randint(0, len(P) - 1)
        p = Vec(P[idx])
        P[idx], P[-1] = P[-1], P[idx]

        center, radius = Vec._mincircle_3d(P[:-1], R, eps)

        if (center-p).mag() <= radius:
            return center, radius

        return Vec._mincircle_3d(P[:-1], R + [p], eps)

    @staticmethod
    def a(a=0):
        """Create a 2d vector from 0 to a given angle"""
        return Vec([math.cos(a*math.pi/180), math.sin(a*math.pi/180)])

    @staticmethod
    def circle_center(p1,p2,p3):
        """Calculate the center of p1 cirlce given three points"""
        if len(p1)==2:
             d = 2 * (p1[0] * (p2[1] - p3[1]) + p2[0] * (p3[1] - p1[1]) + p3[0] * (p1[1] - p2[1]))
             ux = ((p1[0]**2 + p1[1]**2) * (p2[1] - p3[1]) + (p2[0]**2 + p2[1]**2) * (p3[1] - p1[1]) + (p3[0]**2 + p3[1]**2) * (p1[1] - p2[1]))/d
             uy = ((p1[0]**2 + p1[1]**2) * (p3[0] - p2[0]) + (p2[0]**2 + p2[1]**2) * (p1[0] - p3[0]) + (p3[0]**2 + p3[1]**2) * (p2[0] - p1[0]))/d
             return Vec(ux, uy)
        elif len(p1)==3:
             """
             Calculate the center of a circle given three points in 3D space.

             Parameters:
             p1, p2, p3 : tuple or list
                 The three points in 3D space, each represented as (x, y, z)

             Returns:
             center : numpy array
                 The center of the circle as [x, y, z]
             """
             # Calculate vectors
             v1 = p2 - p1
             v2 = p3 - p1

             # Calculate the normal vector of the plane
             normal = v1.cross(v2)

             # Calculate the midpoints
             m1 = (p1 + p2) / 2
             m2 = (p1 + p3) / 2

             # Calculate perpendicular bisectors
             b1 = v1.cross(normal)
             b2 = v2.cross(normal)

             # Solve the linear system
             A = np.array([b1, b2]).T
             b = m2 - m1

             # Calculate the center
             t = np.linalg.solve(A[:2], b[:2])
             center = m1 + Vec(t[0] * b1)

             return center

        raise NotImplementedError("Only 2D and 3D circles are supported")

    def sphere_center(p1,p2,p3,p4):
        """Given four points on a sphere, find the center """
        # Create the matrix for the equations
        M = np.zeros((4, 4))
        d = np.zeros(4)

        M[0] = [2*p1.x, 2*p1.y, 2*p1.z, 1]
        d[0] = p1.magsq()
        M[1] = [2*p2.x, 2*p2.y, 2*p2.z, 1]
        d[1] = p2.magsq()
        M[2] = [2*p3.x, 2*p3.y, 2*p3.z, 1]
        d[2] = p3.magsq()
        M[3] = [2*p4.x, 2*p4.y, 2*p4.z, 1]
        d[3] = p4.magsq()

        # Solve the system of equations
        try:
            center = np.linalg.solve(M, d)
        except np.linalg.LinAlgError:
            return None
        return Vec(center[:-1])  # Return the x, y, z coordinates only


    def copy(self):
        """Return a deep copy of the vector"""
        return Vec(self)

    def __hash__(self):
        return hash(tuple(self.values))

    def __str__(self) -> str: return _form(np.array(self.values))

    def __repr__(self) -> str:
        return "Vec("+",".join([repr(a) for a in self.values])+")"

    def __len__(self) -> int:
        return len(self.values)

    def __getitem__(self, index: Union[int, slice]) -> Union[float, List[float]]:
        if isinstance(index, slice):
            return self.values[index]
        return self.values[index]

    def __setitem__(self, index: int, value: float) -> None:
        self.values[index] = value

    def __iter__(self) -> Iterator[float]:
        return iter(self.values)

    def __eq__(self, other: "Vec"|List) -> bool:
        if type(other) == Vec:
            return self.values == other.values
        elif type(other) == list:
            return self.values == other
        else:
            return NotImplemented

    def __add__(self, other) -> "Vec":
        if isinstance(other, Vec):
            return Vec([a + b for a, b in zip(self.values, other.values)])
        elif type(other)==list and len(other)==len(self):
            return self+Vec(other)
        elif type(other)==int or type(other)==float:
            return Vec([a + other for a in self.values])
        return NotImplemented

    def __radd__(self, other: Union[float, int]) -> "Vec":
        return self + other

    def __sub__(self, other: Union["Vec", float, int]) -> "Vec":
        if isinstance(other, Vec):
            return Vec([a - b for a, b in zip(self.values, other.values)])
        if isinstance(other, list):
            return self-Vec(other)
        return Vec([a - other for a in self.values])

    def __rsub__(self, other: Union[float, int]) -> "Vec":
        if isinstance(other, list):
            return Vec(other) - self
        r=[other - a for a in self.values]
        return Vec(r)

    def __mul__(self, other: Union["Vec", float, int]) -> "Vec":
        """Given two vectors calculate the dot product,
        otherwise multiple each element of the vector with the other value.

        Args:
           other: either a `Vec()` or a scalar

        Returns:
            The dot product of two vectors or the vector with each element multiplied by `other`"""
        if isinstance(other, Vec):
            return self.dot(other)
        return Vec([a * other for a in self.values])

    def __rmul__(self, other) -> "Vec":
        if type(other)==int or type(other)==float:
            return self * other
        elif type(other)==Mtx2d:
            return other.transform_point(self)
        elif type(other)==Mtx3d:
            return other.transform_point(self)
        else:
            return NotImplemented

    def __truediv__(self, other: Union["Vec", float, int]) -> "Vec":
        if isinstance(other, Vec):
            return Vec([a / b for a, b in zip(self.values, other.values)])
        return Vec([a / other for a in self.values])

    def __rtruediv__(self, other: Union[float, int]) -> "Vec":
        return Vec([other / a for a in self.values])

    def __floordiv__(self, other: Union["Vec", float, int]) -> "Vec":
        if isinstance(other, Vec):
            return Vec([a // b for a, b in zip(self.values, other.values)])
        return Vec([a // other for a in self.values])

    def __rfloordiv__(self, other: Union[float, int]) -> "Vec":
        return Vec([other // a for a in self.values])

    def __neg__(self) -> "Vec":
        return Vec([-a for a in self.values])

    def __abs__(self) -> "Vec":
        return Vec([abs(a) for a in self.values])

    def __round__(self, n) -> "Vec":
        return Vec([round(a,n) for a in self.values])

    def dot(self, other: "Vec") -> float:
        """Calculate the dot product of two vectors."""
        return float(sum(a * b for a, b in zip(self.values, other.values)))

    def _cross(self, v2):
        """ cross product of two vectors """

        x = self.values[1] * v2.values[2] - self.values[2] * v2.values[1]
        y = self.values[2] * v2.values[0] - self.values[0] * v2.values[2]
        z = self.values[0] * v2.values[1] - self.values[1] * v2.values[0]
        self.values=[x, y, z]
        return self

    def cross(self, v2: "Vec"):
        if len(self.values)==2:
            return self.values[0] * v2.values[1] - self.values[1] * v2.values[0]
        else:
            s=self.copy()
            s._cross(v2)
            return s

    def _apply(self, m):
        """ apply a transformation matrix """
        v=m.transform_point(self, m)
        self.values=v
        return self

    def _perp(self):
        """ return the vector perpendicular to this one, works only in 2d"""
        if len(self.values)!=2:
            raise NotImplementedError
        self.values=[-self.values[1], self.values[0]]
        return self

    def _perp_plane(self, v2):
        """ given a vector v2 find a vector perpendicular to
            self that is in the same plane as self/v2 """
        n = self.cross( v2)
        nn = n / np.linalg.norm(n)
        v3 = np.cross(self,  nn)
        self.values=v3
        return self

    def angle_rad(self, other: "Vec") -> float:
        """Calculate the angle between two vectors."""
        return math.acos(self.dot(other) / (self.mag() * other.mag()))

    def angle(self, other: "Vec") -> float:
        """Calculate the angle between two vectors in degrees,
        the result is between 0 and 180."""
        return self.angle_rad(other)/math.pi*180

    def angle_left_rad(self, other: "Vec") -> float:
        """Calculate the angle between two vectors in degrees when turning
        from self to the left, the result is between 0 and 2*pi."""
        # Calculate dot product
        dot_product = self.x * other.x + self.y * other.y

        # Calculate magnitudes
        mag1 = math.sqrt(self.x**2 + self.y**2)
        mag2 = math.sqrt(other.x**2 + other.y**2)

        # Calculate cosine of the angle
        cos_angle = dot_product / (mag1 * mag2)

        # Clamp cos_angle to [-1, 1] to avoid domain errors due to floating-point inaccuracies
        cos_angle = max(-1, min(1, cos_angle))

        # Calculate angle in radians
        angle = math.acos(cos_angle)

        # Determine the direction of rotation
        cross_product = self.x * other.y - self.y * other.x
        if cross_product < 0:
            angle= 2 * math.pi - angle

        return angle

    def angle_right_rad(self, other: "Vec") -> float:
        """Calculate the angle between two vectors in degrees when turning
        from self to the left, the result is between 0 and 2*pi."""
        return other.angle_left_rad(self)

    def angle_left(self, other: "Vec") -> float:
        """Calculate the angle between two vectors in degrees when turning
        from self to the left, the result is between 0 and 360."""
        return self.angle_left_rad(other)/math.pi*180

    def angle_right(self, other: "Vec") -> float:
        """Calculate the angle between two vectors in degrees when turning
        from self to the left, the result is between 0 and 2*pi."""
        return other.angle_left(self)


    def mag(self) -> float:
        """Calculate the magnitude of the vector."""
        return sum(a*a for a in self.values) ** 0.5

    def magsq(self) -> float:
        """Calculate the squared magnitude of the vector."""
        return sum(a*a for a in self.values)

    def _norm(self) -> "Vec":
        """Normalize the vector to unit length."""
        mag = self.mag()
        if mag == 0:
            raise ValueError("Cannot normalize a zero vector.")
        self.values=[a / mag for a in self.values]
        return self

    def __setattr__(self, name, v):
        if name=="values":
            super().__setattr__(name, v)
        elif name=="x":
            self.values[0]=v
        elif name=="y":
            self.values[1]=v
        elif name=="z":
            self.values[2]=v
        else:
            raise AttributeError(f"'Vec' object has no settable attribute '{name}'")

    def __getattr__(self, name):
        if name=="x":
            return self.values[0]
        if name=="y":
            return self.values[1]
        if name=="z":
            return self.values[2]
        if name=="dim":
            return len(self.values)
        raise AttributeError(f"'Vec' object has no attribute '{name}'")

    def _rotate(self,angle_deg, axis=None):
        # Convert angle from degrees to radians

        if len(self.values)==2:
            m=Mtx2d().rotate(angle_deg, axis)
        else:
            m=Mtx3d().rotate(angle_deg, axis)
        self._apply(m)
        return self

@expose_function
class Mtx2d:
    eye2=np.eye(2)
    eye3=np.eye(3)
    zerov2=np.zeros(2)
    def __init__(self, init=None, rot=None, x=0, y=0, matrix=None):
        if matrix is not None:
            self.matrix = np.array(matrix)
            return
        if init is not None:
            if type(init) == type(self):
                self.matrix = init.matrix.copy()
            else:
                self.matrix = init.copy()
        else:
            self.matrix = Mtx2d.eye3.copy()  # Initialize with an identity matrix

        if rot is not None:
            self._rotate(rot)
        if x!=0 or y!=0:
            self._translate(x, y)

    def id(self):
        if self.isIdentity():
            return "eye"
        return str(self.matrix[:2])

    def copy(self):
        return Mtx2d(self)

    def _eye(self):
        self.matrix = Mtx2d.eye3
        return self

    def _rotate(self, a, point=None):
        x=0
        y=0
        if point is not None:
            x=point.x
            y=point.y

        angle_rad = np.radians(a)
        cos_val = np.cos(angle_rad)
        sin_val = np.sin(angle_rad)
        rotation_matrix = np.array([
            [cos_val, -sin_val, -x*cos_val + y*sin_val + x],
            [sin_val, cos_val, -x*sin_val - y*cos_val + y],
            [0, 0, 1]
            ])

        self.matrix = np.dot(rotation_matrix, self.matrix)
        return self

    def scaling(self):
        """caclulate new length of d if the matrix is applied, assumes
        that scaling in all three dimensions is the same"""
        a, b = self.matrix[0]
        c, d = self.matrix[1]
        return np.sqrt((a**2 + c**2) * (b**2 + d**2) - (a*b + c*d)**2)

    def _rotation(self):
        """return only the rotation part of the matrix"""
        #self.matrix[:, 3] = 0
        #self.matrix[3, 3] = 1
        #return self
        R = self.matrix[:2, :2]

        # Compute the scale factors
        scale_factors = np.linalg.norm(R, axis=0)

        # Normalize the 3x3 submatrix to extract the pure rotation matrix
        rotation_matrix = R / scale_factors

        # Create a new transformation matrix with the rotation part and zero translation
        rotation_transformation_matrix = Mtx2d.eye3.copy()
        rotation_transformation_matrix[:2, :2] = rotation_matrix

        self.matrix=rotation_transformation_matrix
        return self

    def _translate(self, x=None, y=None):
        if  hasattr(x, "__getitem__") and y is None:
            y=x[1]
            x=x[0]

        if x is None:
            x = 0
        if y is None:
            y = 0

        translation_matrix = np.array([
            [1, 0, x],
            [0, 1, y],
            [0, 0, 1]
            ])
        self.matrix = np.dot(translation_matrix, self.matrix)
        return self

    def _inverse(self):
        self.matrix = np.linalg.inv(self.matrix)
        return self

    def _scale(self, x, y=None, z=None):

        if  hasattr(x, "__getitem__") and y is None and z is None:
            y=x[1]
            x=x[0]

        if x is None:
            x = 1

        if y is None:
            y = x

        scaling_matrix = np.array([
            [x, 0, 0],
            [0, y, 0],
            [0, 0, 1]
            ])
        self.matrix = np.dot(scaling_matrix, self.matrix)
        return self

    def _transpose(self):
        self.matrix = np.transpose(self.matrix)
        return self

    def _chain(self, mtx):
        self.matrix = np.dot(mtx.matrix, self.matrix)
        return self

    def _prechain(self, mtx):
        self.matrix = np.dot(self.matrix, mtx.matrix)
        return self

    def __mul__(self, other):
        if type(other) == int or type(other) == float:
            return self.scaling(other)
        if type(other) == Mtx2d:
            return self.chain(other)
        elif type(other)==list:
            return self.transform_point(other)
        else:
            return NotImplemented
            #return self.transform_point(other)

    def _noise(self,x=0.01,y=0.01):
        dx=0 if x==0 else random.uniform(-x*2, -x) if random.choice([True, False]) else random.uniform(x,x*2)
        dy=0 if y==0 else random.uniform(-y*2, -y) if random.choice([True, False]) else random.uniform(y,y*2)
        return self._translate(dx,dy)

    def _mirror_x(self):
        mirror_x_matrix = np.array([[1, 0, 0],
                                    [0, -1, 0],
                                    [0, 0, 1]])
        self.matrix = np.dot(mirror_x_matrix, self.matrix)
        return self

    def _mirror_y(self):
        mirror_y_matrix = np.array([[-1, 0, 0],
                                    [0, 1, 0],
                                    [0, 0, 1]])
        self.matrix = np.dot(mirror_y_matrix, self.matrix)
        return self



    def isIdentity(self):
        return np.allclose(self.matrix, Mtx2d.eye4)

    def rotate_point(self, x, y=None):
        """Apply only rotation to a vector"""
        self.rotation().transform_point(x, y)

    def transform_point(self, x, y=None):
        """apply transformation to a vector"""
        if hasattr(x, "__getitem__"):
            y=x[1]
            x=x[0]

        point = np.array([x, y, 1])

        #homogeneous_point = np.append(point, 1)
        tp = np.dot(self.matrix,point)
        return Vec(tp[0]/tp[2],
                   tp[1]/tp[2])

    def get_matrix(self):
        return self.matrix

    def __repr__(self):
        return to_python(self)

    def __str__(self):
        if np.allclose(self.matrix,Mtx2d.eye3.copy()):
            return "eye"
        elif np.allclose(self.matrix[:2,-1],Mtx2d.zerov2):
            return "r" + _form(self.matrix[:2,:2])
        elif np.allclose(self.matrix[:2,:2],Mtx2d.eye2):
            return "t" + _form(self.matrix[:2,2])
        else:
            return "r" + _form(self.matrix[:2,:2])+"_t"+_form(self.matrix[:2,2])

    def __eq__(self, other):
        if type(other) == Mtx2d:
            return np.allclose(self.matrix, other.matrix)
        else:
            return NotImplemented

    def __ne__(self, other):
        return not self.__eq__(other)

@expose_function
class Mtx3d:
    eye3=np.eye(3)
    eye4=np.eye(4)
    zerov3=np.zeros(3)
    def __init__(self, init=None,
                 x=None, y=None, z=None,
                 orig=None,
                 matrix=None,
                 ):
        """ if init is not set and at least two if x,y and z
        those are used to create the initial rotational part of the matrix
        (this creates a matrix that converts a point in the x/y/z space
        to the "real world" (i.e. x=1/0/0, y=0/1/0 and z=0/0/1.
        If none of the above is true the identifiy matrix is used to start.
        if orig is set the matrix is translated by orig"""
        if matrix is not None:
            self.matrix = matrix.copy()
            return

        n = (1 if x is not None else 0) 
        n += (1 if y is not None else 0) 
        n += (1 if z is not None else 0) 

        if init is not None:
            if n>0 or orig is not None:
                raise ValueError("x, y, z and orig not allowed when init is set")
            if type(init)==dict:
                self.matrix = np.array(init["matrix"])
            elif type(init) == type(self):
                self.matrix = init.matrix.copy()
            else:
                self.matrix = init.copy()
        elif n==1:
            raise ValueError("at least two of x, y, z must be set")
        elif n==2 or n==3:
            if x is None:
                x=y.cross(z)
            if y is None:
                y=z.cross(x)
            if z is None:
                z=x.cross(y)
            o=orig
            if o is None:
                o=[0,0,0]
            self.matrix = np.array([
                    [x[0], y[0], z[0], o[0]],
                    [x[1], y[1], z[1], o[1]],
                    [x[2], y[2], z[2], o[2]],
                    [0, 0, 0, 1]
                    ])
        else:
            self.matrix = Mtx3d.eye4.copy()

    def __getattr__(self, name):
        if name=="x":
            return self.xvec()
        if name=="y":
            return self.yvec()
        if name=="z":
            return self.zvec()
        if name=="o":
            return self.orig()
        raise AttributeError(f"'Mtx3d' object has no attribute '{name}'")

    def axis_rotations(self):
        """return the angles to rotate around x, y and z to achieve
        the rotation given in this matrix"""

        r11=self.matrix[0][0]
        r12=self.matrix[0][1]
        r21=self.matrix[1][0]
        r22=self.matrix[1][1]
        r31=self.matrix[2][0]
        r32=self.matrix[2][1]
        r33=self.matrix[2][2]
        py = math.asin(-r31)           # Pitch (rotation around Y)

        if abs(r31) < 1:
             px = math.atan2(r32, r33)    # Roll (rotation around X)
             pz = math.atan2(r21, r11)    # Yaw (rotation around Z)
        else:
             # Gimbal lock case
             px = 0
             pz = math.atan2(-r12, r22)

        return [px/math.pi*180, py/math.pi*180, pz/math.pi*180]

    def id(self):
        if self.isIdentity():
            return "eye"
        return str(self.matrix[:3])

    def copy(self):
        return Mtx3d(self)

    def _eye(self):
        self.matrix = Mtx3d.eye4
        return self

    def _rotate_x(self, a):
        angle_rad = np.radians(a)
        cos_val = np.cos(angle_rad)
        sin_val = np.sin(angle_rad)
        rotation_matrix = np.array([
            [1, 0, 0, 0],
            [0, cos_val, -sin_val, 0],
            [0, sin_val, cos_val, 0],
            [0, 0, 0, 1]
            ])

        self.matrix = np.dot(rotation_matrix, self.matrix)
        return self

    def _rotate_y(self, a):
        angle_rad = np.radians(a)
        cos_val = np.cos(angle_rad)
        sin_val = np.sin(angle_rad)
        rotation_matrix = np.array([
            [cos_val, 0, sin_val, 0],
            [0, 1, 0, 0],
            [-sin_val, 0, cos_val, 0],
            [0, 0, 0, 1]
            ])
        self.matrix = np.dot(rotation_matrix, self.matrix)
        return self

    def _rotate_z(self, a):
        angle_rad = np.radians(a)
        cos_val = np.cos(angle_rad)
        sin_val = np.sin(angle_rad)
        rotation_matrix = np.array([
            [cos_val, -sin_val, 0, 0],
            [sin_val, cos_val, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1]
            ])
        self.matrix = np.dot(rotation_matrix, self.matrix)
        return self


    def _rotate(self, a, axis=None):
        """rotate around the axis using the given angle """
        if type(axis) == list:
            axis=Vec(*axis)
        if axis is None:
            axis=Line(Vec(0,0,0),Vec(0,0,1))
        if type(axis) == Vec:
            axis=Line(Vec(0,0,0),axis)
        # Normalize the direction vector
        v = axis.vec.norm()

        # Extracting vector components
        x=v.x
        y=v.y
        z=v.z

        # Computing sin and cos of the angle
        c = np.cos(a*np.pi/180)
        s = np.sin(a*np.pi/180)

        # Building the rotation matrix
        rotation = np.array([
            [x*x*(1-c)+c,    x*y*(1-c)-z*s,  x*z*(1-c)+y*s,  0],
            [y*x*(1-c)+z*s,  y*y*(1-c)+c,    y*z*(1-c)-x*s,  0],
            [z*x*(1-c)-y*s,  z*y*(1-c)+x*s,  z*z*(1-c)+c,    0],
            [0,              0,              0,              1]
        ])

        # Translate to rotation point, rotate, then translate back
        translation = np.eye(4)
        translation[:3, 3] = axis.point
        inv_translation = np.eye(4)
        inv_translation[:3, 3] = -np.array(axis.point)

        rm = translation @ rotation @ inv_translation
        self.matrix = np.dot(rm, self.matrix)
        return self

    def _rotate_around(self,v1,v2,v3):
        """rotate around v1 so that v3 is in the plane v1/v2, uses
        the solution so that the rotated v3 is pointing into the same
        direction as v2"""
            # Normalize vectors
        v1 = v1.norm()
        v2 = v2.norm()
        v3 = v3.norm()

        # Calculate v3 projection
        v3_proj = (v3 - v3.dot(v1) * v1)
        v3_proj_mag = v3_proj.mag()

        # Calculate rotation angle
        cos_theta = v3_proj.dot(v2) / v3_proj_mag
        sin_theta = v1.cross(v3).dot(v2)/v3_proj_mag
        theta = np.arctan2(sin_theta, cos_theta)

        # Construct skew-symmetric matrix K
        K = np.array([
            [0, -v1[2], v1[1]],
            [v1[2], 0, -v1[0]],
            [-v1[1], v1[0], 0]
        ])

        # Calculate rotation matrix
        R = np.eye(3) + np.sin(theta) * K + (1 - np.cos(theta)) * np.dot(K, K)

        # Check if we need to use the opposite rotation
        rotated_v3 = np.dot(R, v3)
        if np.dot(rotated_v3, v2) < 0:
            R = np.eye(3) - np.sin(theta) * K + (1 - np.cos(theta)) * np.dot(K, K)

        m=Mtx3d.eye4.copy()
        m[:3, :3] = R  
        self.matrix = np.dot(m, self.matrix)
        return self


    def _rotate_v1v2(self, v1, v2):
        """Rotate so that v1 points in the direction of v2"""
        v1 = v1 / np.linalg.norm(v1)
        v2 = v2 / np.linalg.norm(v2)

        # Calculate the axis of rotation
        k = np.cross(v1, v2)
        k_norm = np.linalg.norm(k)

        # Check for parallel and anti-parallel cases
        if k_norm < 1e-10:
            if np.dot(v1, v2) > 0:
                # Parallel vectors (no rotation)
                R = np.identity(3)
            else:
                # Anti-parallel vectors (180-degree rotation)
                perpendicular_vector = np.array([1, 0, 0]) if abs(v1[0]) < 0.9 else np.array([0, 1, 0])
                k = np.cross(v1, perpendicular_vector)
                k = k / np.linalg.norm(k)
                kx, ky, kz = k
                K = np.array([
                    [0, -kz, ky],
                    [kz, 0, -kx],
                    [-ky, kx, 0]
                ])
                R = np.identity(3) + 2 * K @ K
        else:
            k = k / k_norm

            # Calculate the angle of rotation
            theta = np.arccos(np.clip(np.dot(v1, v2), -1.0, 1.0))

            # Construct the skew-symmetric cross-product matrix K
            kx, ky, kz = k
            K = np.array([
                [0, -kz, ky],
                [kz, 0, -kx],
                [-ky, kx, 0]
            ])

            # Compute the rotation matrix using the formula
            I = np.identity(3)
            R = I + np.sin(theta) * K + (1 - np.cos(theta)) * (K @ K)

        # Convert to a 4x4 transformation matrix
        T = np.identity(4)
        T[:3, :3] = R

        self.matrix = np.dot(T, self.matrix)
        return self

    def xvec(self):
        return Vec(self.matrix[0][0], self.matrix[1][0], self.matrix[2][0])
    def yvec(self):
        return Vec(self.matrix[0][1], self.matrix[1][1], self.matrix[2][1])
    def zvec(self):
        return Vec(self.matrix[0][2], self.matrix[1][2], self.matrix[2][2])
    def orig(self):
        return Vec(self.matrix[0][3], self.matrix[1][3], self.matrix[2][3])


    def _rotate_to(self, x=None, y=None, z=None):
        """Rotate the coordinate system given by the
        first three columns of the matrix so that x, y and z 
        point to the new direction,
        origin is not changed"""
        if x is not None:
            self._rotate_v1v2(self.xvec(), x)
        if y is not None:
            self._rotate_v1v2(self.yvec(), y)
        if z is not None:
            self._rotate_v1v2(self.zvec(), z)

        return self

    def _move_to(self, orig):
        """replaces the forth colum with orig"""
        self.matrix[:3, 3] = orig
        return self

    def scaling(self, d=1):
        """
        caclulate new length of d if the matrix is applied, assumes
        that scaling in all three dimensions is the same
        """
        return d*np.power(np.linalg.det(np.dot(self.matrix.T, self.matrix)), 1/6)

    def _rotation(self):
        """return only the rotation part of the matrix"""
        #self.matrix[:, 3] = 0
        #self.matrix[3, 3] = 1
        #return self
        R = self.matrix[:3, :3]

        # Compute the scale factors
        scale_factors = np.linalg.norm(R, axis=0)

        # Normalize the 3x3 submatrix to extract the pure rotation matrix
        rotation_matrix = R / scale_factors

        # Create a new transformation matrix with the rotation part and zero translation
        rotation_transformation_matrix = Mtx3d.eye4.copy()
        rotation_transformation_matrix[:3, :3] = rotation_matrix

        self.matrix=rotation_transformation_matrix
        return self

    def _translate_to(self, orig, target, axis="xyz"):
        """Move from orig to target, but only the axis mentions"""
        t=target-orig
        if "x" not in axis:
            t[0]=0
        if "y" not in axis:
            t[1]=0
        if "z" not in axis:
            t[2]=0
        return self._translate(t)

    def _translate(self, x=None, y=None, z=None):
        """Move by the given vector"""
        if  hasattr(x, "__getitem__") and y is None and z is None:
            y=x[1]
            z=x[2]
            x=x[0]

        if x is None:
            x = 0
        if y is None:
            y = 0
        if z is None:
            z = 0

        translation_matrix = np.array([
            [1, 0, 0, x],
            [0, 1, 0, y],
            [0, 0, 1, z],
            [0, 0, 0, 1]
            ])
        self.matrix = np.dot(translation_matrix, self.matrix)
        return self

    def _inverse(self):
        self.matrix = np.linalg.inv(self.matrix)
        return self

    def _scale(self, x, y=None, z=None):

        if  hasattr(x, "__getitem__") and y is None and z is None:
            y=x[1]
            z=x[2]
            x=x[0]

        if x is None:
            x = 1

        if y is None:
            y = x
        if z is None:
            z = x

        scaling_matrix = np.array([
            [x, 0, 0, 0],
            [0, y, 0, 0],
            [0, 0, z, 0],
            [0, 0, 0, 1]
            ])
        self.matrix = np.dot(scaling_matrix, self.matrix)
        return self

    def _transpose(self):
        self.matrix = np.transpose(self.matrix)
        return self

    def _chain(self, mtx):
        self.matrix = np.dot(mtx.matrix, self.matrix)
        return self

    def _prechain(self, mtx):
        self.matrix = np.dot(self.matrix, mtx.matrix)
        return self

    def __mul__(self, other):
        if type(other) == int or type(other) == float:
            return self.scaling(other)
        if type(other) == Mtx3d:
            return self.chain(other)
        elif type(other)==list:
            return self.transform_point(other)
        else:
            return NotImplemented
            #return self.transform_point(other)

    def _noise(self,x=0.01,y=0.01,z=0.01):
        dx=0 if x==0 else random.uniform(-x*2, -x) if random.choice([True, False]) else random.uniform(x,x*2)
        dy=0 if y==0 else random.uniform(-y*2, -y) if random.choice([True, False]) else random.uniform(y,y*2)
        dz=0 if z==0 else random.uniform(-z*2, -z) if random.choice([True, False]) else random.uniform(z,z*2)
        return self._translate(dx,dy,dz)

    def _mirror_x(self):
        mirror_x_matrix = np.array([[1, 0, 0, 0],
                                    [0, -1, 0, 0],
                                    [0, 0, -1, 0],
                                    [0, 0, 0, 1]])
        self.matrix = np.dot(mirror_x_matrix, self.matrix)
        return self

    def _mirror_y(self):
        mirror_y_matrix = np.array([[-1, 0, 0, 0],
                                    [0, 1, 0, 0],
                                    [0, 0, -1, 0],
                                    [0, 0, 0, 1]])
        self.matrix = np.dot(mirror_y_matrix, self.matrix)
        return self

    def _mirror_z(self):
        mirror_z_matrix = np.array([[-1, 0, 0, 0],
                                    [0, -1, 0, 0],
                                    [0, 0, 1, 0],
                                    [0, 0, 0, 1]])
        self.matrix = np.dot(mirror_z_matrix, self.matrix)
        return self

    def _mirror_plane(self, point, normal):
        # Ensure the normal vector is a unit vector
        normal = normal / np.linalg.norm(normal)

        # Construct the mirror plane transformation matrix
        a, b, c = normal
        d = -np.dot(point, normal)
        mirror_plane_matrix = np.array([[1 - 2*a*a,   -2*a*b,   -2*a*c,  -2*a*d],
                                        [  -2*a*b, 1 - 2*b*b,   -2*b*c,  -2*b*d],
                                        [  -2*a*c,   -2*b*c, 1 - 2*c*c,  -2*c*d],
                                        [       0,        0,        0,        1]])
        self.matrix = np.dot(mirror_plane_matrix, self.matrix)
        return self

    def isIdentity(self):
        return np.allclose(self.matrix, Mtx3d.eye4)

    def rotate_point(self, x, y=None, z=None):
        """Apply only rotation to a vector"""
        self.rotation().transform_point(x, y, z)

    def transform_point(self, x, y=None, z=None):
        """apply transformation to a vector"""
        if hasattr(x, "__getitem__"):
            y=x[1]
            z=x[2]
            x=x[0]

        point = np.array([x, y, z, 1])

        #homogeneous_point = np.append(point, 1)
        tp = np.dot(self.matrix,point)
        return Vec(tp[0]/tp[3],
                   tp[1]/tp[3],
                   tp[2]/tp[3])

    def get_matrix(self):
        return self.matrix

    def __repr__(self):
        return to_python(self)

    def __str__(self):
        if np.allclose(self.matrix,Mtx3d.eye4.copy()):
            return "eye"
        elif np.allclose(self.matrix[:3,-1],Mtx3d.zerov3):
            return "r" + _form(self.matrix[:3,:3])
        elif np.allclose(self.matrix[:3,:3],Mtx3d.eye3):
            return "t" + _form(self.matrix[:3,3])
        else:
            return "r" + _form(self.matrix[:3,:3])+"_t"+_form(self.matrix[:3,3])

    def __eq__(self, other):
        if type(other) == Mtx3d:
            return np.allclose(self.matrix, other.matrix)
        else:
            return NotImplemented

    def __ne__(self, other):
        return not self.__eq__(other)


_rezeros=re.compile(r'(?:()\.0*(?![0-9]))|(?:(\.[1-9]\d*?)0+\b)')
def _form(m):
    r=np.array2string(m, formatter={'float_kind': lambda x: "%.2f" % x}).replace('\n ', '')
    res=_rezeros.sub(r'\1\2',r)
    return res

def _intersect_circle_line(circle, line):
        """ return zero, one or two points where the circle and line
        intersect"""
        # Vector from circle center to line start point
        d = line.point - circle.center

        # Coefficients for quadratic equation
        a = line.vec.dot(line.vec)
        b = 2 * d.dot(line.vec)
        c = d.dot(d) - circle.radius**2

        # Calculate discriminant
        discriminant = b**2 - 4*a*c

        if discriminant < 0:
            # No intersection
            return []
        elif discriminant == 0:
            # One intersection (tangent)
            t = -b / (2*a)
            return [line.point + t * line.vec]
        else:
            # Two intersections
            t1 = (-b + math.sqrt(discriminant)) / (2*a)
            t2 = (-b - math.sqrt(discriminant)) / (2*a)
            p1 = Vec(line.point + t1 * line.vec)
            p2 = Vec(line.point + t2 * line.vec)
            if t1<t2:
                return [p1, p2]
            else:
                return [p2, p1]

def _intersect_circle_circle(c1,c2):
    # Calculate the distance between the centers
    x0=c1.center.x
    y0=c1.center.y
    r0=c1.radius
    x1=c2.center.x
    y1=c2.center.y
    r1=c2.radius

    d = math.sqrt((x1 - x0)**2 + (y1 - y0)**2)

    # Check if the circles are separate, coincident, or one inside the other
    if d > r0 + r1:
        return []  # Circles are separate
    if d < abs(r0 - r1):
        return []  # One circle is inside the other
    if d == 0 and r0 == r1:
        return []  # Circles are coincident

    # Calculate the intersection points
    a = (r0**2 - r1**2 + d**2) / (2 * d)
    h = math.sqrt(r0**2 - a**2)

    x2 = x0 + a * (x1 - x0) / d
    y2 = y0 + a * (y1 - y0) / d

    # Calculate the two intersection points
    x3 = x2 + h * (y1 - y0) / d
    y3 = y2 - h * (x1 - x0) / d

    x4 = x2 - h * (y1 - y0) / d
    y4 = y2 + h * (x1 - x0) / d

    # Handle the case of tangent circles
    if d == r0 + r1 or d == abs(r0 - r1):
        return [Vec(x2, y2)]

    return [Vec(x3, y3), Vec(x4, y4)]

def _intersect_line_line(line, other_line):
    x1, y1 = line.point
    a1, b1 = line.vec
    x2, y2 = other_line.point
    a2, b2 = other_line.vec

    denominator = a1*b2 - b1*a2

    if math.fabs(denominator) <1e-6:
        return []  # Lines are parallel

    t = ((x2-x1)*b2 - (y2-y1)*a2) / denominator

    x = x1 + t*a1
    y = y1 + t*b1

    return [Vec(x,y)]

def _intersect_plane_line(plane, line):
     # Calculate the denominator
     denominator = plane.norm.dot(line.vec)

     # Check if the line is parallel to the plane
     if abs(denominator) < 1e-6:
         return []  # Line is parallel to the plane, no intersection

     # Calculate the vector from the plane point to the line point
     v = line.point - plane.point

     # Calculate the scalar parameter s
     s = -plane.norm.dot(v) / denominator

     # Calculate the intersection point
     intersection = line.point + s * line.vec

     return [intersection]

def _intersect_plane_plane(plane1, plane2):
    # Normalize the plane normal vectors
    n1 = plane1.norm
    n2 = plane2.norm

    # Calculate the direction vector of the intersection line
    line_direction = n1.cross(n2)

    # Check if the planes are parallel
    if line_direction.mag() < 1e-6:
        return []  # Planes are parallel, no intersection line

    # Normalize the line direction vector
    line_direction = line_direction.norm()

    # Calculate a point on the intersection line
    # We'll use the formula: p = p1 + t * (p2 - p1), where t is calculated
    # to ensure the point lies on both planes

    # Vector between the two plane points
    v = plane2.point - plane1.point

    # Calculate t
    t = (n1.dot(v)) / (n1.dot(n2))

    # Calculate a point on the intersection line
    line_point = plane1_point + t * n2

    return [Line(line_point, line_direction)]


def intersect(o1,o2):
    """return an array of solution of the intersection between o1 and o2"""
    if type(o1)==Circle:
        if type(o2)==Circle:
            return _intersect_circle_circle(o1,o2)
        elif type(o2)==Line:
            return _intersect_circle_line(o1,o2)
        elif type(o2)==LineSegment:
            r=_intersect_circle_line(o1,o2.line())
            r=[p for p in r if o2.contains(p)]
            return r
    elif type(o1)==Line:
        if type(o2)==Circle:
            return _intersect_circle_line(o2,o1)
        elif type(o2)==Line:
            return _intersect_line_line(o1,o2)
        elif type(o2)==LineSegment:
            r=_intersect_line_line(o1,o2.line())
            r=[p for p in r if o2.contains(p)]
            return r
        elif type(o2)==Plane:
            return _intersect_plane_line(o2,o1)
    elif type(o1)==Plane:
        if type(o2)==Line:
            return _intersect_plane_line(o1,o2)
        elif type(o2)==LineSegment:
            r=_intersect_plane_line(o1,o2.line())
            r=[p for p in r if o2.contains(p)]
            return r
        elif type(o2)==Plane:
            return _intersect_plane_plane(o1,o2)

    elif type(o1)==LineSegment:
        if type(o2)==LineSegment:
            r=_intersect_line_line(o1.line(),o2.line())
            r=[p for p in r if o1.contains(p) and o2.contains(p)]
            return r
        return intersect(o2,o1)

    raise ValueError("intersection can not be calculated between " + str(type(o1)) + " and " + str(type(o2)))

def _closest_points_on_lines(line1, line2):
    # Calculate direction vectors
    v1 = line1.vec
    v2 = line2.vec

    # Calculate the point difference
    w0 = line1.point - line2.point

    # Calculate dot products
    a = v1.dot( v1)
    b = v1.dot( v2)
    c = v2.dot( v2)
    d = v1.dot( w0)
    e = v2.dot( w0)

    # Calculate parameters
    denom = a * c - b * b
    if denom < 1e-6:  # Lines are nearly parallel
        t1 = 0
        t2 = (b > c) * d / b if b > c else e / c
    else:
        t1 = (b * e - c * d) / denom
        t2 = (a * e - b * d) / denom

    # Calculate closest points
    closest_point1 = line1.point + t1 * v1
    closest_point2 = line2.point + t2 * v2

    return closest_point1, closest_point2


class Circle:
    def __init__(self, center, radius=1):
        if type(center)==dict:
            self.radius=center["radius"]
            self.center=Vec(center["center"])
        else:
            self.center = Vec(center)
            self.radius = radius

    @staticmethod
    def pr(pt1, r=1):
        return Circle(pt1, r)

    @staticmethod
    def ppp(p1, p2, p3):
        x1=p1.x
        y1=p1.y
        x2=p2.x
        y2=p2.y
        x3=p3.x
        y3=p3.y

        if x2 - x1 != 0:
            m1 = (y2 - y1) / (x2 - x1)
        else:
            m1 = math.inf
        if x3 - x2 != 0:
            m2 = (y3 - y2) / (x3 - x2)
        else:
            m2 = math.inf

        # Calculate midpoints
        mx1, my1 = (x1 + x2) / 2, (y1 + y2) / 2
        mx2, my2 = (x2 + x3) / 2, (y2 + y3) / 2

        # Calculate center
        if m1 != math.inf and m2 != math.inf:
            cx = (m1 * mx1 - m2 * mx2 + my2 - my1) / (m1 - m2)
            cy = -1/m1 * (cx - mx1) + my1
        elif m1 == math.inf:
            cx = mx1
            cy = m2 * (cx - mx2) + my2
        else:
            cx = mx2
            cy = m1 * (cx - mx1) + my1

        # Calculate radius
        radius = math.sqrt((cx - x1)**2 + (cy - y1)**2)

        return Circle(Vec(cx,cy), radius)

    # intersection for 2d only
    def intersect(self, o1):
        return intersect(self, o1)

    def point(self,angle):
        angle=angle*math.pi/180
        return Vec(self.center+self.radius*(Vec(math.cos(angle),math.sin(angle))))

    def __str__(self):
        return "C(@"+str(self.center)+", r="+str(self.radius)+")"

    def __repr__(self):
        return to_python(self)

    def __eq__(self, other):
        if type(other) == Circle:
            return np.allclose(self.center, other.center) and np.allclose(self.radius, other.radius)
        else:
            return NotImplemented

    def __ne__(self, other):
        return not self.__eq__(other)


# defined by point and vector, 2d or 3d line
class Line:
    def __init__(self, point, vec):
        self.point = point
        self.vec = vec

    @staticmethod
    def pv(pt, vec):
        return Line(pt, vec)

    @staticmethod
    def pp(pt1, pt2):
        return Line(Vec(pt1), Vec(pt2)-Vec(pt1))

    def __getattr__(self, name):
        #        if name=="a":
        #    return self.vec.y/self.vec.x
        #if name=="b":
        #    return self.pt.y-self.vec.y/self.vec.x*self.pt.x
        #if name=="c":
        #    return self.norm.z
        #if name=="d":
        #    return -(self.norm.x * self.point.x + self.norm.y * self.point.y + self.norm.z * self.point.z)
        #if name=="dim":
        #    return self.vec.dim
        raise AttributeError(f"'Line' object has no attribute '{name}'")

    # intersection for 2d lines only
    def intersect(self, o1):
        return intersect(self, o1)

    def closest(self, other):
        """Return two points, one on self and one on other
        that are closest to each other, only works for 3d"""
        if len(self.vec)==2:
            raise ValueError("Line.closest only works for 3d")

        return _closest_points_on_lines(self, other)

    def distance(self, pt):
        """calculate the distance of a pt from the line,
        the distance will always be positive"""
        return (self.project(pt) - pt).mag()

    def project(self, pt):
        """calculate point on line closest to pt"""
            # Normalize the line vector
        lv = self.vec.norm()

        # Vector from line_point to p
        v = pt - self.point

        # Project v onto the line vector
        t = v.dot(lv)

        # Calculate the closest point
        proj = self.point + t * lv

        return proj

    def copy(self):
        return Line(self.point.copy(), self.vec.copy())

    def x(self,y):
        if self.vec.y==0:
            return none
        return self.point.x + self.vec.x * (y - self.point.y) / self.vec.y

    def y(self,x):
        if self.vec.x==0:
            return none
        return self.point.y + self.vec.y * (x - self.point.x) / self.vec.x

    def __str__(self):
        return "L(@"+str(self.point)+", "+str(self.vec)+")"

    def __repr__(self):
        return to_python(self)

    def __eq__(self, other):
        if type(other) == Line:
            return np.allclose(self.point, other.point) and np.allclose(self.vec, other.vec)
        else:
            return NotImplemented

    def __ne__(self, other):
        return not self.__eq__(other)

    def __rmul__(self, m):
        if self.vec.dim==2 and type(m)==Mtx2d:
            return Line(m*self.point, m.rotation()*self.vec)
        if self.vec.dim==3 and type(m)==Mtx3d:
            return Line(m*self.point, m.rotation()*self.vec)
        return NotImplemented

class LineSegment:
    def __init__(self,point1,point2):
        """Define a line segment with a  start and end point"""
        self.point1=point1
        self.point2=point2

    def __eq__(self, other):
        if type(other) == Line:
            return np.allclose(self.point, other.point) and np.allclose(self.vec, other.vec)
        else:
            return NotImplemented

    def __ne__(self, other):
        return not self.__eq__(other)

    def line(self):
        return Line.pp(self.point1, self.point2)

    def mag(self):
        return (self.point2 - self.point1).mag()

    # intersection for 2d lines only
    def intersect(self, o1):
        return intersect(self, o1)

    def project(self, pt):
        """calculate point on line closest to pt, None if outside the segment"""
        proj=self.line().project(pt)
        m=self.mag()
        if (proj-self.point1).mag()>l or (proj-self.point2).mag()>l:
            return None

        return proj

    def contains(self, pt, maxerror=0.0001):
        """true if pt is on the segment (or almost on the segnmet)"""
        return abs(self.mag()-(self.point1-pt).mag()-(self.point2-pt).mag())<maxerror

    def __str__(self):
        return "LS(@"+str(self.point1)+", "+str(self.point2)+")"

    def __repr__(self):
        return to_python(self)


# defined as a point and a perpendicular vector (with direction!), 3d only
@expose_function
class Plane:
    def __init__(self, point, norm=None):
        if type(point)==Plane:
            self.point = point.point
            self.norm = point.norm
        else:
            self.point = Vec(point)
            self.norm = Vec(norm).norm()

    @staticmethod
    def pn(pt, n):
        return Plane(pt,n)

    @staticmethod
    def ppp(pt1, pt2, pt3):
        v1 = pt2 - pt1
        v2 = pt3 - pt1
        normal = v1.cross(v2)
        return Plane(pt1, normal)

    @staticmethod
    def pvv(pt, v1, v2):
        normal = np.cross(v1, v2)
        return Plane(pt, normal)

    @staticmethod
    def abcd(a, b, c, d):
        """create plane given by ax+by+cz+d=0"""
        norm = Vec(a,b,c)
        p=Vec(0,0,-d/c)
        return Plane(p, norm)

    def intersect(self, o1):
        return intersect(self, o1)

    def copy(self):
        return Plane(self)

    def _translate(self, v):
        """V can either be a vector, or a single value, in that case
        it is taken as the distance in direction of the vector"""
        if type(v) == Vec:
            self.point += v
        else:
            self.point += self.norm * v

        return self

    def __getattr__(self, name):
        if name=="a":
            return self.norm.x
        if name=="b":
            return self.norm.y
        if name=="c":
            return self.norm.z
        if name=="d":
            return -(self.norm.x * self.point.x + self.norm.y * self.point.y + self.norm.z * self.point.z)
        raise AttributeError(f"'Plane' object has no attribute '{name}'")

    def __str__(self):
        return "P(@"+str(self.point)+", "+str(self.norm)+")"

    def __repr__(self):
        return to_python(self)

    def distance(self, pt):
        """distance of a point from the plane, distance can be negative
        if the point is "under" the plane"""
        return float((pt.x*self.a+pt.y*self.b+pt.z*self.c+self.d)/self.norm.mag())

    def project(self, pt):
        d = self.distance(pt)
        return pt - d*self.norm

    def __eq__(self, other):
        if type(other) == Plane:
            return np.allclose(self.point, other.point) and np.allclose(self.norm, other.norm)
        else:
            return NotImplemented

    def __ne__(self, other):
        return not self.__eq__(other)

    def __add__(self, m):
        return Plane(self.point+self.norm*m, self.norm)

    def __radd__(self, m):
        return Plane(self.point+self.norm*m, self.norm)

    def __sub__(self, m):
        return self.__add__(-m)

    def __rmul__(self, m):
        if type(m) == Mtx3d:
            return Plane(m*self.point, m.rotation()*self.norm)
        return NotImplemented

