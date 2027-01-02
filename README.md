# pyCmpl

Python API for [CMPL](http://www.coliop.org): sets and parameters are defined in Python, the model in CMPL;
pyCmpl starts the solving process and reads the solution(s) back into the application.

The [manual](doc/manual/README.md) describes how to use pyCmpl. This file is about installation, development and releases.

pyCmpl is a package of its own beside CMPL and Cmpl Studio, and it is used by pyLogisticsLab. This repository is the
single source of pyCmpl.

**This is pyCmpl 4 for CMPL 3, in development on the branch `devCmpl3`.** pyLogisticsLab
uses pyCmpl 3.1.0 (tag `v3.1.0`, branch `main`), see [Changes in pyCmpl 4](#changes-in-pycmpl-4).

## Installation

With CMPL included - a platform wheel (see [Platform wheels](#platform-wheels-with-cmpl)):

```bash
pip install pycmpl-4.0.0-py3-none-macosx_15_0_arm64.whl
pip install pyCmpl --no-index --find-links <page or folder with the wheels>      # pip selects the wheel of the platform
```

Only the Python sources - CMPL is taken from `CMPLHOME`:

```bash
pip install "pyCmpl @ git+https://github.com/MikeSteglich/pyCmpl.git@v3.1.0"      # release for CMPL 2
pip install "pyCmpl @ git+https://github.com/MikeSteglich/pyCmpl.git@devCmpl3"    # this version for CMPL 3
```

For development in several projects at the same time:

```bash
git clone https://github.com/MikeSteglich/pyCmpl.git
pip install -e pyCmpl          # changes are active immediately in every project of this environment
```

## CMPL binaries

pyCmpl looks for the CMPL binary in this order:

1. `$CMPLHOME/bin/cmpl` (`cmpl.exe` on Windows) - the layout of a CMPL installation:
   ```
   $CMPLHOME/
     bin/cmpl, bin/cmpl.opt, bin/modules.opt, bin/solversel.opt, bin/cmplstd.cmpl
     Thirdparty/Highs/highs, ...
   ```
2. `binMac/`, `binWin/` or `binLinux/` in the package - platform wheels and apps that bundle CMPL this way.
   A flat layout, the solver paths in `cmpl.opt` are relative to `cmpl`:
   ```
   binMac/
     cmpl, cmpl.opt (HIGHS Thirdparty/Highs/highs), modules.opt, solversel.opt, cmplstd.cmpl
     Thirdparty/Highs/highs, ...
   ```

The `cmpl` start script of a CMPL installation is not used, it does not accept the arguments of pyCmpl.

pyCmpl passes the data via stdin (`-data-stdin`).

### Platform wheels with CMPL

The wheels for a release are built and tested together with CMPL by `Cmpl2/dist/buildDist.py --wheel`, on GitHub by the
workflow "Desktop builds" of CmplIde. It calls `tools/build_wheel.py`, which copies CMPL into the package and builds a
wheel for one platform (`py3-none-<platform>`). CMPL is an unpacked CMPL package or a flat CMPL runtime. The script runs
on the platform of the wheel:

```bash
python tools/build_wheel.py ../Cmpl                                     # -> dist/pycmpl-...-manylinux_*_x86_64.whl
python tools/build_wheel.py ../pyLogisticsLab/cmplDist/binMac          # -> dist/pycmpl-...-macosx_*_arm64.whl
python tools\build_wheel.py ..\pyLogisticsLab\cmplDist\binWin          # on Windows -> win_amd64
```

- Only the runtime is copied: `cmpl`, the `*.opt` files, `cmplstd.cmpl`, `gurobiCmpl`, the MinGW DLLs and
  the `Thirdparty` directories of the solvers in `cmpl.opt` - no IDE or Qt files.
- The platform tag comes from the binaries. On macOS it is the highest deployment target of `cmpl`
  and the solvers (e.g. HiGHS built for macOS 15 -> `macosx_15_0_arm64`), so build CMPL with
  `MACOSX_DEPLOYMENT_TARGET=11.0`. `--plat-name` overrides the tag.
- The license of CMPL (GPLv3) is added as `LICENSE-CMPL` (from the CMPL directory or `../CMPL2/LICENSE`).
- `pyCmpl/binMac` etc. exist only while the wheel is built; without them `pip install`
  builds a pure wheel (`py3-none-any`) as before.
- On Linux the tag names the oldest version of glibc with which the binaries work, e.g. `manylinux_2_35_x86_64`.

## Data

There are three sources of data, they can be combined in one model:

| Source | In the model | In Python |
|---|---|---|
| sets and parameters of the application | `%data : I set, c[I]` | `m.setSets(I)`, `m.setParameters(c)` |
| CmplData file | `%data : I set, c[I]` | nothing for `<model>.cdat`, `m.setDataFile("other.cdat")` for another file |
| Excel file | `%xlsdata : I set, c[I]` | nothing for `<model>.xdat`, `m.setXlsDataFile("other.xdat")` for another file |

- `setDataFile` can't be used together with sets and parameters of the application, both are the data of `%data`
  without a file name. A file that is named in the model (`%data file.cdat : ...`) is always possible.
- cmpl reads the Excel file of the CmplXlsData file and writes the solution to it - on all systems and without Excel.
  The Excel file must not be open in Excel. The values are not available as attributes of the `Cmpl` object, only
  the solution is.
- Data, messages and solutions are UTF-8.

## CMPL server

```python
m.connect()                             # solve() uses the default server, or
m.connect("https://cmpl.example.org")   # solve() uses this server
m.solve()
m.disconnect()                          # solve() runs locally again
```

cmpl communicates with the server (options `-onServer` and `-url`), pyCmpl only passes the URL. `connect` raises a
`CmplException` if the installed cmpl does not have the option.

cmpl takes the API key from the environment variable `CMPL_API_KEY` or from `~/.cmpl3/servers`, where
`cmpl -url <server> -save-key` stores it once per server. The first stored server is the default server,
`cmpl -url <server> -default-server` changes it. The key is not an argument of pyCmpl, so that it does not end up
in scripts.

`cancel()` also ends the problem on the server. On Windows cmpl can't inform the server, it ends the problem itself
after some time.

## Changes in pyCmpl 4

- CMPL 3 is required.
- Solution and messages are read as JSON. `saveSolution` and `saveCmplMessageFile` write these files, by default
  `<model>.solution.json` and `<model>.messages.json`; the former XML files are available with
  `m.setOption("-solution-xml <file>")` and `m.setOption("-cmsg-xml <file>")`.
- Elements of a solution also have the properties `symbol` (name without index) and `index` (tuple). Values are exact,
  before they had 6 significant digits. `solverMessage` also contains the reason if there is no solution.
- Excel data are read and written by cmpl. xlwings and Microsoft Excel are not needed any more, Linux is supported.
  The model has to use `%xlsdata` instead of `%data` for these data.
- `setDataFile` has an effect, it was ignored before.
- `connect` passes the URL to cmpl, without URL the default server is used. The former CmplServer and CmplGrid (XML-RPC) are not supported any more.
- Removed from `Cmpl`: `send`, `knock`, `retrieve`, `dump`, `load`, `jobId`, `setRunMode`, `setRefreshTime`,
  `refreshTime`, `setMaxServerQueuingTime`, `maxServerQueuingTime`, `setMaxServerTries`, `maxServerTries`
  and the argument `cmplArgs` of the constructor.
- Removed: `CmplXlsData`, `CmplInstance`, `CmplArgs`, `supportsDataStdin` and the constants of the run modes,
  of CmplServer and of CmplGrid.

## Cancelling

`Cmpl.cancel()`, cleanup after errors and interrupts (e.g. Ctrl+C) stop the whole process tree -
cmpl and the solver it has started (e.g. HiGHS). Before 2.1.0 only cmpl was stopped and the solver kept running.

## Changing pyCmpl

This repository is the only place where pyCmpl is changed. The other copies are generated from it:

| Location | What it is | How it is updated |
|---|---|---|
| `pyCmpl/` (this repository) | the sources | edited here |
| pyLogisticsLab | dependency in `requirements.txt` (git tag), also used by its distributions (`dist/`) | new tag in `requirements.txt` |
| wheels with CMPL | built from a tag or branch | `Cmpl2/dist/buildDist.py --wheel` (`PYCMPL_DEFAULT`, `--pycmpl`) |

The steps below assume this layout of the working copies:

```
Projekte/
  pyCmpl/            this repository
  pyLogisticsLab/
  Cmpl2/             CMPL, build of the packages and wheels (dist/buildDist.py)
  CmplIde/
```

### 1. Development

Install this working copy in editable mode in the environment of the project you are testing with,
changes are active immediately, without reinstalling, even if the project depends on a tag.
The conda environment `pyLogisticsLab` uses the working copy of `main` (pyCmpl 3) this way: use another clone
and another environment for pyCmpl 4.

```bash
pip install -e ../pyCmpl
python -c "import pyCmpl; print(pyCmpl.__version__, pyCmpl.__file__)"   # must show this repository
```

The tests need a CMPL installation, those for Excel files also `openpyxl`:

```bash
CMPLHOME=<CMPL installation> python -m pytest
```

The tests with a CMPL server run if its address is given: `PYCMPL_TEST_URL=http://localhost:8765 CMPL_API_KEY=<key>`.

Test the change in the projects that use pyCmpl, e.g. `tests/pyCmpl/find*.py` in pyLogisticsLab.

### 2. Release

1. Increase the version in **three** places: `pyproject.toml`, `pyCmpl/__init__.py` and `pyCmpl/Cmpl.py` (`__version__`).
2. Add an entry to the version list below.
3. Commit, tag and push:
   ```bash
   git commit -am "pyCmpl 3.0.1: ..."
   git tag -a v3.0.1 -m "pyCmpl 3.0.1"
   git push && git push origin v3.0.1
   ```
4. Set the new tag as `PYCMPL_DEFAULT` in `Cmpl2/dist/buildDist.py`, build the platform wheels and publish them, e.g. as
   assets of the GitHub release - with `--find-links` pip selects the right one.

### 3. Update the projects

- **pyLogisticsLab:** set the new tag in `requirements.txt`
  (`pyCmpl @ git+https://github.com/MikeSteglich/pyCmpl.git@v3.0.1`) and commit it.
  With the editable install from step 1 nothing has to be reinstalled locally;
  other machines and the server run `pip install -r requirements.txt`.
- **Wheels with CMPL** (in Cmpl2): with `PYCMPL_DEFAULT`, or with a working copy, e.g. before a release:
  ```bash
  python3 dist/buildDist.py --no-ide --wheel
  python3 dist/buildDist.py --no-ide --wheel --pycmpl ../pyCmpl
  ```

## Versions

Releases are git tags (`vX.Y.Z`); projects should depend on a tag, not on `main`.

## License

LGPL-3.0-or-later, see `LICENSE`. The GNU General Public License, which the LGPL refers to, is in `LICENSE-GPL`.
The wheels also contain CMPL under the GPL-3.0 (`LICENSE-CMPL`).
