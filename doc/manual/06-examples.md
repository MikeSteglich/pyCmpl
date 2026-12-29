# Examples

## Diet problem

The cheapest combination of foods is to be found that supplies at least a given amount of each vitamin. The complete description is part of the [CMPL manual](https://github.com/MikeSteglich/Cmpl2/blob/DevCmpl3/doc/manual/examples/diet.md).

```cmpl file=diet.cmpl
%data : NUTR set, FOOD set, costs[FOOD], vitamin[NUTR,FOOD], vitMin[NUTR]

var:
   x[FOOD]: integer[2..10];

obj:
   cost: costs^T * x -> min;

con:
   vit: vitamin * x >= vitMin;
```

```python file=diet.py
from pyCmpl import *

try:
    nutr = CmplSet("NUTR")
    nutr.setValues(["A", "B1", "B2", "C"])

    food = CmplSet("FOOD")
    food.setValues(["BEEF", "CHK", "FISH", "HAM", "MCH", "MTL", "SPG", "TUR"])

    costs = CmplParameter("costs", food)
    costs.setValues([3.19, 2.59, 2.29, 2.89, 1.89, 1.99, 1.99, 2.49])

    vitMin = CmplParameter("vitMin", nutr)
    vitMin.setValues([700, 700, 700, 700])

    vitamin = CmplParameter("vitamin", nutr, food)
    vitamin.setValues([[60, 8, 8, 40, 15, 70, 25, 60],
                       [20, 0, 10, 40, 35, 30, 50, 20],
                       [10, 20, 15, 35, 15, 15, 25, 15],
                       [15, 20, 10, 10, 15, 15, 15, 10]])

    m = Cmpl("diet.cmpl")
    m.setSets(nutr, food)
    m.setParameters(costs, vitMin, vitamin)
    m.solve()
    m.solutionReport()

except CmplException as e:
    print(e)
```

```text output=diet.py
---------------------------------------------------------------------------------------------------------
Problem              diet.cmpl
Nr. of variables     8
Nr. of constraints   4
Objective name       cost
Solver name          HIGHS
Display variables    (all)
Display constraints  (all)
---------------------------------------------------------------------------------------------------------

Objective status     INTEGER OPTIMAL
Objective value      101.14              (min!)

Variables
Name                 Type            Activity          LowerBound          UpperBound            Marginal
---------------------------------------------------------------------------------------------------------
x[BEEF]                 I                   2                2.00               10.00                   -
x[CHK]                  I                   8                2.00               10.00                   -
x[FISH]                 I                   2                2.00               10.00                   -
x[HAM]                  I                   2                2.00               10.00                   -
x[MCH]                  I                  10                2.00               10.00                   -
x[MTL]                  I                  10                2.00               10.00                   -
x[SPG]                  I                  10                2.00               10.00                   -
x[TUR]                  I                   2                2.00               10.00                   -
---------------------------------------------------------------------------------------------------------

Constraints
Name                 Type            Activity          LowerBound          UpperBound            Marginal
---------------------------------------------------------------------------------------------------------
vit[A]                  G             1500.00              700.00                 inf                   -
vit[B1]                 G             1330.00              700.00                 inf                   -
vit[B2]                 G              860.00              700.00                 inf                   -
vit[C]                  G              700.00              700.00                 inf                   -
---------------------------------------------------------------------------------------------------------
```

## Transportation problem

Goods are transported from plants to centers. Not every plant supplies every center, so the routes are a set of pairs. The model is explained in the [CMPL manual](https://github.com/MikeSteglich/Cmpl2/blob/DevCmpl3/doc/manual/examples/transportation-tuple.md).

```cmpl file=transportation.cmpl
%data : plants set, centers set, routes set[2], c[routes], s[plants], d[centers]

var:
   x[routes]: real[0..];

obj:
   costs: sum{ [i,j] in routes : c[i,j] * x[i,j] } -> min;

con:
   { i in plants: supply[i]: sum{ j in routes *> [i,*] : x[i,j] } = s[i]; }
   { j in centers: demand[j]: sum{ i in routes *> [*,j] : x[i,j] } <= d[j]; }
```

In this script, all data are contained in dictionaries:

```python file=transportation.py
from pyCmpl import *

supply = {1: 5000, 2: 6000, 3: 2500}
demand = {1: 6000, 2: 4000, 3: 2000, 4: 2500}
costs = {(1, 1): 3, (1, 2): 2, (1, 4): 6,
         (2, 2): 5, (2, 3): 2, (2, 4): 3,
         (3, 1): 2, (3, 3): 4}

try:
    plants = CmplSet("plants")
    plants.setValues(list(supply))

    centers = CmplSet("centers")
    centers.setValues(list(demand))

    routes = CmplSet("routes", 2)
    routes.setValues(list(costs))

    c = CmplParameter("c", routes)
    c.setValues(costs)

    s = CmplParameter("s", plants)
    s.setValues(supply)

    d = CmplParameter("d", centers)
    d.setValues(demand)

    m = Cmpl("transportation.cmpl")
    m.setSets(plants, centers, routes)
    m.setParameters(c, s, d)
    m.solve()

    if m.solverStatus == SOLVER_OK:
        print("Total costs:", m.solution.value)
        for (i, j), v in m.x.items():
            if v.activity > 0:
                print("plant %d -> center %d: %6.0f" % (i, j, v.activity))
    else:
        print("No solution:", m.solverMessage)

except CmplException as e:
    print(e)
```

```text output=transportation.py
Total costs: 36500.0
plant 1 -> center 1:   2500
plant 1 -> center 2:   2500
plant 2 -> center 2:   1500
plant 2 -> center 3:   2000
plant 2 -> center 4:   2500
plant 3 -> center 1:   2500
```

## Shortest path

The shortest path from the node `s` to the node `t` is to be found in a network with the nodes `V` and the arcs `A`. The parameter `c` contains the length of each arc.

$$
\begin{aligned}
& \sum_{(i,j) \in A} c_{ij} \cdot x_{ij} && \rightarrow \min! \\
& \text{s.t.} \\
& \sum_{j:(i,j) \in A} x_{ij} - \sum_{j:(j,i) \in A} x_{ji} && = \begin{cases} 1 & \text{if } i = s \\ -1 & \text{if } i = t \\ 0 & \text{otherwise} \end{cases}; \quad \forall i \in V \\
& x_{ij} && \geq 0; \quad \forall (i,j) \in A
\end{aligned}
$$

```cmpl file=shortest-path.cmpl
%data : V set, A set[2], c[A], s, t

par:
   { i in V:
      { i = s: rhs[i] := 1; |
        i = t: rhs[i] := -1; |
        default: rhs[i] := 0; }
   }

var:
   x[A]: real[0..];

obj:
   length: sum{ [i,j] in A : c[i,j] * x[i,j] } -> min;

con:
   { i in V: node[i]: sum{ j in A *> [i,*] : x[i,j] } - sum{ j in A *> [*,i] : x[j,i] } = rhs[i]; }
```

The function `path` puts the used arcs in the right order:

```python file=shortest-path.py
from pyCmpl import *

arcs = {(1, 2): 7, (1, 4): 5, (2, 1): 7, (2, 3): 8, (2, 4): 9, (2, 5): 7,
        (3, 2): 8, (3, 5): 5, (4, 1): 5, (4, 2): 9, (4, 5): 15, (4, 6): 6,
        (5, 2): 7, (5, 3): 5, (5, 4): 15, (5, 6): 8, (5, 7): 9,
        (6, 4): 6, (6, 5): 8, (6, 7): 11, (7, 5): 9, (7, 6): 11}

def path(m, start, target):
    following = {i: j for (i, j), v in m.x.items() if v.activity > 0.5}
    nodes = [start]
    while nodes[-1] != target:
        nodes.append(following[nodes[-1]])
    return nodes

try:
    V = CmplSet("V")
    V.setValues(1, 7)

    A = CmplSet("A", 2)
    A.setValues(list(arcs))

    c = CmplParameter("c", A)
    c.setValues(arcs)

    s = CmplParameter("s")
    s.setValues(1)

    t = CmplParameter("t")
    t.setValues(3)

    m = Cmpl("shortest-path.cmpl")
    m.setSets(V, A)
    m.setParameters(c, s, t)

    for target in [3, 6, 7]:
        t.setValues(target)
        m.solve()
        print(path(m, 1, target), m.solution.value)

except CmplException as e:
    print(e)
```

```text output=shortest-path.py
[1, 2, 3] 15.0
[1, 4, 6] 11.0
[1, 4, 6, 7] 22.0
```

## Several models in parallel

The travel times in the network of the previous example are uncertain. The model `shortest-path.cmpl` is therefore solved for five random scenarios. The models are independent of each other, so they are solved at the same time in separate threads.

```python file=scenarios.py
import random
from pyCmpl import *

arcs = {(1, 2): 7, (1, 4): 5, (2, 1): 7, (2, 3): 8, (2, 4): 9, (2, 5): 7,
        (3, 2): 8, (3, 5): 5, (4, 1): 5, (4, 2): 9, (4, 5): 15, (4, 6): 6,
        (5, 2): 7, (5, 3): 5, (5, 4): 15, (5, 6): 8, (5, 7): 9,
        (6, 4): 6, (6, 5): 8, (6, 7): 11, (7, 5): 9, (7, 6): 11}

random.seed(1)

V = CmplSet("V")
V.setValues(1, 7)

A = CmplSet("A", 2)
A.setValues(list(arcs))

s = CmplParameter("s")
s.setValues(1)

t = CmplParameter("t")
t.setValues(7)

models = []
for scenario in range(5):
    c = CmplParameter("c", A)
    c.setValues({arc: time + random.randint(-40, 40) / 10 for arc, time in arcs.items()})

    m = Cmpl("shortest-path.cmpl")
    m.setSets(V, A)
    m.setParameters(c, s, t)
    models.append(m)

for m in models:
    m.start()
for m in models:
    m.join()

for nr, m in enumerate(models):
    if m.solverStatus == SOLVER_OK:
        used = [arc for arc, v in m.x.items() if v.activity > 0.5]
        print("scenario", nr, "time %.1f" % m.solution.value, "arcs", used)
    else:
        print("scenario", nr, "failed")
```

```text output=scenarios.py
scenario 0 time 19.0 arcs [(1, 2), (2, 5), (5, 7)]
scenario 1 time 18.9 arcs [(1, 4), (4, 6), (6, 7)]
scenario 2 time 19.9 arcs [(1, 4), (4, 6), (6, 7)]
scenario 3 time 26.8 arcs [(1, 2), (2, 5), (5, 7)]
scenario 4 time 18.6 arcs [(1, 4), (4, 6), (6, 7)]
```

The sets and the parameters `s` and `t` are the same in all scenarios and are shared by the models. The parameter `c` is different, therefore a new object is needed for each model.

## Cutting stock with column generation

Paper rolls with a width of 110 inches are to be cut into narrower rolls. The number of rolls used is to be as small as possible. The example is taken from Fourer, Gay and Kernighan: AMPL. A Modeling Language for Mathematical Programming, 2nd edition, 2003, pp. 304 ff.

| Width | Orders |
|---:|---:|
| 20 | 48 |
| 45 | 35 |
| 50 | 24 |
| 55 | 10 |
| 75 | 8 |

There are many ways to cut a roll. With column generation, only the useful patterns are created. Two models are solved alternately.

The first model determines how often each of the known patterns is cut:

$$
\begin{aligned}
& \sum_{j \in P} \mathit{cut}_j && \rightarrow \min! \\
& \text{s.t.} \\
& \sum_{j \in P} \mathit{nbr}_{ij} \cdot \mathit{cut}_j && \geq \mathit{orders}_i; \quad \forall i \in W \\
& \mathit{cut}_j && \in \{0,1,2,\ldots\}; \quad \forall j \in P
\end{aligned}
$$

```cmpl file=cut.cmpl
%data : widths set, patterns set, orders[widths], nbr[widths,patterns]

var:
   cut[patterns]: integer[0..];

obj:
   number: sum{ j in patterns : cut[j] } -> min;

con:
   { i in widths: fill[i]: sum{ j in patterns : nbr[i,j] * cut[j] } >= orders[i]; }
```

The marginal value of the constraint `fill[i]` shows how valuable a further roll of the width `i` is. The second model uses these values as prices and searches for the most valuable pattern that fits on a roll. This is a knapsack problem:

$$
\begin{aligned}
& \sum_{i \in W} \mathit{price}_i \cdot \mathit{use}_i && \rightarrow \max! \\
& \text{s.t.} \\
& \sum_{i \in W} i \cdot \mathit{use}_i && \leq \mathit{rollWidth} \\
& \mathit{use}_i && \in \{0,1,2,\ldots\}; \quad \forall i \in W
\end{aligned}
$$

```cmpl file=cut-pattern.cmpl
%data : widths set, price[widths], rollWidth

var:
   use[widths]: integer[0..];

obj:
   value: sum{ i in widths : price[i] * use[i] } -> max;

con:
   width: sum{ i in widths : i * use[i] } <= rollWidth;
```

If the pattern is worth more than 1, it improves the solution and is added to the first model. Otherwise, the search ends. Marginal values only exist for models without integer variables. The first model is therefore solved with the option `-int-relax` during the search. At the end, it is solved once with integer variables. The option `-no-remodel` is needed because the first patterns contain only one width each, see [Marginal values](05-solutions.md#marginal-values).

```python file=cut.py
from pyCmpl import *

rollWidth = 110
orders = {20: 48, 45: 35, 50: 24, 55: 10, 75: 8}

try:
    w = CmplSet("widths")
    w.setValues(list(orders))

    o = CmplParameter("orders", w)
    o.setValues(orders)

    r = CmplParameter("rollWidth")
    r.setValues(rollWidth)

    # first patterns: each pattern contains only one width
    patterns = [{i: rollWidth // i if i == k else 0 for i in orders} for k in orders]

    p = CmplSet("patterns")
    nbr = CmplParameter("nbr", w, p)
    price = CmplParameter("price", w)

    def setPatterns():
        p.setValues(1, len(patterns))
        nbr.setValues([[pattern[i] for pattern in patterns] for i in orders])

    setPatterns()
    price.setValues([0] * len(orders))

    cutting = Cmpl("cut.cmpl")
    cutting.setSets(w, p)
    cutting.setParameters(o, nbr)
    cutting.setOption("-no-remodel")

    search = Cmpl("cut-pattern.cmpl")
    search.setSets(w)
    search.setParameters(price, r)

    # column generation without integer variables
    relaxed = cutting.setOption("-int-relax")
    while True:
        cutting.solve()
        price.setValues([cutting.fill[i].marginal for i in orders])
        search.solve()
        if search.solution.value <= 1.00001:
            break
        patterns.append({i: search.use[i].activity for i in orders})
        setPatterns()
    print("Lower bound: %.2f rolls, %d patterns" % (cutting.solution.value, len(patterns)))

    # solution with integer variables
    cutting.delOption(relaxed)
    cutting.solve()
    print("Solution:    %.0f rolls" % cutting.solution.value)

except CmplException as e:
    print(e)
```

```text output=cut.py
Lower bound: 46.25 rolls, 8 patterns
Solution:    47 rolls
```

The solution with the integer variables is only optimal for the patterns generated. In this example, the lower bound shows that it is also optimal overall, because at least 47 rolls are needed.
