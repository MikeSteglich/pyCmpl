# Sets and parameters

A CMPL model names the sets and parameters it needs in the entry `%data` of its header, for example:

```cmpl
%data : products set, routes set[2], price[products], cost[routes], capacity
```

The application creates a `CmplSet` or a `CmplParameter` with the same name for each of them. The names must not contain whitespace.

## Sets

```python
CmplSet(name, rank=1)
```

`rank` is the number of entries of each index tuple. It is only needed for sets of tuples. The elements are assigned with `setValues`:

| Set | Call | Elements |
|---|---|---|
| Individual elements | `s.setValues(["bike1", "bike2"])` | `"bike1"`, `"bike2"` |
| Range of integers | `s.setValues(1, 4)` | 1, 2, 3, 4 |
| Range with step | `s.setValues(10, -2, 4)` | 10, 8, 6, 4 |
| Tuples | `r.setValues([(1, "a"), (2, "b")])` | [1,"a"], [2,"b"] |

Elements are integers or strings. A real number is only accepted if it is integral, so `3.0` becomes `3`, but `1.5` leads to an error. A set must have at least one element when it is passed to the model.

The elements are always passed as a Python list. Other sequences have to be converted, for example `s.setValues(list(range(1, 10, 3)))`. NumPy arrays and columns of a pandas DataFrame are converted with `tolist()`.

A set has these attributes:

| Attribute | Meaning |
|---|---|
| `name` | Name of the set in the model |
| `values` | List of all elements, as tuples for sets of tuples |
| `len` | Number of elements |
| `rank` | Rank of the set |

```python file=sets.py
from pyCmpl import *

s = CmplSet("s")
s.setValues(10, -2, 4)
print(s.name, s.values, s.len, s.rank)

routes = CmplSet("routes", 2)
routes.setValues([("p1", "c1"), ("p1", "c2"), ("p2", "c2")])
for plant, center in routes.values:
    print(plant, "->", center)
```

```text output=sets.py
s [10, 8, 6, 4] 4 1
p1 -> c1
p1 -> c2
p2 -> c2
```

## Parameters

```python
CmplParameter(name, set1, set2, ...)
```

The sets have to be in the same order as in the `%data` entry. A parameter without sets is a scalar value. The values are numbers or strings and are assigned with `setValues`. For binary values, 0 and 1 have to be used instead of `False` and `True`.

| Parameter in the model | Python |
|---|---|
| `b` | `b = CmplParameter("b")`<br>`b.setValues(20)` |
| `c[I]` | `c = CmplParameter("c", I)`<br>`c.setValues([1, 2, 3])` |
| `a[I,J]` | `a = CmplParameter("a", I, J)`<br>`a.setValues([[5, 7], [9, 4], [6, 2]])` |
| `d[A]` with `A set[2]` | `d = CmplParameter("d", A)`<br>`d.setValues([3, 2, 6])` |

For a parameter over several sets, the first set belongs to the outer list. In the example `a[I,J]`, there is one inner list for each element of `I`. The number of values must match the number of elements of the sets, otherwise a `CmplException` is raised.

### Values with keys

Instead of a list, a dictionary can be used. The keys are the elements of the set, or tuples of them if the parameter has more than one index:

```python
c.setValues({"bike1": 550, "bike2": 600})
cost.setValues({("p1", "c1"): 3, ("p1", "c2"): 2, ("p2", "c2"): 5})
```

This is often easier to read, and the order of the values has no influence.

### Default value

If most of the values are equal, only the others have to be specified. The second argument of `setValues` is the default value:

```python file=default.py
from pyCmpl import *

I = CmplSet("I")
I.setValues(1, 1000)

a = CmplParameter("a", I)
a.setValues({17: 5, 400: 8}, 0)

print(a.len, a.defaultValue)
```

```text output=default.py
2 0
```

All other 998 elements have the value 0 in the model. `len` is the number of specified values.

### Attributes

| Attribute | Meaning |
|---|---|
| `name` | Name of the parameter in the model |
| `values` | Values as passed to `setValues` |
| `value` | Value of a scalar parameter |
| `setList` | List of the sets of the parameter |
| `rank` | Number of indices, 0 for a scalar parameter |
| `len` | Number of values |
| `defaultValue` | Default value or `None` |

## Passing sets and parameters to the model

```python
m.setSets(products, routes)
m.setParameters(price, cost, capacity)
```

Both methods also accept lists. All sets over which a parameter is defined have to be passed to the model as well, even if the `%data` entry is their only use.

The model keeps a reference to the objects. If the values are changed with `setValues`, the next `solve()` uses the new values. This is useful for solving a model several times:

```cmpl file=mix.cmpl
%data : I set, price[I], capacity

var:
   x[I]: real[0..5];

obj:
   revenue: sum{ i in I : price[i] * x[i] } -> max;

con:
   limit: sum{ i in I : x[i] } <= capacity;
```

```python file=mix.py
from pyCmpl import *

I = CmplSet("I")
I.setValues(["a", "b", "c"])

price = CmplParameter("price", I)
price.setValues({"a": 3, "b": 1, "c": 2})

capacity = CmplParameter("capacity")
capacity.setValues(4)

m = Cmpl("mix.cmpl")
m.setSets(I)
m.setParameters(price, capacity)

for value in [4, 8, 12]:
    capacity.setValues(value)
    m.solve()
    print("capacity", value, "revenue", m.solution.value)
```

```text output=mix.py
capacity 4 revenue 12.0
capacity 8 revenue 21.0
capacity 12 revenue 27.0
```

The same set or parameter can be used in several models.

The sets and parameters are also available as attributes of the model, for example `m.price` or `m.I`.

## Data from pandas

The columns of a DataFrame can be used directly. A row key consisting of two columns becomes a set of tuples:

```python
import pandas as pd

df = pd.read_csv("routes.csv")                  # columns plant, center, cost

routes = CmplSet("routes", 2)
routes.setValues(list(df[["plant", "center"]].itertuples(index=False, name=None)))

cost = CmplParameter("cost", routes)
cost.setValues(df["cost"].tolist())
```

`df.set_index(["plant", "center"])["cost"].to_dict()` creates a dictionary that can also be passed to `setValues`.
