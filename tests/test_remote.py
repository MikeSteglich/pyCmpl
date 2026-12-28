""" connect: cmpl solves the model on a CMPL server (options -url and -onServer) """

import os
import sys
import time

import pytest

from pyCmpl import Cmpl, CmplException, supportsUrl, SOLVER_OK, SOLVER_FAILED, CMPL_OK, CMPL_FAILED
from pyCmpl.Cmpl import cmplBinary

from conftest import LP_MODEL
from test_solve import lpModel, slowModel

pytestmark = pytest.mark.usefixtures("cmplAvailable", "workDir")

URL = "http://127.0.0.1:1/"
cmplModule = sys.modules["pyCmpl.Cmpl"]   # pyCmpl.Cmpl is the class


@pytest.fixture
def popenCalls(monkeypatch):
    """ command lines of the started processes """
    calls = []
    popen = cmplModule.subprocess.Popen

    def record(cmd, *args, **kw):
        calls.append(cmd)
        return popen(cmd, *args, **kw)
    monkeypatch.setattr(cmplModule.subprocess, "Popen", record)
    return calls


@pytest.mark.parametrize("args, option", [((URL,), "-url"), ((), "-onServer")])
def test_cmpl_without_server_options(modelFile, monkeypatch, args, option):
    """ no silent local run, if cmpl does not know the option """
    monkeypatch.setitem(cmplModule._helpTexts, cmplBinary(), "  -solver <name>   solver\n")
    m = lpModel(modelFile)
    with pytest.raises(CmplException) as e:
        m.connect(*args)
    assert option in e.value.msg
    m.solve()
    assert m.solution.value == 30


def test_url_is_passed_to_cmpl(modelFile, monkeypatch, popenCalls):
    monkeypatch.setitem(cmplModule._helpTexts, cmplBinary(), "  -url <server-url>   server\n")
    m = lpModel(modelFile)
    m.connect(URL)
    try:
        m.solve()
    except CmplException:
        pass    # there is no server
    assert popenCalls[-1][popenCalls[-1].index("-url") + 1] == URL

    m.disconnect()
    m.solve()
    assert "-url" not in popenCalls[-1]
    assert m.solution.value == 30


@pytest.mark.parametrize("url", ["", " ", 1])
def test_invalid_url(modelFile, url):
    with pytest.raises(CmplException):
        lpModel(modelFile).connect(url)


def test_url_support_is_detected():
    assert supportsUrl(cmplBinary()) in (True, False)


# tests with a running CMPL server: PYCMPL_TEST_URL=http://localhost:8765 CMPL_API_KEY=<key>

@pytest.fixture
def serverUrl():
    url = os.environ.get("PYCMPL_TEST_URL")
    if not url:
        pytest.skip("PYCMPL_TEST_URL is not set")
    if not supportsUrl(cmplBinary()):
        pytest.skip("cmpl has no option -url")
    return url


def test_server_solve(modelFile, serverUrl, popenCalls):
    """ the server returns the same solution as a local run """
    local = lpModel(modelFile)
    local.solve()

    m = lpModel(modelFile)
    m.connect(serverUrl)
    for _ in range(2):
        m.solve()
        assert "-url" in popenCalls[-1]
        assert m.cmplStatus == CMPL_OK and m.solverStatus == SOLVER_OK
        assert m.solution.value == 30 and m.x[1].activity == 10 and m.cap.activity == 10
        assert ([(v.name, v.activity, v.marginal) for v in m.solution.variables] ==
                [(v.name, v.activity, v.marginal) for v in local.solution.variables])


def serverFile(home, monkeypatch, text):
    """ own ~/.cmpl3/servers for the test """
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    (home / ".cmpl3").mkdir()
    f = home / ".cmpl3" / "servers"
    f.write_text(text)
    f.chmod(0o600)


def test_default_server(modelFile, serverUrl, popenCalls, tmp_path, monkeypatch):
    serverFile(tmp_path, monkeypatch, "default " + serverUrl + "\n")
    m = lpModel(modelFile)
    m.connect()
    m.solve()
    assert "-onServer" in popenCalls[-1] and "-url" not in popenCalls[-1]
    assert m.solution.value == 30

    m.connect(serverUrl)        # replaces the default server
    m.solve()
    assert "-url" in popenCalls[-1] and "-onServer" not in popenCalls[-1]


def test_no_default_server(modelFile, serverUrl, tmp_path, monkeypatch):
    """ an error, no local run """
    serverFile(tmp_path, monkeypatch, "")
    m = lpModel(modelFile)
    m.connect()
    with pytest.raises(CmplException) as e:
        m.solve()
    assert "server" in e.value.msg
    assert m.solverStatus == SOLVER_FAILED


def test_server_umlauts(modelFile, serverUrl):
    m = lpModel(modelFile, I=("K\u00f6ln", "b", "c"))
    m.connect(serverUrl)
    m.solve()
    assert m.x["K\u00f6ln"].activity == 10


def test_server_output(modelFile, serverUrl, capsys):
    m = lpModel(modelFile)
    m.setOutput(True)
    m.connect(serverUrl)
    m.solve()
    assert "HiGHS" in capsys.readouterr().out


def test_server_model_error(modelFile, serverUrl):
    m = lpModel(modelFile, model=LP_MODEL.replace("<= b;", "<= b + y;"), name="bad.cmpl")
    m.connect(serverUrl)
    with pytest.raises(CmplException) as e:
        m.solve()
    assert "symbol 'y' is not defined" in e.value.msg
    assert m.cmplStatus == CMPL_FAILED
    assert m.cmplMessages[0].location.startswith("bad.cmpl:")


def test_server_infeasible(modelFile, serverUrl):
    m = lpModel(modelFile, model=LP_MODEL + "  low: sum{ i in I: x[i] } >= b + 1;\n")
    m.connect(serverUrl)
    m.solve()
    assert m.solverStatus == SOLVER_FAILED and m.nrOfSolutions == 0


def test_server_data_file(modelFile, serverUrl, workDir):
    (workDir / "other.cdat").write_text("%I set < 1 2 3 >\n%c[I] < 3 1 2 >\n%b < 20 >\n")
    m = Cmpl(modelFile(LP_MODEL))
    m.setDataFile("other.cdat")
    m.connect(serverUrl)
    m.solve()
    assert m.solution.value == 60


def test_server_excel(modelFile, serverUrl, tmp_path):
    pytest.importorskip("openpyxl")
    from test_excel import solveWithExcel
    solveWithExcel(modelFile, tmp_path, serverUrl)


def test_server_wrong_key(modelFile, serverUrl, monkeypatch):
    monkeypatch.setenv("CMPL_API_KEY", "wrong")
    m = lpModel(modelFile)
    m.connect(serverUrl)
    with pytest.raises(CmplException) as e:
        m.solve()
    assert "key" in e.value.msg.lower()


def test_server_not_reachable(modelFile, serverUrl):
    m = lpModel(modelFile)
    m.connect("http://127.0.0.1:1")
    with pytest.raises(CmplException) as e:
        m.solve()
    assert "127.0.0.1:1" in e.value.msg


@pytest.mark.skipif(os.name == "nt", reason="cmpl is killed on Windows, the server ends the problem later")
def test_server_cancel(modelFile, serverUrl):
    """ cancel() ends cmpl and the problem on the server - afterwards the key has no open problem """
    m = slowModel(modelFile)
    m.connect(serverUrl)
    m.start()
    time.sleep(3)
    assert m.is_alive()
    m.cancel()
    m.join(10)
    assert not m.is_alive()
