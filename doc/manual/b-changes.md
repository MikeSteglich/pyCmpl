# Changes from pyCMPL 3

pyCMPL 4 belongs to CMPL 3. Most scripts can be used without changes. They have to be adapted if they use a CMPLServer, Excel data or one of the removed methods.

## New

- **CMPL server:** `connect` uses the new CMPL server. Without an address, it uses the default server. `solve()` and `start()` then work in the same way as on the own computer.
- **Excel:** CMPL reads and writes Excel files itself. Neither Microsoft Excel nor the package xlwings is needed, and Linux is supported.
- **Solution:** Variables and constraints also have the attributes `symbol` and `index`. All values are exact. Before, they had only 6 significant digits.
- **Reason for a missing solution:** `solverMessage` names the reason, for example that the model is infeasible.
- **Data files:** `setDataFile` had no effect in pyCMPL 3 and now selects the CmplData file.

## What has to be adapted

| pyCMPL 3 | pyCMPL 4 |
|---|---|
| `%data` for data from Excel | `%xlsdata` in the model, see [Excel files](03-data-files.md#excel-files) |
| `CmplXlsData` | Not needed any more, `setXlsDataFile` is sufficient |
| `connect` with the address of a CMPLServer or CMPLGrid | Address of a new CMPL server and an API key, see [Solving on a CMPL server](04-solving.md#solving-on-a-cmpl-server) |
| `send`, `knock`, `retrieve` | `start`, `is_alive`, `join`, see [Solving in the background](04-solving.md#solving-in-the-background) |
| `isAlive` | `is_alive` |
| `saveSolution` and `saveCmplMessageFile` write XML files | They write JSON files. The options `-solution-xml <file>` and `-cmsg-xml <file>` still create XML files. |

The following have been removed without a replacement: `dump`, `load`, `jobId`, `setRunMode`, `setRefreshTime`, `refreshTime`, `setMaxServerQueuingTime`, `maxServerQueuingTime`, `setMaxServerTries`, `maxServerTries`, the argument `cmplArgs` of the constructor, `CmplInstance`, `CmplArgs`, `supportsDataStdin`, and the constants for the CMPLServer and CMPLGrid.

[Changes from CMPL 2](https://github.com/MikeSteglich/Cmpl2/blob/DevCmpl3/doc/manual/c-changes.md) in the CMPL manual describes the changes in the modelling language.
