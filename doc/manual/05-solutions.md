# Solutions

The examples in this chapter use the following model and script:

```cmpl file=prodmix.cmpl
%data : products set, machines set, price[products], hours[machines], a[machines,products]

var:
   x[products]: real[0..45];

obj:
   profit: sum{ p in products : price[p] * x[p] } -> max;

con:
   { m in machines: capacity[m]: sum{ p in products : a[m,p] * x[p] } <= hours[m]; }
```

```python file=prodmix.py
from pyCmpl import *

products = CmplSet("products")
products.setValues(["P1", "P2", "P3"])

machines = CmplSet("machines")
machines.setValues(["M1", "M2"])

price = CmplParameter("price", products)
price.setValues([75, 80, 50])

hours = CmplParameter("hours", machines)
hours.setValues([1000, 1000])

a = CmplParameter("a", machines, products)
a.setValues([[8, 15, 12],
             [15, 10, 8]])

m = Cmpl("prodmix.cmpl")
m.setSets(products, machines)
m.setParameters(price, hours, a)
m.solve()

for v in m.solution.variables:
    print("%-14s %8.2f %8.2f" % (v.name, v.activity, v.marginal))

for c in m.solution.constraints:
    print("%-14s %8.2f %8.2f" % (c.name, c.activity, c.marginal))
```

```text output=prodmix.py
x[P1]             34.48     0.00
x[P2]             45.00    17.50
x[P3]              4.09     0.00
capacity[M1]    1000.00     1.29
capacity[M2]    1000.00     4.31
```

## The solution object

`m.solution` is the solution found by the solver. If there are several, it is the first one. A `CmplException` is raised if there is no solution.

| Attribute | Meaning |
|---|---|
| `status` | Status reported by the solver, for example `OPTIMAL` |
| `value` | Value of the objective function |
| `variables` | List of the variables |
| `constraints` | List of the constraints |
| `idx` | Number of the solution, starting with 0 |

## Variables and constraints

Variables and constraints have the same attributes:

| Attribute | Meaning |
|---|---|
| `name` | Name with index, for example `x[P1]` |
| `symbol` | Name without index, for example `x` |
| `index` | Index as a tuple, for example `("P1",)`. An empty tuple if there is no index. |
| `type` | Variables: `C` (real), `I` (integer) or `B` (binary)<br>Constraints: `L` (<=), `G` (>=) or `E` (=) |
| `activity` | Value in the solution. An `int` for integer and binary variables. |
| `lowerBound` | Lower bound, `-inf` if there is none |
| `upperBound` | Upper bound, `inf` if there is none |
| `marginal` | Marginal value (reduced costs or shadow price), `nan` if the solver returns none, for example for integer models |
| `idx` | Position in the list, starting with 0 |

`inf` and `nan` are the usual Python values of the type `float`. They can be checked with `math.isinf` and `math.isnan`.

### Marginal values

CMPL simplifies the model before it is solved. A constraint with only one variable, such as `2 * x >= 3`, becomes a bound of this variable. The constraint is still part of the solution, but its marginal value is 0, and the marginal value belongs to the variable instead.

If the application needs the marginal values of such constraints, the option `-no-remodel` switches off the simplification:

```python
m.setOption("-no-remodel")
```

## Access by name

The variables and constraints are available as attributes of the model after solving, with the names used in the CMPL file. Elements with an index are contained in a dictionary:

| Model | Python |
|---|---|
| `y` | `m.y.activity` |
| `x["P1"]` | `m.x["P1"].activity` |
| `x[3]` | `m.x[3].activity` |
| `z[1,"a"]` | `m.z[1, "a"].activity` |

The usual methods of a dictionary can be used:

```python file=access.py
from prodmix import m, products

print(m.x["P2"].activity)
print(m.capacity["M1"].upperBound)

plan = {p: v.activity for p, v in m.x.items() if v.activity > 0}
print(plan)

total = sum(m.x[p].activity for p in products.values)
print("%.2f" % total)
```

```text output=access.py
x[P1]             34.48     0.00
x[P2]             45.00    17.50
x[P3]              4.09     0.00
capacity[M1]    1000.00     1.29
capacity[M2]    1000.00     4.31
45.0
1000.0
{'P1': 34.4827586206897, 'P2': 45.0, 'P3': 4.0948275862069}
83.58
```

(The first lines are the output of `prodmix.py`, which is imported here.)

If a name is already used by a method or an attribute of `Cmpl`, for example `solution` or `cancel`, the variable is not available as an attribute. It can then be read with `getVarByName`. This method returns the variable or, if the name has indices, a list of all variables with this name. `getConByName` does the same for constraints:

```python
for v in m.getVarByName("x"):
    print(v.index, v.activity)
```

Variables and constraints that are hidden by an option such as `-display nonZeros` are not part of the solution in Python either. An access to `m.x["P3"]` would lead to a `KeyError` if its activity is 0.

## Information about the model

| Attribute | Meaning |
|---|---|
| `nrOfVariables`, `nrOfConstraints` | Size of the model |
| `objectiveName`, `objectiveSense` | Name and direction (`min` or `max`) of the objective function |
| `solver`, `solverMessage` | Name and message of the solver |
| `nrOfSolutions` | Number of the solutions |

## Several solutions

Gurobi and CPLEX can store further solutions they have found. The option `-display solutionPool` makes them available:

```python
m.setOption("-solver gurobi")
m.setOption("-display solutionPool")
m.solve()

for s in m.solutionPool:
    print(s.idx, s.status, s.value)
```

`m.varByName(1)` and `m.conByName(1)` set the attributes such as `m.x` to the values of the second solution. `getVarByName("x", 1)` reads the variables of the second solution without changing the attributes.

## Reports and files

| Method | Result | Default file name |
|---|---|---|
| `solutionReport()` | Report on the console | |
| `saveSolutionAscii(<file>)` | Report as a text file | `<model>.sol` |
| `saveSolutionCsv(<file>)` | CSV file, separated by semicolons | `<model>.csv` |
| `saveSolution(<file>)` | JSON file for other programs | `<model>.solution.json` |

The file name is optional. Without it, the file is created in the folder of the model. If there is no solution, `saveSolution` does not write a file, and the other methods raise a `CmplException`.

```python file=report.py
import contextlib, io

with contextlib.redirect_stdout(io.StringIO()):     # hides the output of prodmix.py
    from prodmix import m

m.solutionReport()
```

```text output=report.py
---------------------------------------------------------------------------------------------------------
Problem              prodmix.cmpl
Nr. of variables     3
Nr. of constraints   2
Objective name       profit
Solver name          HIGHS
Display variables    (all)
Display constraints  (all)
---------------------------------------------------------------------------------------------------------

Objective status     OPTIMAL
Objective value      6390.95             (max!)

Variables
Name                 Type            Activity          LowerBound          UpperBound            Marginal
---------------------------------------------------------------------------------------------------------
x[P1]                   C               34.48                0.00               45.00                0.00
x[P2]                   C               45.00                0.00               45.00               17.50
x[P3]                   C                4.09                0.00               45.00                0.00
---------------------------------------------------------------------------------------------------------

Constraints
Name                 Type            Activity          LowerBound          UpperBound            Marginal
---------------------------------------------------------------------------------------------------------
capacity[M1]            L             1000.00                -inf             1000.00                1.29
capacity[M2]            L             1000.00                -inf             1000.00                4.31
---------------------------------------------------------------------------------------------------------
```

The structure of the JSON file is described in the chapter [Reports and file formats](https://github.com/MikeSteglich/Cmpl2/blob/DevCmpl3/doc/manual/15-reports.md) of the CMPL manual.
