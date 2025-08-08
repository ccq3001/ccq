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

import json
from scipy.spatial import ConvexHull, Delaunay
from OCP.gp import gp_Pnt
from cadquery.occ_impl.shapes import Shape, Face, Edge, Wire, Compound, Vertex, edgesToWires
from cadquery.occ_impl.geom import Vector, VectorLike, BoundBox, Plane, Location, Matrix
import numpy as np
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace
import cadquery as cq
from .geom import Vec, Line, Mtx3d
from .path import Path, Path3d
from .shape3d import Render, CCP_Object

def create_face_from_triangle(p1, p2, p3):
    """
    Create a face from three points forming a triangle.
    :param p1, p2, p3: Tuples representing the 3D coordinates of the triangle vertices.
    :return: A TopoDS_Face object representing the triangular face.

    # Example usage
    p1 = (0, 0, 0)
    p2 = (10, 0, 0)
    p3 = (0, 10, 0)
    triangle_face = create_face_from_triangle(p1, p2, p3)
    """
    # Create a polygon wire from the points
    polygon = BRepBuilderAPI_MakePolygon()
    polygon.Add(gp_Pnt(*p1))
    polygon.Add(gp_Pnt(*p2))
    polygon.Add(gp_Pnt(*p3))
    polygon.Close()  # Close the polygon to make it a loop

    # Create a face from the wire
    wire = polygon.Wire()
    face_builder = BRepBuilderAPI_MakeFace(wire, True)  # True to make a planar face
    return face_builder.Face()

from collections import defaultdict

def find_non_manifold_edges(faces):
    edge_count = defaultdict(int)
    edge_count_nonsort = defaultdict(int)
    for face in faces:
        for i in range(len(face)):
            edge = tuple(sorted([face[i], face[(i+1) % len(face)]]))
            edge_count[edge] += 1
            edge = tuple([face[i], face[(i+1) % len(face)]])
            edge_count_nonsort[edge] += 1

    non_manifold_edges = [edge for edge, count in edge_count.items() if count != 2]
    non_order = [edge for edge, count in edge_count_nonsort.items() if count != 1]
    return ( non_manifold_edges, non_order )

def find_degenerate_faces(points, faces, area_threshold=1e-10):
    degenerate_faces = []
    for i, face in enumerate(faces):
        if len(set(face)) < 3:
            degenerate_faces.append(i)
            continue

        a, b, c = [points[j] for j in face[:3]]
        area = 0.5 * np.linalg.norm(np.cross(b-a, c-a))
        if area < area_threshold:
            degenerate_faces.append(i)

    return degenerate_faces

def check_face_normals(points, faces):
    inconsistent_normals = []
    for i, face in enumerate(faces):
        a, b, c = [points[j] for j in face[:3]]
        normal = np.cross(b-a, c-a)
        if normal[2] < 0:  # Assuming Z should be positive; adjust if needed
            inconsistent_normals.append(i)

    return inconsistent_normals

def find_self_intersections(points, faces, epsilon=1e-6):
    # This is a simplified check and may not catch all intersections
    intersecting_faces = []
    for i, face1 in enumerate(faces):
        for j, face2 in enumerate(faces[i+1:], start=i+1):
            if set(face1) & set(face2):
                continue  # Skip adjacent faces

            tri1 = [points[k] for k in face1[:3]]
            tri2 = [points[k] for k in face2[:3]]

            if triangles_intersect(tri1, tri2, epsilon):
                intersecting_faces.append((i, j))

    return intersecting_faces

def triangles_intersect(tri1, tri2, epsilon):
    # Simplified intersection test
    # This could be improved for more accurate results
    for p in tri1:
        if point_in_triangle(p, tri2, epsilon):
            return True
    for p in tri2:
        if point_in_triangle(p, tri1, epsilon):
            return True
    return False

