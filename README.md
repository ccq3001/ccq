install miniconda https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh


https://github.com/michaelgale/cq-kit

# Main Objects

## Geometry

These type of objects are used for calculations (find the
point closest to two lines, angle between vectors, etc). The
object types known are:

- `Vec`: a 2d or 3d vector (often also used to denote a 
         jpecific point in space)
- `Line': a 2d or 3d line
  `LineSegment`: a 2d or 3d line with a start and end
- `Cirlce': a 2d or 3d circle
- `Plane': a 2d or 3d circle
- `Path2d`: a 2d path consisting of points, optionally closed
- `Path3d`: a 3d path consisting of points, optionally closed

## Transformations

Two objects are used to manipulate 2d and 3d objects, namely
`Mtx2d` and `Mtx3d`, a transformation matrix for 2d or 3d objects
repsectively.

These two objects have many funtions to change the transformation,
in general they all come in two flavors: with or without a leading
underscore. The leading underscore means that the transformation
is "internal", but not in the usual sense of 'used inside the module'
but rather 'transform the object'. Without the underscore the 
object is first copied and then transformed. In both cases the
transformed object is returned, so that these operations can
easily be chained.

Matrices can be multiplied with most objects to transform those
objects as expected.


## 3D Objects

TBD

# Preview

Objects that are only used in preview mode but should
not actually be built should be tagged with 'PREVIEW':

    obj.tag('PREVIEW')

or

    obj.tag_all('PREVIEW')


# Mimic trasformation

Sometimes it is necessary to transform an object the 
same way as another one that has been added to some
bigger object, which in turn has been transformed. A typical
example is a hole that needs to be put in the correct place
for some axis. This can be done by getting the reverse transformation
matrix for an object, which is calculated by chaining
all transformations in order from the parents of that object.

**Example**:

```
c=ccq.Cylinder(d=2,h=20)
b=ccq.Box(3,3,1,center=True)
plug=b+c
plug._translate(3,10,8)._rotate_x(160)._translate(-9,12,15)
h=c.as_hole(0.2)  # create the hole for the cylinder
h=c.mtx_transform()*h # and transform it the same way as the cylinder
pl=ccq.Box(20,20,1,center=True)
ccq.Project("layer", plug+(pl-h))
```

# Move object to layer

Sometimes it is necessary to move an object so that it starts exactly
at a new layer. This is done by mapping norm vectors to the point that 
needs to be on a layer.

    obj._layer_norm[vec]=d

The point `d\*vec` is then moved to the closest layer as long as the
base plate is perpendicular to `vec`.

**Example**:

```
b=ccq.Box(2,2,2).translate(0.09,0.09,0.09)
b._layer_norm[ccq.Vec(0,0,1)]=0
b._layer_norm[ccq.Vec(0,1,0)]=0
b._layer_norm[ccq.Vec(1,0,0)]=0
p=ccq.Box(1,1,0.2)._translate(-0.2,-0.2,-0.2)
p+=ccq.Box(0.2,1,1)._translate(-0.2,-0.2,-0.2)
p+=ccq.Box(1,0.2,1)._translate(-0.2,-0.2,-0.2)
```

When this object is rendered it would normally move the cube 0.09mm
off from the three walls. However, when the render object has a
base plate set to be perpendicular to one of the axis the box is moved
to touch the respective wall

```
render=ccq.Render(plate=ccq.Plane(ccq.Vec(0,0,0),ccq.Vec(0,1,0)))
ccq.Project("layer", p+b , render=render)
```

# Round holes

Round holes are somewhat problematic to print, either when they 
are horizontal due to overhang, or vertical if they extend a hole.
The `RoundHole` object solves both problems.

## Horizontal holes

```python
c=ccq.Box(30,30,30,center=True)
h=ccq.RoundHole(r=5,h=50)._translate(0,0,-25)
c-=h
c._rotate_y(90)
```

results in this object (note that cadquery only shows the flat top
if the option `-Q` is used when running the example)



draw: ![a horizontal hole](images/drawing.svg)




# Clearances

Clearances define how far apart two walls or layers should
be to create a non-bonding structure. The following values 
are known (as strings or constants defined in shape3d):

- CLEARANCE, `"CLEARANCE"`:
  same as tight, but the cylinder can easily be pushed
  in, but too tight for moving parts (axis)

- CLEARANCE\_PRECISE, `"PRECISE"`:
  amount to be added or removed to a solid when
  it gets cut so that the dimensions are exactly 
  the size of the original object. This is the only
  one that can be negative and should generally not
  be used; it is more an informational datapoint.
  It also depends heavily on the layer height vertically,
  as only a multiple of the layer height can usually be
  printed precisely.

- CLEARANCE\_TIGHT, `"TIGHT"`:
  If an object (say a cylinder) is cut, then that
  cylinder should be able to be pushed into that hole
  so that it barely fits and needs some pressure to get it in.

- CLEARANCE\_AXIS, `"AXIS"`:
  Cylinder can be used as axis in the generated hole

- CLEARANCE\_SCREW, `"SCREW"`:
  clearance for small screw holes (say up to M5)

- CLEARANCE\_HORIZONTAL, `"HORIZONTAL"`:
  horizontal clearance needed to create two walls not
  connected. This is, for example, used for barrel hinges
  and the smallest value that should be used for 
  horizontal clearance. Note that this value should work
  even for the first layer, which often requires a bit more
  clearance.

- CLEARANCE\_VERTICAL, `"VERTICAL"`:
  vertical clearance needed to create two horizontal
  layers that separate. This is used for barrel hinges and
  the smallest value that can be used for barrel clearance.
  Careful: this is dependent on the layer heihgt and where
  exactly the object starts. Good slicers should always separate
  if the vertical clearance is on layer height, so this is the
  default. Note that this also requires that the printer
  can print good horizontal bridges.

- CLEARANCE\_LAYER, `"LAYER"`:
  layer height; this is taken from the layer height
  settings, not the clearance array as the others.

## Clearance Expressions

Any value in an object marked as "supports clearance expression"
can use either a number, or a string that conntains clearance
names or an expression. In addition the clerance values mention
above the variables 'LAYER', 'FIRSTLAYER', 'NOZZE' are avaible,
as is the object itself 'obj'. Which clearance numbers are used depends on
the setting for the filament or the values passed in when creating the render
object. The values come from the `clearance_values` hash in ccq/shape3d and
more options can be added. 

## Calibration

Note that these values depend not only on the filament somewhat, 
but also on layer heights (especially for vertical clearances),
the slicer and the printer itself. 

To calibrate a particular combo print the cal2.py objects, and read
the values off the various results:


