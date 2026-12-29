# Solving models

## Creating and solving a model

```python
m = Cmpl("production.cmpl")
m.solve()
```

The constructor raises a `CmplException` if the file does not exist or if CMPL is not found. `solve()` starts CMPL and the solver and waits until both have finished. A model can be solved any number of times, for example with other data or options.

pyCMPL uses a temporary folder for its own files. No files are created in the folder of the model. The solvers may write their log files, such as `Highs.log`, to the current working directory.

## Options

`setOption` passes an option to CMPL. All options of the [command line](https://github.com/MikeSteglich/Cmpl2/blob/DevCmpl3/doc/manual/12-command-line.md) can be used:

```python
m.setOption("-solver scip")
m.setOption("-opt highs time_limit=60")
m.setOption("-display nonZeros")
```

`setOption` returns a number that can be used to remove the option again:

```python
relaxed = m.setOption("-int-relax")
m.solve()
m.delOption(relaxed)
m.solve()
```

`delOptions()` removes all options. The text of an option is separated at each space. A file name that is part of an option must therefore not contain any spaces.

Options can also be specified in the header of the CMPL file. `-solver` in the application takes precedence over `%solver` in the header.

## Output of CMPL and the solver

By default, CMPL and the solver work without any output. `setOutput(True)` shows it, which is useful for finding errors and for models that need a long time. Each line starts with the name of the model. The second argument replaces this text:

```python
m.setOutput(True)
m.setOutput(True, "my model: ")
```

The output of `echo` in the model is also only shown in this case.

## Status after solving

`solve()` only raises an exception if the model could not be processed, for example because of a syntax error. A model that has no feasible solution is not an error in this sense. The application should therefore check the status before it uses the solution:

```cmpl file=limits.cmpl
%data : minimum

var:
   x: real[0..];
   y: real[0..];

obj:
   total: x + 2 * y -> max;

con:
   upper: x + y <= 10;
   lower: x >= minimum;
```

```python file=status.py
from pyCmpl import *

minimum = CmplParameter("minimum")
minimum.setValues(4)

m = Cmpl("limits.cmpl")
m.setParameters(minimum)

for value in [4, 12]:
    minimum.setValues(value)
    m.solve()
    if m.solverStatus == SOLVER_OK:
        print(value, m.solution.status, m.solution.value)
    else:
        print(value, "no solution:", m.solverMessage)
```

```text output=status.py
4 OPTIMAL 16.0
12 no solution: Infeasible
```

| Attribute | Values | Meaning |
|---|---|---|
| `cmplStatus` | `CMPL_UNKNOWN` | The model has not been solved yet |
| | `CMPL_OK` | CMPL has processed the model without messages |
| | `CMPL_WARNINGS` | There are warnings, see `cmplMessages` |
| | `CMPL_FAILED` | The model contains errors, see `cmplMessages` |
| `solverStatus` | `SOLVER_OK` | There is at least one solution |
| | `SOLVER_FAILED` | There is no solution, or the model has not been solved yet |
| `solverMessage` | Text | Message of the solver, for example the reason why there is no solution |

`cmplStatusText` and `solverStatusText` contain the names of the constants as text.

## Errors and warnings

pyCMPL raises a `CmplException` if

- the arguments of a method are not valid, for example if the number of values of a parameter does not match its sets,
- the CMPL file contains an error, or
- a solution is requested although there is none.

`str(e)` or `e.msg` contain the text. If the error is in the CMPL file, the text also names the location. The individual messages are available in `cmplMessages`:

```cmpl file=wrong.cmpl
var:
   x: real[0..5];

obj:
   x -> max;

con:
   x + z <= 3;
```

```python file=errors.py
from pyCmpl import *

m = Cmpl("wrong.cmpl")
try:
    m.solve()
except CmplException:
    for message in m.cmplMessages:
        print(message.type, "|", message.location, "|", message.description)
```

```text output=errors.py
error | wrong.cmpl:8.8, called from: command line:$1 | symbol 'z' is not defined
```

The location consists of the file name, the line and the columns. Warnings do not raise an exception. They can be read in the same way after `solve()` if `cmplStatus` is `CMPL_WARNINGS`.

`saveCmplMessageFile()` writes the messages to a JSON file, by default to `<model>.messages.json`.

## Solving in the background

`Cmpl` is a Python thread. `start()` solves the model in the background, and `join()` waits for the end. In the meantime, the application can carry out other tasks, or solve several models in parallel:

```python
models = [Cmpl("a.cmpl"), Cmpl("b.cmpl")]
for m in models:
    m.start()
for m in models:
    m.join()
```

- `is_alive()` shows whether the model is still being solved.
- `start()` can only be called once for each object. This is a rule of Python threads. For a further run, a new `Cmpl` object is needed.
- An error in a thread does not raise an exception in the application. pyCMPL writes it to the standard error output. After `join()`, the application should check `cmplStatus` and `solverStatus`.

[Several models in parallel](06-examples.md#several-models-in-parallel) shows a complete example.

`cancel()` stops a model that is being solved in the background. CMPL and the solver are both terminated:

```python
m.start()
m.join(30)              # waits for a maximum of 30 seconds
if m.is_alive():
    m.cancel()
    m.join()
```

After `cancel()`, there is no solution. If the best solution found so far is needed, a time limit for the solver is the better choice, see [Options](#options). If the application is interrupted with Ctrl+C, CMPL and the solver are stopped as well.

## Solving on a CMPL server

A model can be solved on a CMPL server instead of on the own computer:

```python
m.connect("https://cmpl.example.org")
m.solve()
m.disconnect()
```

After `connect`, `solve()` and `start()` use the server, until `disconnect()` is called. Nothing else changes for the application. CMPL generates the model on the server, and the solution is available in the usual way.

Without an address, `connect()` uses the default server of CMPL.

The server needs an API key. It is not specified in the script, so that it cannot be passed on by mistake. CMPL takes it from the environment variable `CMPL_API_KEY` or from its settings. The following command asks for the key and stores it once for each server:

```bash
cmpl -url https://cmpl.example.org -save-key
```

The first stored server becomes the default server. Further information can be found in the chapter [CMPL server](https://github.com/MikeSteglich/Cmpl2/blob/DevCmpl3/doc/manual/14-server.md) of the CMPL manual.

`cancel()` also ends the model on the server. On Windows, the server only ends it after some time.