def point_in_triangle(p, triangle, epsilon):
    a, b, c = triangle
    u = b - a
    v = c - a
    n = np.cross(u, v)
    w = p - a
    gamma = np.dot(np.cross(u, w), n) / np.dot(n, n)
    beta = np.dot(np.cross(w, v), n) / np.dot(n, n)
    alpha = 1 - gamma - beta
    return (-epsilon <= alpha <= 1+epsilon and
            -epsilon <= beta <= 1+epsilon and
            -epsilon <= gamma <= 1+epsilon)

def diagnose_mesh(points, faces):
    print(f"Number of points: {len(points)}")
    print(f"Number of faces: {len(faces)}")

    (non_manifold_edges, nonorder) = find_non_manifold_edges(faces)
    print(f"Number of non-manifold edges: {len(non_manifold_edges)}")
    print(f"Number of incorrectly ordered edges: {len(nonorder)}")

    degenerate_faces = find_degenerate_faces(points, faces)
    print(f"Number of degenerate faces: {len(degenerate_faces)}")

#    inconsistent_normals = check_face_normals(points, faces)
#    print(f"Number of faces with inconsistent normals: {len(inconsistent_normals)}")

    intersecting_faces = find_self_intersections(points, faces)
    print(f"Number of self-intersecting face pairs: {len(intersecting_faces)}")




#def create_solid_from_mesh(points, triangles):
#    from OCP.BRep import BRep_Builder
#    from OCP.TopoDS import TopoDS_Shell, TopoDS_Solid
#    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid
#
#    builder = BRep_Builder()
#    shell = TopoDS_Shell()
#    builder.MakeShell(shell)
#
#    # Add each triangle as a face to the shell
#    for tri in triangles:
#        p1, p2, p3 = [points[idx] for idx in tri]
#        face = create_face_from_triangle(p1, p2, p3)
#        builder.Add(shell, face)
#
#    # Make a solid from the shell
#    solid_maker = BRepBuilderAPI_MakeSolid()
#    solid_maker.Add(shell)
#    solid = solid_maker.Solid()
#
#    return solid

def create_solid_from_mesh(vertices, faces_ixs):
        faces = []
        for ixs in faces_ixs:
            if type(ixs) == tuple or type(ixs) == np.ndarray:
                ixs = list(ixs)
            ixs.append(ixs[0])
            lines = []
            for v1, v2 in zip(ixs, ixs[1:]):
                lines.append(
                    Edge.makeLine(Vector(*vertices[v1]), Vector(*vertices[v2]))
                )
            wire = Wire.combine(lines)[0]
            faces.append(Face.makeFromWires(wire))

        shell = cq.Shell.makeShell(faces)
        solid = cq.Solid.makeSolid(shell)

        return solid



def _cuttriangle(tr, pts, cuts, m2, l1, l2, l3):
    if l1<m2 and l2<m2 and l3<m2:
        return [tr]
    if l2>l1 and l2>l3:
        tr=(tr[1],tr[2],tr[0])
        l=l1
        l1=l2
        l2=l3
        l3=l
    elif l3>l1 and l3>l2:
        l=l1
        l1=l3
        l3=l2
        l2=l
        tr=(tr[2],tr[0],tr[1])

    lc=tuple(sorted([tr[0],tr[1]]))
    if lc in cuts:
        np=cuts[lc]
    else:
        npl=(pts[tr[0]]+pts[tr[1]])/2
        np=len(pts)
        pts.append(npl)

    nl=(pts[np]-pts[tr[2]]).magsq()
            
    return (_cuttriangle((tr[0],np,tr[2]),pts,cuts,m2, l1/4, nl, l3) 
            +_cuttriangle((np,tr[1],tr[2]),pts,cuts,m2, l1/4, l2, nl))



