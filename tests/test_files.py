""" CmplMessages, CmplSolutions and the package namespace - no CMPL binary needed """

import json
import subprocess
import sys

import pytest

from pyCmpl import CmplMessages, CmplSolutions, CmplException, CMPL_FAILED

MSG = """{
  "format": "CmplMessages",
  "formatVersion": 2,
  "cmplVersion": "3.0.0",
  "model": "model.cmpl",
  "status": "error",
  "messages": [
    {"type": "error", "module": "compile", "text": "symbol 'y' <is> not \\"defined\\" & more",
     "location": {"file": "model.cmpl", "line": 4, "column": 38}, "locationText": "/a/b/model.cmpl:4.38",
     "related": [{"text": "\u00f6", "location": null, "locationText": ""}]}
  ]
}
"""

SOL = """{
  "format": "CmplSolution",
  "formatVersion": 2,
  "model": {"name": "model.cmpl", "type": "MIP", "variables": 2, "constraints": 1},
  "objective": {"name": "profit", "sense": "max"},
  "solver": {"name": "HIGHS", "message": "INTEGER OPTIMAL"},
  "status": "optimal",
  "display": {"variables": "(all)", "constraints": "(all)"},
  "solutions": [
    {
      "status": "optimal",
      "solverStatus": "INTEGER OPTIMAL",
      "objectiveValue": 6.5,
      "variables": [
        {"name": "x[1,p]", "symbol": "x", "index": [1, "p"], "type": "I", "activity": 3, "lowerBound": 0, "upperBound": null, "marginal": null},
        {"name": "y", "symbol": "y", "index": [], "type": "C", "activity": 0.5, "lowerBound": null, "upperBound": 1, "marginal": null}
      ],
      "constraints": [
        {"name": "cap", "symbol": "cap", "index": [], "type": "L", "activity": 3.5, "lowerBound": null, "upperBound": 4, "marginal": 0.25}
      ]
    }
  ]
}
"""


def test_read_messages():
    m = CmplMessages()
    m.readCmplMessages(MSG)
    assert m.cmplStatus == CMPL_FAILED
    assert len(m.cmplMessageList) == 2
    msg = m.cmplMessageList[0]
    assert (msg.type, msg.module, msg.location) == ("error", "compile", "model.cmpl:4.38")
    assert msg.description == "symbol 'y' <is> not \"defined\" & more"


def test_write_messages(tmp_path):
    m = CmplMessages()
    m.readCmplMessages(MSG)
    f = str(tmp_path / "x.json")
    m.writeCmplMessages(f)
    with open(f, encoding="utf-8") as doc:
        assert json.load(doc) == json.loads(MSG)

    again = CmplMessages(f)
    again.readCmplMessages()
    assert again.cmplMessageList[0].description == m.cmplMessageList[0].description


def test_wrong_message_file(tmp_path):
    f = tmp_path / "x.json"
    for text in ('{"format": "CmplSolution"}', "[]", "", '<?xml version="1.0"?>\n<CmplMessages/>\n'):
        f.write_text(text)
        with pytest.raises(CmplException) as e:
            CmplMessages(str(f)).readCmplMessages()
    assert "needs a CMPL that writes JSON" in e.value.msg


def test_read_solution():
    s = CmplSolutions()
    s.readSolution(SOL)
    assert (s.nrOfVariables, s.nrOfConstraints, s.nrOfSolutions) == (2, 1, 1)
    assert (s.objectiveName, s.objectiveSense, s.solver, s.solverMessage) == ("profit", "max", "HIGHS", "INTEGER OPTIMAL")
    assert s.isIntegerProgram

    sol = s.solution
    assert (sol.idx, sol.status, sol.value) == (0, "INTEGER OPTIMAL", 6.5)
    x, y = sol.variables
    assert (x.name, x.type, x.activity, x.upperBound) == ("x[1,p]", "I", 3, float("inf"))
    assert isinstance(x.activity, int)
    assert (x.symbol, x.index, y.symbol, y.index, y.idx) == ("x", (1, "p"), "y", (), 1)
    assert y.lowerBound == float("-inf") and y.marginal != y.marginal     # NaN
    assert sol.constraints[0].marginal == 0.25


def test_wrong_solution_file():
    for text in (MSG, '{"format": "CmplSolution"}', SOL.replace('"type": "I", ', ""), '<?xml version="1.0"?>\n<CmplSolutions/>\n'):
        with pytest.raises(CmplException):
            CmplSolutions().readSolution(text)


def test_solution_file_in_the_encoding_of_the_system(tmp_path):
    f = tmp_path / "x.json"
    f.write_bytes(SOL.replace("x[1,p]", "x[1,\u00f6]").encode("latin-1"))
    s = CmplSolutions(str(f))
    s.readSolution()
    assert s.solution.variables[0].activity == 3


def test_star_import_keeps_builtins():
    code = ("import builtins\n"
            "from pyCmpl import *\n"
            "assert pow is builtins.pow, 'pow replaced'\n"
            "leaked = [n for n in ('e', 'pi', 'log', 'floor', 'os', 'time', 're', 'subprocess') if n in globals()]\n"
            "assert not leaked, leaked\n"
            "for n in ('Cmpl', 'CmplSet', 'CmplParameter', 'CmplException', 'CmplSolutions', 'CmplMessages',\n"
            "          'SOLVER_OK', 'CMPL_OK', 'CMPL_STATUS_TXT'):\n"
            "    assert n in globals(), n\n")
    from conftest import SRC
    res = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, %r)\n" % SRC + code],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
