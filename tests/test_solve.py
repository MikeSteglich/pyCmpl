""" solving with the CMPL binary (CMPLHOME or bundled), the tests are skipped without it """

import json
import os
import random
import subprocess
import time

import pytest

from pyCmpl import (Cmpl, CmplSet, CmplParameter, CmplException,
                    SOLVER_OK, SOLVER_FAILED, CMPL_OK, CMPL_FAILED, CMPL_UNKNOWN)

from conftest import LP_MODEL

pytestmark = pytest.mark.usefixtures("cmplAvailable", "workDir")


def lpModel(modelFile, I=(1, 2, 3), c=(3, 1, 2), b=10, model=LP_MODEL, name="model.cmpl"):
    m = Cmpl(modelFile(model, name))
    s = CmplSet("I")
    s.setValues(list(I))
    pc = CmplParameter("c", s)
    pc.setValues(list(c))
    pb = CmplParameter("b")
    pb.setValues(b)
    m.setSets(s)
    m.setParameters(pc, pb)
    return m


def test_lp_solution(modelFile):
    m = lpModel(modelFile)
    m.solve()

    assert m.solverStatus == SOLVER_OK
    assert m.cmplStatus == CMPL_OK
    assert m.solution.status == "OPTIMAL"
    assert m.solution.value == 30
    assert m.nrOfSolutions == 1 and len(m.solutionPool) == 1
    assert m.nrOfVariables == 3 and m.nrOfConstraints == 1
    assert m.objectiveName == "profit" and m.objectiveSense == "max"

    assert [v.activity for v in m.solution.variables] == [10, 0, 0]
    assert m.x[1].activity == 10 and m.x[3].activity == 0
    assert m.cap.activity == 10 and m.cap.upperBound == 10
    assert [v.name for v in m.getVarByName("x")] == ["x[1]", "x[2]", "x[3]"]
    assert m.getConByName("cap").activity == 10


def test_status_before_solve(modelFile):
    m = lpModel(modelFile)
    assert m.cmplStatus == CMPL_UNKNOWN
    assert m.solverStatus == SOLVER_FAILED


def test_no_solution_before_solve(modelFile):
    m = lpModel(modelFile)
    for method, args in ((m.getVarByName, ["x"]), (m.getConByName, ["cap"]), (m.solutionReport, []), (m.saveSolution, []),
                         (m.saveSolutionAscii, []), (m.saveSolutionCsv, []), (m.saveCmplMessageFile, [])):
        with pytest.raises(CmplException):
            method(*args)
    m.varByName()


def test_repeated_solve(modelFile):
    m = lpModel(modelFile)
    m.solve()
    m.solve()
    assert m.solution.value == 30


def test_parameters_as_dict(modelFile):
    m = Cmpl(modelFile(LP_MODEL))
    s = CmplSet("I")
    s.setValues([1, 2, 3])
    dense = CmplParameter("c", s)
    dense.setValues({1: 3, 2: 1, 3: 2})
    b = CmplParameter("b")
    b.setValues(10)
    m.setSets(s)
    m.setParameters(dense, b)
    m.solve()
    assert m.solution.value == 30

    sparse = CmplParameter("c", s)
    sparse.setValues({2: 5}, 0)
    m2 = Cmpl(m.modelName)
    m2.setSets(s)
    m2.setParameters(sparse, b)
    m2.solve()
    assert m2.solution.value == 50 and m2.x[2].activity == 10


INDEX_MODEL = """%data : S set, A set[2]
variables:
  x[S]: real[0..1];
  y[A]: integer[0..2];
  z: binary;
objectives:
  sum{ i in S: x[i] } + sum{ [i,j] in A: y[i,j] } + z -> max;
constraints:
  cap: sum{ i in S: x[i] } <= 1;
  { i in S: k[i]: x[i] <= 1; }
"""