class Mesh(CCP_Object):
    """Create a mesh from points and faces, if no faces are
    given it creates a convex hull around the points"""
    def __init__(self,points,faces=None,**kwargs):
        ps=[]
        for p in points:
            if type(p)==Vec:
                ps.append(p)
            elif type(p)==cq.occ_impl.geom.Vector:
                ps.append(Vec(p.x,p.y,p.z))
            else:
                ps.append(Vec(p[0],p[1],p[2]))
        if faces is None:
            faces = ConvexHull(ps)
            faces = faces.simplices
            # WARNING: faces do not seem to be oriented correctly??
        super(Mesh, self).__init__(points=ps, faces=faces,**kwargs)

    def _base_shape(self,render):
        res=create_solid_from_mesh(self._points, self._faces)
        #res=cq.Solid.cast(create_solid_from_mesh(self._points, self._faces))
        if not res.isValid():
            print(render.indent,"Invalid Mesh for",id(self),str(self))
            diagnose_mesh(self._points, self._faces)
        return res

    def _hull(self):
        hull=ConvexHull(self._points)
        self._faces=hull.simplices
            # WARNING: faces do not seem to be oriented correctly??
        return self

    def _delaunay(self):
        delaunay = Delaunay(self._points)
        self._points = delaunay.points.tolist()
        tetra = delaunay.simplices.tolist()
        self._faces=[]
        fc=set()
        rej=0
        for t in tetra:
            trs=[[t[0],t[1],t[2]], [t[0],t[2],t[3]], [t[0],t[3],t[1]], [t[1],t[3],t[2]]]
            for tr in trs:
                tup=tuple(sorted(tr))
                if tup not in fc:
                    self._faces.append(tr)
                    fc.add(tuple(tr))
                rej+=1
        return self

    def _minsize(self,minsize):
        fcs=[] # list of faces that are small enough
        cuts={}  # maps two points to the one that is halfway between them
        m2=minsize*minsize-0.002
        for f in self._faces:
            fcs+=_cuttriangle(f, self._points, cuts, m2,
                              (self._points[f[0]]-self._points[f[1]]).magsq(),
                              (self._points[f[1]]-self._points[f[2]]).magsq(),
                              (self._points[f[2]]-self._points[f[0]]).magsq())
        self._faces=fcs
        return self


class Snake(Mesh):
    def __init__(self,snake,closed=False,mintriangle=None,mincircle=False, **kwargs):
        """The "snake" is a list of cross-section. Points must all be in the same
        order for each, the normal must point to the next segment, each segment must
        be open, no intersecting or otherwise strange geometry.
        If mincircle is True and the snake is open the center of the top
        and bottom part are calculated to be the center of the minimal sphere
        of the end piece rather than the centroid.
        If mintriangle is a number it will create fewer triangles in cases
        where combining two triangles results in an error of less than mintriangle."""

        points=[]
        l=len(snake[0])
        for cross in snake:
            if type(cross)==list:
                cross=Path3d(cross)
            if len(cross)!=l:
                raise ValueError("All cross-sections must be the same length")
            points+=cross._points


        faces=[]
        for i in range(len(snake)-(1 if not closed else 0)):
            j = (i+1)%len(snake)
            for p in range(l):
                n = (p+1)%l
                a=Vec(snake[i][p])
                b=Vec(snake[i][n])
                c=Vec(snake[j][p])
                d=Vec(snake[j][n])
                cent = Vec.centroid(a,b,c,d)
                added=False
                if mintriangle is not None:
                    d1=Line.pp(a,d).distance(cent)
                    d2=Line.pp(b,c).distance(cent)
                    if d1<=d2 and d1<=mintriangle:
                        faces.append([i*l+n,i*l+p,j*l+n])
                        faces.append([j*l+n,j*l+p,i*l+p])
                        added=True
                    elif d2<=d1 and d2<=mintriangle:
                        faces.append([i*l+p,i*l+n,j*l+p])
                        faces.append([j*l+n,j*l+p,i*l+n])
                        added=True
                        
                if not added:
                    cindex=len(points)
                    points.append(cent)
                    faces.append([i*l+p,i*l+n,cindex])
                    faces.append([i*l+n,j*l+n,cindex])
                    faces.append([j*l+n,j*l+p,cindex])
                    faces.append([j*l+p,i*l+p,cindex])

        if not closed:
            if l==3:
                last=(len(snake)-1)*l
                faces.append([0,2,1])
                faces.append([last+2,last,last+1])
            else:
                if mincircle:
                    cent_first=Vec.mincircle(*snake[0])[0]
                    cent_last=Vec.mincircle(*snake[-1])[0]
                else:
                    cent_first=Vec.centroid(*snake[0])
                    cent_last=Vec.centroid(*snake[-1])

                cind_first=len(points)
                points.append(cent_first)

                cind_last=len(points)
                points.append(cent_last)

                last=(len(snake)-1)*l
                for p in range(l):
                    n=(p+1)%l
                    faces.append([n,p,cind_first])
                    faces.append([p+last,n+last,cind_last])

        super().__init__(points,faces=faces,mincircle=mincircle,**kwargs)

        
