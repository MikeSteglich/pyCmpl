# pyCMPL 4 manual

**Draft.**

pyCMPL is the Python interface of CMPL. This manual describes pyCMPL 4, which requires CMPL 3. The modelling language itself is described in the [CMPL 3 manual](https://github.com/MikeSteglich/Cmpl2/blob/DevCmpl3/doc/manual/README.md).

1. [Introduction](01-introduction.md)
2. [Sets and parameters](02-sets-parameters.md)
3. [Data files and Excel](03-data-files.md)
4. [Solving models](04-solving.md)
5. [Solutions](05-solutions.md)
6. [Examples](06-examples.md)

Appendix

- A. [Reference](a-reference.md)
- B. [Changes from pyCMPL 3](b-changes.md)

## Working on the manual

`tools/check_examples.py` runs all examples of the manual and compares their output, `--update` replaces the output in the manual. It needs a CMPL installation:

```bash
CMPLHOME=<CMPL installation> python doc/manual/tools/check_examples.py
```

The HTML and PDF versions are created with the tool of the CMPL manual (repository Cmpl2, needs pandoc and Chrome):

```bash
python <Cmpl2>/doc/manual/tools/build_manual.py --source doc/manual --title "pyCMPL 4 manual" --pdf <chrome> build
```
