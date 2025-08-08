# Installation

There is not yet a simple pip install command for this library
(coming soon hopefully). For now install the dependecies,
best inside a miniconda environment, and kk

- install [miniconda](https://www.anaconda.com/docs/getting-started/miniconda/install)

- now create a conda environment:
```bash
    conda create -n cadquery
    conda activate cadquery
    mamba install -c cadquery -c conda-forge cadquery
    mamba install -c cadquery -c conda-forge cq-editor
    mamba install -c conda-forgematplotlib mkdocs mkdocstrings\[python\]
```

- finally download [ccq](https://github.com/ccq3001/ccq) and make
  it visible to python:
```bash
    git clone https://github.com/ccq3001/ccq
    export PYTHONPATH=$(pwd)/ccq:$PYTHONPATH
```

If the above worked the following should work without a error:

```bash
python -c 'import ccq'
```

Time to open the first example:

```bash
ccq/examples/three_cubes.py -c
```
The CQ Editor window should open, click on the 'render' button,
(typically `F5` key) and you should see something like this:

![Three_Cubes](img/three_cubes.svg)

If so, excellent, have fun using the library! As a next step
read the [Getting Started](getting_started.md) section.