class SnakeExtrude(Snake):
    def __init__(self,cross,curve,rot=None,mintriangle=None,mincircle=False,
                 orientation=False,**kwargs):
        """Calculates a snake by taking a flat curve (can be 3d if it is almost flat)
        and moving it along the curve, rotating it minimally but keeping the 
        xy plane perpendicular to the curve. if rot is set it rotates the
        cross around z before rotating it in place, mintriangle and
        mincircle are passed to Snake. For the first plane the curve
        is rotated so that the y-axis points up.
        orientation can be one of:
        None: start with first one the same as upright, then no more fixes
        "vertical" always keep the cross section vertially up. It will only
                   be rotated around the z axis after turing it vertical
                   (y-axis -> z-axis)
        "upright" always keep the cross section up or down oriented,
                 but keep it oriented towards the next point 
        "fixed": never turn the cross section at all except for the very first one,
                 this one the same as "vertical"
        """

        if cross.dim()==2:
            cross=cross.to3d(z=0)

        # rotate so that y->z
        m=Mtx3d().rotate_to(y=Vec(0,0,1))
        cross=m*cross

        closed = curve.is_closed()

        coord=Mtx3d()
        curves=[]
        
        for index in range(len(curve)):
            if orientation != "fixed" or index==0:
                if index==0:
                    if closed:
                        zvec=curve[1]-curve[-1]
                    else:
                        zvec=curve[1]-curve[0]
                elif index==len(curve)-1:
                    if closed:
                        zvec=curve[0]-curve[-2]
                    else:
                        zvec=curve[-1]-curve[-2]
                else:
                    zvec=curve[index+1]-curve[index-1]

                if orientation=="vertical" or orientation=="fixed":
                    zvec.z=0

                coord._rotate_to(y=zvec)

            if orientation=="upright":
                vz=Vec(0,0,1)
                vzr=coord*vz
                target=Vec(0,0,1)
                if orientation=="upright" and vzr.z<0:
                    target=Vec(0,0,-1)
                m=Mtx3d()._rotate_around(zvec,target,vzr)
                coord=coord*m
                
            c=coord.copy()
            # if index==0: rotate to get y to point up
            c._move_to(curve[index])
            if rot is not None and rot[index]!=0:
                m=Mtx3d().rotate_z(rot[index])
                curves.append(c*(m*cross))
            else:
                curves.append(c*cross)
            if index<len(curve)-1 and orientation != "fixed":
                z=curve[index+1]-curve[index]
                if orientation=="vertical":
                    z.z=0
                coord._rotate_to(y=z)
                #coord._move_to((curve[index+1]+curve[index])/2)
                #curves.append(coord*cross)


        super().__init__(snake=curves,closed=closed,
                       mintriangle=mintriangle,mincircle=mincircle, **kwargs)