def test_index_keys(modelFile):
    """ the keys of m.x[...] must stay as they are - pyLogisticsLab uses m.x[(i,j)].activity """
    m = Cmpl(modelFile(INDEX_MODEL))
    S = CmplSet("S")
    S.setValues(["a", "bc", 3, -4])
    A = CmplSet("A", 2)
    A.setValues([(1, "p"), (2, "q")])
    m.setSets(S, A)
    m.solve()

    assert set(m.x.keys()) == {"a", "bc", 3, -4}
    assert set(m.y.keys()) == {(1, "p"), (2, "q")}
    assert m.y[(1, "p")].activity == 2 and isinstance(m.y[(1, "p")].activity, int)
    assert m.z.activity == 1
    assert m.k["a"].type == "L"
    assert m.solution.value == 6


def test_numpy_values(modelFile):
    """ numpy integers and floats, e.g. from pandas - they must stay numbers, the model uses x[1] """
    np = pytest.importorskip("numpy")
    model = LP_MODEL + "  first: x[1] <= 4;\n"
    m = lpModel(modelFile, I=list(np.array([1, 2, 3])), c=list(np.array([3.0, 1.0, 2.0])), b=np.int64(10), model=model)
    m.solve()
    assert m.solution.value == 24
    assert set(m.x.keys()) == {1, 2, 3}


def test_float_set_elements(modelFile):
    m = lpModel(modelFile, I=(1.0, 2.0, 3.0))   # e.g. from Excel
    m.solve()
    assert m.solution.value == 30

    with pytest.raises(CmplException):
        lpModel(modelFile, I=(1.5, 2.5, 3.5)).solve()


def test_options(modelFile):
    m = lpModel(modelFile)
    a = m.setOption("-a")
    b = m.setOption("-b")
    m.delOption(a)
    c = m.setOption("-c")
    assert c != b

    m.delOptions()
    m.setOption("-solver highs")
    m.solve()
    assert m.solver.upper() == "HIGHS"


def test_name_of_model_element_does_not_replace_method(modelFile):
    m = Cmpl(modelFile("variables: cancel: real[0..5];\nobjectives: cancel -> max;\nconstraints: c: cancel <= 5;\n"))
    m.solve()
    assert callable(m.cancel)
    assert m.getVarByName("cancel").activity == 5


def test_save_solution_files(modelFile, tmp_path):
    m = lpModel(modelFile)
    m.solve()

    for f in ("a.json", "b.json"):
        m.saveSolution(str(tmp_path / f))
        doc = json.loads((tmp_path / f).read_text(encoding="utf-8"))
        assert doc["model"]["name"].endswith("model.cmpl") and os.path.isabs(doc["model"]["name"])
        assert len(doc["solutions"][0]["variables"]) == 3

    m.saveSolutionAscii(str(tmp_path / "s.sol"))
    assert "Objective value" in (tmp_path / "s.sol").read_text()

    m.saveSolutionCsv()
    base = os.path.splitext(m.modelName)[0]
    m.saveSolution()
    m.saveCmplMessageFile()
    assert os.path.isfile(base + ".solution.json") and os.path.isfile(base + ".messages.json")
    assert os.path.isfile(base + ".csv")
    assert "Objective value;30" in open(base + ".csv").read()


def test_model_error(modelFile, tmp_path):
    m = lpModel(modelFile, model=LP_MODEL.replace("<= b;", "<= b + y;"), name="bad.cmpl")
    with pytest.raises(CmplException) as e:
        m.solve()
    assert "symbol 'y' is not defined" in e.value.msg
    assert m.cmplStatus == CMPL_FAILED

    msg = m.cmplMessages[0]
    assert msg.location.startswith("bad.cmpl:")
    assert "symbol 'y' is not defined" in msg.description

    m.saveCmplMessageFile(str(tmp_path / "bad.json"))
    doc = json.loads((tmp_path / "bad.json").read_text(encoding="utf-8"))
    assert "symbol 'y' is not defined" in doc["messages"][0]["text"]


def test_no_files_in_model_directory(modelFile):
    m = lpModel(modelFile)
    modelDir = os.path.dirname(m.modelName)
    m.solve()
    assert os.listdir(modelDir) == ["model.cmpl"]


