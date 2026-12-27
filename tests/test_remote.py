""" connect(url): cmpl solves the model on a CMPL server (option -url) """

import sys

import pytest

from pyCmpl import CmplException, supportsUrl
from pyCmpl.Cmpl import cmplBinary

from test_solve import lpModel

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


def test_cmpl_without_url(modelFile, monkeypatch):
    """ no silent local run, if cmpl does not know -url """
    monkeypatch.setitem(cmplModule._urlSupport, cmplBinary(), False)
    m = lpModel(modelFile)
    with pytest.raises(CmplException) as e:
        m.connect(URL)
    assert "-url" in e.value.msg
    m.solve()
    assert m.solution.value == 30


def test_url_is_passed_to_cmpl(modelFile, monkeypatch, popenCalls):
    monkeypatch.setitem(cmplModule._urlSupport, cmplBinary(), True)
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


@pytest.mark.parametrize("url", ["", " ", None])
def test_invalid_url(modelFile, url):
    with pytest.raises(CmplException):
        lpModel(modelFile).connect(url)


def test_url_support_is_detected():
    assert supportsUrl(cmplBinary()) in (True, False)
