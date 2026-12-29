# Data files and Excel

The data do not have to come from Python. A model can also read them from files, and the sources can be combined in one model:

| Source | In the model | In Python |
|---|---|---|
| Sets and parameters of the application | `%data : I set, c[I]` | `m.setSets(I)`, `m.setParameters(c)` |
| CmplData file | `%data : I set, c[I]` | Nothing, or `m.setDataFile("other.cdat")` |
| CmplData file named in the model | `%data other.cdat : I set, c[I]` | Nothing |
| Excel file | `%xlsdata : I set, c[I]` | Nothing, or `m.setXlsDataFile("other.xdat")` |

## CmplData files

If the model contains `%data` without a file name and the application passes no sets and parameters, CMPL reads the file with the same name as the model and the extension `.cdat`. For `production.cmpl`, this is `production.cdat` in the same folder.

`setDataFile` selects another file. In contrast to a file name in the model, a relative path refers to the current working directory of the application. In this way, a model can be solved with different data files:

```cmpl file=production.cmpl
%data : products set, price[products], capacity

var:
   x[products]: real[0..];

obj:
   revenue: sum{ p in products : price[p] * x[p] } -> max;

con:
   limit: sum{ p in products : x[p] } <= capacity;
```

```cdat file=summer.cdat
products set < "bike" "scooter" >
price[products] < 550 320 >
capacity < 40 >
```

```cdat file=winter.cdat
products set < "bike" "sledge" >
price[products] < 420 80 >
capacity < 25 >
```

```python file=seasons.py
from pyCmpl import *

m = Cmpl("production.cmpl")
for season in ["summer", "winter"]:
    m.setDataFile(season + ".cdat")
    m.solve()
    print(season, m.solution.value)
```

```text output=seasons.py
summer 22000.0
winter 10500.0
```

The data of the application take the place of the default CmplData file. A model therefore cannot use `setDataFile` and sets or parameters of the application at the same time. If both are needed, the file has to be named in the model.

The file format is described in the chapter [CmplData](https://github.com/MikeSteglich/Cmpl2/blob/DevCmpl3/doc/manual/10-cmpldata.md) of the CMPL manual.

## Excel files

CMPL reads and writes Excel files itself. This works on macOS, Windows and Linux, and Excel does not have to be installed. The Excel file must not be open in Excel while the model is being solved.

A CmplXlsData file (extension `.xdat`) describes which cells contain the data and which cells receive the solution. The model needs the entry `%xlsdata`:

```cmpl file=production-excel.cmpl
%xlsdata : products set, price[products]
%data : capacity

var:
   x[products]: real[0..];

obj:
   revenue: sum{ p in products : price[p] * x[p] } -> max;

con:
   limit: sum{ p in products : x[p] } <= capacity;
```

In this example, the products and prices come from the Excel file, and the application only passes the capacity:

```python file=production-excel.py
from pyCmpl import *

m = Cmpl("production-excel.cmpl")
m.setXlsDataFile("production.xdat")

capacity = CmplParameter("capacity")
capacity.setValues(40)
m.setParameters(capacity)

m.solve()
print(m.solution.value)
```

```text output=production-excel.py
22000.0
```

The sheet `Products` of the file `production.xlsx` contains the products in the cells A2 to A4 and their prices in B2 to B4. The file `production.xdat` assigns them to the set and the parameter, and names the cells for the solution:

```text file=production.xdat
@source
file < production.xlsx >
sheet < Products >

@input
products set < A2:A4 >
price[products] < B2:B4 >

@output
x[products].activity < C2:C4 >
objValue < E1 >
```

Without `setXlsDataFile`, CMPL uses the file with the same name as the model and the extension `.xdat`. The solution is available in Python in the usual way and is additionally written to the Excel file. The data read from Excel, however, are not available as attributes of the model.

The file format is described in the chapter [CmplXlsData](https://github.com/MikeSteglich/Cmpl2/blob/DevCmpl3/doc/manual/11-xlsdata.md) of the CMPL manual.
