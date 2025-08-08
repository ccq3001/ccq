# About CCQ

## Why another 3D modeling library / code base

CCQ is a Python library that allows for intuitive creation of 2D and 3D objects,
has some built-in features to make it easy to generate STL files for 3D printers,
and it just works well for me. No promise that it will work for you, but
give it a try. Some of the features:

- Create various 3D objects, combine them using standard addition
  and subtraction, use [transformation matrices](https://en.wikipedia.org/wiki/Transformation_matrix)
  for all manipulation.

- Color the objects differently, and render each color into a separate
  STL file (which makes it easy to print multicolor objects if you have
  a printer that supports this)

- Slightly move objects so that they start exactly at a layer,
  which is important for small details to be printed correctly.

- Allow objects to be rendered differently depending on the print orientation
  (for example, by changing round holes slightly if they are
  printed horizontally so that they do not require support material)

- Support 2D objects with direct manipulations; convert SVG paths to
  2D objects for extrusion.

Here is a simple example with three cubes:

```python
import ccq

c1=ccq.Box(30,30,30, color="red")
c2=ccq.Box(20,20,20, color="blue")
c3=ccq.Box(10,10,10, color="green")

# now move the bottom center of c2 to the
# top center of c1
c2._translate_to("z", c1.point("Z"))
# do the same for c3 on top of c2
c3._translate_to("z", c2.point("Z"))

# render the three cubes
ccq.Project("three_cubes", c1+c2+c3)

ccq.Project.run()

```

Now run this project with the `-c` option:
```
./three_cubes.py -c
```
and you should see the CQ-Editor window, click in the 'render' button
to get:

![Three_Cubes](img/three_cubes.svg)

If you run the program without arguments you get three stl files,
one per color:
```bash
$ ./three_cubes.py
$ ls -l
total 60
-rw-rw-r-- 1 ccq ccq  684 Aug 15 18:11 three_cubes.blue.stl
-rw-rw-r-- 1 ccq ccq  684 Aug 15 18:11 three_cubes.green.stl
-rwxr-xr-x 1 ccq ccq  494 Aug 15 18:24 three_cubes.py
-rw-rw-r-- 1 ccq ccq  684 Aug 15 18:11 three_cubes.red.stl
```

## History

I have been using [OpenSCAD](https://openscad.org/) for many years,
but I have never been happy with the programming language, in particular
because it is not object-based. It does support modules
but those cannot be interrogated (for example, it is not possible to
create a PCB object and then ask that PCB object where the screw holes
are). 

[cadquery](https://github.com/CadQuery/cadquery) is another option
but I do not find it very intuitive to work with cad-query. However,
it is an excellent foundation to build upon, and so ccq was born,
it uses cadquery as the base library, and also 
works well with [CQ-editor](https://github.com/CadQuery/CQ-editor).


## Other packages used

Besides some python libraries (numpy, matplotlib) the main library
that is also currently part of the git repo as a submodule is the
excellent [cq_gears](https://github.com/meadiode/cq_gears) package
for all the gears ccq supports.

## Shortcomings

Unfortunately, since CCQ is built on top of CadQuery, it also suffers from
a few issues, specifically:

- If two planes of two objects exactly touch each other, CadQuery tends
  to generate illegal STL files; it is best to slightly move one of the planes
- Extruded 2D objects are also prone to generating incorrect STL files if the
  2D object is not "clean" (i.e., has overlapping lines). There is no warning
  or error message from CadQuery if this happens.
- CadQuery is relatively slow.

So far, this is the first version; there are undoubtedly bugs, and missing
features.