def test_umlauts(modelFile):
    """ data, messages and solution are UTF-8, independent of the encoding of the system """
    model = LP_MODEL + '  first: x["K\u00f6ln"] <= 4;\n'
    m = lpModel(lambda text, name: _utf8File(modelFile, text, name), I=("K\u00f6ln", "b", "c"), model=model)
    m.solve()
    assert m.solution.value == 24
    assert m.x["K\u00f6ln"].activity == 4


def _utf8File(modelFile, text, name):
    f = modelFile("", name)
    with open(f, "w", encoding="utf-8") as out:
        out.write(text)
    return f


def test_data_file(modelFile, workDir):
    """ setDataFile: relative to the working directory, not to the model """
    (workDir / "other.cdat").write_text("%I set < 1 2 3 >\n%c[I] < 3 1 2 >\n%b < 20 >\n")
    m = Cmpl(modelFile(LP_MODEL))
    m.setDataFile("other.cdat")
    m.solve()
    assert m.solution.value == 60

    b = CmplParameter("b")
    b.setValues(10)
    m.setParameters(b)
    with pytest.raises(CmplException):      # two sources for the same data
        m.solve()


def test_missing_data_file(modelFile):
    m = Cmpl(modelFile(LP_MODEL))
    with pytest.raises(CmplException):
        m.setDataFile("missing.cdat")
    with pytest.raises(CmplException):
        m.setXlsDataFile("missing.xdat")


def test_quadratic_model(modelFile):
    """ cmpl selects SCIP for quadratic models, without SCIP HiGHS can't solve it """
    m = Cmpl(modelFile("variables: x: real[0..10]; y: real[0..10];\n"
                       "objectives: z: x*y -> max;\nconstraints: c: x + y <= 8;\n"))
    m.solve()
    if m.solver.upper() != "SCIP":
        pytest.skip("SCIP is not installed")
    assert m.solution.value == pytest.approx(16, abs=1e-4)
    assert m.x.activity == pytest.approx(4, abs=1e-2)


# integer program that runs for a long time: market split
SLOW_MODEL = """%data : I set, J set, a[I,J], d[I]
variables:
  x[J]: binary; s[I]: real[0..]; t[I]: real[0..];
objectives:
  slack: sum{ i in I: s[i] + t[i] } -> min;
constraints:
  { i in I: r[i]: sum{ j in J: a[i,j]*x[j] } + s[i] - t[i] = d[i]; }
"""


def slowModel(modelFile):
    rnd = random.Random(1)
    values = [[rnd.randrange(100) for _ in range(40)] for _ in range(5)]
    I, J = CmplSet("I"), CmplSet("J")
    I.setValues(1, 5)
    J.setValues(1, 40)
    a, d = CmplParameter("a", I, J), CmplParameter("d", I)
    a.setValues(values)
    d.setValues([sum(row) // 2 for row in values])

    m = Cmpl(modelFile(SLOW_MODEL))
    m.setSets(I, J)
    m.setParameters(a, d)
    m.setOption("-solver highs")
    return m


@pytest.mark.skipif(os.name == "nt", reason="uses ps")
def test_cancel_stops_cmpl_and_solver(modelFile):
    def children():
        """ running (not defunct) descendants of this process """
        table = {}
        for line in subprocess.run(["ps", "-A", "-o", "pid=,ppid=,stat=,comm="], capture_output=True, text=True).stdout.splitlines():
            pid, ppid, stat, comm = line.split(None, 3)
            table.setdefault(ppid, []).append((pid, stat, comm))
        found, todo = [], [str(os.getpid())]
        while todo:
            for pid, stat, comm in table.get(todo.pop(), []):
                todo.append(pid)
                if not stat.startswith("Z"):
                    found.append(comm)
        return found

    m = slowModel(modelFile)
    m.start()
    end = time.time() + 15
    while time.time() < end and not any("highs" in c for c in children()):
        time.sleep(0.05)
    assert any("highs" in c for c in children())

    m.cancel()
    m.join(10)
    assert not m.is_alive()
    assert not any("highs" in c or "cmpl" in c for c in children())
