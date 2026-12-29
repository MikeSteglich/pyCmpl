# Reference

`from pyCmpl import *` imports all classes and constants described here. Attributes can only be read, unless stated otherwise.

## CmplSet

| Method | Description |
|---|---|
| `CmplSet(name, rank=1)` | Creates a set. `name` is the name in the CMPL model, `rank` the number of entries of each index tuple. |
| `setValues(list)` | Assigns individual elements, or tuples if `rank` is greater than 1 |
| `setValues(start, end)` | Assigns the integers from `start` to `end` |
| `setValues(start, step, end)` | Assigns the integers from `start` to `end` with the step `step`, which can be negative |
| `count()` | Number of elements |

| Attribute | Type | Description |
|---|---|---|
| `name` | `str` | Name of the set |
| `values` | `list` | All elements |
| `valueList` | `list` | Values as passed to `setValues` |
| `len` | `int` | Number of elements |
| `rank` | `int` | Rank |
| `type` | `int` | 0: individual elements, 1: tuples, 2: range, 3: range with step |

See [Sets](02-sets-parameters.md#sets).

## CmplParameter

| Method | Description |
|---|---|
| `CmplParameter(name, set1, set2, ...)` | Creates a parameter over the specified sets, or a scalar parameter without sets. The sets can also be passed as a list. |
| `setValues(value)` | Assigns the value of a scalar parameter |
| `setValues(list)` | Assigns all values in the order of the sets, as a nested list for several sets |
| `setValues(dict)` | Assigns all values with their indices as keys |
| `setValues(dict, defaultVal)` | Assigns some of the values. All others have the value `defaultVal`. |

| Attribute | Type | Description |
|---|---|---|
| `name` | `str` | Name of the parameter |
| `values` | `list` or `dict` | Values as passed to `setValues` |
| `value` | number or `str` | Value of a scalar parameter |
| `setList` | `list` | Sets of the parameter |
| `rank` | `int` | Number of indices, 0 for a scalar parameter |
| `len` | `int` | Number of values |
| `defaultValue` | number, `str` or `None` | Default value |

See [Parameters](02-sets-parameters.md#parameters).

## Cmpl

`Cmpl` is derived from `threading.Thread`. The methods `start`, `join` and `is_alive` are therefore also available.

### Model and data

| Method | Description |
|---|---|
| `Cmpl(model)` | Creates a model. `model` is the name of the CMPL file. |
| `setSet(set)`, `setSets(set1, set2, ...)` | Passes sets to the model. `setSets` also accepts lists. |
| `setParameter(p)`, `setParameters(p1, p2, ...)` | Passes parameters to the model. `setParameters` also accepts lists. |
| `setDataFile(file)` | Selects the CmplData file for `%data` without a file name. `None` restores the default. |
| `setXlsDataFile(file)` | Selects the CmplXlsData file for `%xlsdata` without a file name. `None` restores the default. |

| Attribute | Type | Description |
|---|---|---|
| `modelName` | `str` | Name of the CMPL file |
| `problem` | `str` | Name of the CMPL file without extension |

### Options and output

| Method | Description |
|---|---|
| `setOption(option)` | Adds an option of the command line and returns its number |
| `delOption(number)` | Removes an option |
| `delOptions()` | Removes all options |
| `setOptionsList(dict)` | Replaces all options. The keys of the dictionary are the numbers, the values are the options. |
| `setOutput(ok, lStr=None)` | Shows the output of CMPL and the solver (`True`) or hides it (`False`). `lStr` is the text at the start of each line. |
| `debug(mode=True)` | Keeps the temporary files after solving until Enter is pressed |

`isDebug` shows whether `debug` is switched on.

### Solving

| Method | Description |
|---|---|
| `solve()` | Solves the model and waits for the result |
| `start()` | Solves the model in a separate thread. Only possible once for each object. |
| `join(timeout=None)` | Waits until the thread has finished |
| `is_alive()` | Shows whether the thread is still running |
| `cancel()` | Stops CMPL and the solver |
| `connect(url=None)` | Uses a CMPL server for the following runs, without an address the default server |
| `disconnect()` | Solves the model locally again |

| Attribute | Type | Description |
|---|---|---|
| `cmplStatus` | `int` | [Status](#constants) of CMPL |
| `cmplStatusText` | `str` | Status of CMPL as text |
| `solverStatus` | `int` | `SOLVER_OK` or `SOLVER_FAILED` |
| `solverStatusText` | `str` | Status of the solver as text |
| `cmplMessages` | `list` | Errors and warnings of CMPL, see [CmplMsg](#cmplmsg) |

### Solution

| Attribute | Type | Description |
|---|---|---|
| `solution` | [CmplSolution](#cmplsolution) | First solution |
| `solutionPool` | `list` | All solutions |
| `nrOfSolutions` | `int` | Number of solutions |
| `nrOfVariables` | `int` | Number of variables |
| `nrOfConstraints` | `int` | Number of constraints |
| `objectiveName` | `str` | Name of the objective function |
| `objectiveSense` | `str` | `min` or `max` |
| `solver` | `str` | Name of the solver |
| `solverMessage` | `str` | Message of the solver |
| `varDisplayOptions`, `conDisplayOptions` | `str` | Selection of the variables and constraints by `-display` |

These attributes raise a `CmplException` if the model has not been solved. `solution` and `solutionPool` also do so if there is no solution.

| Method | Description |
|---|---|
| `getVarByName(name, solNr=0)` | Variable with this name, or a list of variables if the name has indices |
| `getConByName(name, solNr=0)` | The same for constraints |
| `varByName(solNr=0)`, `conByName(solNr=0)` | Makes the variables or constraints of a solution available as attributes of the model. After `solve()`, this is the first solution. |
| `solutionReport(fileName=None)` | Writes a report to the console or to a file |
| `saveSolutionAscii(solFileName=None)` | Writes the report to a file, by default `<model>.sol` |
| `saveSolutionCsv(solFileName=None)` | Writes a CSV file, by default `<model>.csv` |
| `saveSolution(solFileName=None)` | Writes a JSON file, by default `<model>.solution.json` |
| `saveCmplMessageFile(msgFileName=None)` | Writes the messages to a JSON file, by default `<model>.messages.json` |

See [Solutions](05-solutions.md).

## CmplSolution

| Attribute | Type | Description |
|---|---|---|
| `idx` | `int` | Number of the solution, starting with 0 |
| `status` | `str` | Status reported by the solver |
| `value` | `float` | Value of the objective function, `nan` if there is none |
| `variables` | `list` | Variables, see [CmplSolElement](#cmplsolelement) |
| `constraints` | `list` | Constraints, see [CmplSolElement](#cmplsolelement) |

## CmplSolElement

A variable or a constraint of a solution.

| Attribute | Type | Description |
|---|---|---|
| `idx` | `int` | Position in the list, starting with 0 |
| `name` | `str` | Name with index |
| `symbol` | `str` | Name without index |
| `index` | `tuple` | Index, an empty tuple if there is none |
| `type` | `str` | Variables: `C`, `I`, `B`. Constraints: `L`, `G`, `E`. |
| `activity` | `float` or `int` | Value, `int` for integer and binary variables |
| `lowerBound`, `upperBound` | `float` | Bounds, `-inf` or `inf` if there is none |
| `marginal` | `float` | Marginal value, `nan` if there is none |

## CmplMsg

A message of CMPL.

| Attribute | Type | Description |
|---|---|---|
| `type` | `str` | `error` or `warning` |
| `location` | `str` | Location in the CMPL file |
| `module` | `str` | Part of CMPL that has created the message |
| `description` | `str` | Text of the message |

## CmplException

Is raised for all errors. `msg` and `str(e)` contain the text. For errors in the CMPL file, the text includes the messages of CMPL.

## Constants

| Constant | Value | Meaning |
|---|---|---|
| `CMPL_UNKNOWN` | 0 | Not solved yet |
| `CMPL_OK` | 1 | No messages |
| `CMPL_WARNINGS` | 2 | There are warnings |
| `CMPL_FAILED` | 3 | There are errors |
| `SOLVER_OK` | 4 | There is at least one solution |
| `SOLVER_FAILED` | 5 | There is no solution |

## Functions

| Function | Description |
|---|---|
| `cmplBinary()` | Path of the CMPL program that pyCMPL uses. Raises a `CmplException` if it is not found. |
| `supportsUrl(cmplBin)` | Shows whether this CMPL program can use a CMPL server |
