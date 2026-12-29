# Introduction

## What is pyCMPL?

With pyCMPL, a Python application can solve mathematical optimisation problems that are formulated in CMPL. The work is divided as follows:

- The **model** is a CMPL file. It contains the variables, the objective function and the constraints.
- The **data** come from Python. Sets and parameters are created as Python objects and passed to the model.
- pyCMPL starts CMPL, which generates the model and calls the solver. The **solution** is then available as Python objects.

Model and data are therefore separate. The same CMPL file can be used with different data, and it can also be opened and tested in Cmpl Studio.

## Installation

pyCMPL needs Python 3.8 or later. No other Python packages are required.

There are two ways to install it:

- **With CMPL included:** The packages (wheels) for macOS, Windows and Linux contain CMPL, HiGHS and SCIP. Nothing else has to be installed. `pip` selects the package for your system:

  ```bash
  pip install pyCmpl --no-index --find-links <folder or page with the packages>
  ```

  `--no-index` makes sure that the package is only taken from there.

- **Without CMPL:** Only the Python sources are installed. CMPL is taken from an existing CMPL installation, the unpacked [CMPL package for the command line](https://github.com/MikeSteglich/Cmpl2/blob/DevCmpl3/doc/manual/01-introduction.md#installation).

  ```bash
  pip install "pyCmpl @ git+https://github.com/MikeSteglich/pyCmpl.git@devCmpl3"
  ```

pyCMPL looks for CMPL in this order:

1. In the folder named by the environment variable `CMPLHOME`. The program has to be in `bin/cmpl` within this folder (`bin\cmpl.exe` on Windows).
2. In the pyCMPL package itself

If `CMPLHOME` is set, it takes precedence over the CMPL included in the package. The following command shows which CMPL is used:

```bash
python -c "import pyCmpl; print(pyCmpl.__version__, pyCmpl.cmplBinary())"
```

## A first example

Machines are to be assigned to locations. Not every machine can be used at every location, and every assignment has its own costs. Each machine has to be placed at exactly one location, and each location can take at most one machine. The total costs are to be minimised.

$$
\begin{aligned}
& \sum_{(i,j) \in A} c_{ij} \cdot x_{ij} && \rightarrow \min! \\
& \text{s.t.} \\
& \sum_{j:(i,j) \in A} x_{ij} && = 1; \quad \forall i \in \text{machines} \\
& \sum_{i:(i,j) \in A} x_{ij} && \leq 1; \quad \forall j \in \text{locations} \\
& x_{ij} && \in \{0,1\}; \quad \forall (i,j) \in A
\end{aligned}
$$

### The model

The CMPL file `assignment.cmpl` contains no values. The entry `%data` in the header names the sets and parameters that the model expects:

```cmpl file=assignment.cmpl
%data : machines set, locations set, A set[2], c[A]

var:
   x[A]: binary;

obj:
   costs: sum{ [i,j] in A : c[i,j] * x[i,j] } -> min;

con:
   { i in machines: machine[i]: sum{ j in A *> [i,*] : x[i,j] } = 1; }
   { j in locations: location[j]: sum{ i in A *> [*,j] : x[i,j] } <= 1; }
```

### The Python script

The script `assignment.py` creates the data, solves the model and shows the solution:

```python file=assignment.py
from pyCmpl import *

try:
    m = Cmpl("assignment.cmpl")

    machines = CmplSet("machines")
    machines.setValues(1, 3)

    locations = CmplSet("locations")
    locations.setValues(1, 4)

    combinations = CmplSet("A", 2)
    combinations.setValues([(1, 1), (1, 2), (1, 3), (1, 4),
                            (2, 1), (2, 3), (2, 4),
                            (3, 1), (3, 2), (3, 3), (3, 4)])

    c = CmplParameter("c", combinations)
    c.setValues([13, 16, 12, 11, 15, 13, 20, 5, 7, 10, 6])

    m.setSets(machines, locations, combinations)
    m.setParameters(c)

    m.solve()

    print("Status:", m.solution.status)
    print("Costs: ", m.solution.value)

    for i, j in combinations.values:
        if m.x[i, j].activity == 1:
            print("Machine", i, "at location", j)

except CmplException as e:
    print(e)
```

It is started like any other Python script:

```bash
python assignment.py
```

```text output=assignment.py
Status: INTEGER OPTIMAL
Costs:  29.0
Machine 1 at location 4
Machine 2 at location 3
Machine 3 at location 1
```

### Step by step

1. **Create the model.** `Cmpl("assignment.cmpl")` creates an object for the CMPL file. A relative path refers to the current working directory.
2. **Create the sets.** The name of a `CmplSet` must be the same as in the `%data` entry. `setValues(1, 3)` creates the set 1, 2, 3. The set `A` consists of pairs, therefore its rank 2 is specified.
3. **Create the parameters.** A `CmplParameter` receives the name and the sets it is defined over. The 11 costs are in the same order as the 11 pairs in `combinations`.
4. **Pass the data to the model.** This is done with `setSets` and `setParameters`.
5. **Solve the model.** `solve()` returns as soon as CMPL and the solver have finished.
6. **Read the solution.** `m.solution` contains the status, the objective value and lists of all variables and constraints. In addition, each variable and constraint of the model is available under its name, here `m.x`.

If something goes wrong, pyCMPL raises a `CmplException`. This also applies to errors in the CMPL file.

The Python variables can have any names. Only the names given to `CmplSet` and `CmplParameter` are important for the model.
