# Getting Started

## A first script

Each script that you write for ccq consists of one or more separate
projects, and each project will contain one or more parts. Typically parts
are either:

- printed/extruded separately, possibly in different orientations on the
  print plate
- or use different materials if you are preparing stl files for a 
  printer that can extrude multiple materials within one print job.


Each script needs two lines of boiler-plate code, one at the beginning
and one at the end, lets start with those. So open a file called `ccq_1.py`
and add the following lines:

```python
import ccq

ccq.Project.run()
```

The first line is obvious, the last line starts the code and either 
generates stl files or starts `cq-editor` with the correct parameters.
We'll take a look at the options a bit later.

For now lets create three boxes of different sizes, add the following lines
after the `import` statement:

```python
c1=ccq.Box(10,10,10, color="green")
c2=ccq.Box(c1._x*2,c1._y*2,c1._z*2, color="red")
c3=ccq.Box(c1._x*3,c1._y*3,c1._z*3, color="blue")
```

Each attribute of an object is available via \_name as shown in this script. 
We now combine the three cubes and render them:

```python
ccq.Project("Three_Cubes", c1+c2+c3)
```

We now have three cubes that are have a lower left corner at (0/0/0), so
they are inside each other. This is not very practical, so lets stack
them on top of each other.


This can be done with absolute numbers, so in order to stack the three cubes this would be
an option:

```python
c1._translate(10,10,50);
c2._translate(5,5,30);
```
Instead of fixed number we should use attributes of the cube, so that the stacking still
works when the size of one of the cubes changes. We also want to first stack the
smallest cube on c2, combine them and then stack them on c1:

```python
c1._translate((c2._x-c1._x)/2,(c2._y-c1._y)/2,c2._z);
c1_2=c1+c2
c1_2._translate((c3._x-c2._x)/2,(c3._y-c2._y)/2,c3._z);
c1_2_3=c1_2+c3
```


