""" CmplXlsData: cmpl reads the Excel file and writes the solution to it """

import pytest

from pyCmpl import Cmpl, CmplParameter

pytestmark = pytest.mark.usefixtures("cmplAvailable", "workDir")

MODEL = """%xlsdata : I set, c[I]
%data : b
variables:
  x[I]: real[0..];
objectives:
  profit: sum{ i in I: c[i]*x[i] } -> max;
constraints:
  cap: sum{ i in I: x[i] } <= b;
"""

XDAT = """@source
%file < products.xlsx >
%sheet < Products >
@input
%I set < A2:A4 >
%c[I] < B2:B4 >
@output
%x[I].activity < C2:C4 >
%objValue < E1 >
"""


def test_excel_file(modelFile, tmp_path):
    solveWithExcel(modelFile, tmp_path)


def solveWithExcel(modelFile, tmp_path, url=None):
    """ sets from Excel together with a parameter of the application """
    openpyxl = pytest.importorskip("openpyxl")
    data = tmp_path / "data"
    data.mkdir()
    xlsx = data / "products.xlsx"
    wb = openpyxl.Workbook()
    wb.active.title = "Products"
    for row in (["name", "profit", "quantity"], ["p1", 3], ["p2", 5], ["p3", 2]):
        wb.active.append(row)
    wb.save(xlsx)
    (data / "products.xdat").write_text(XDAT)

    m = Cmpl(modelFile(MODEL))
    m.setXlsDataFile(str(data / "products.xdat"))
    b = CmplParameter("b")
    b.setValues(10)
    m.setParameters(b)
    if url:
        m.connect(url)
    m.solve()
    assert m.solution.value == 50 and m.x["p2"].activity == 10

    ws = openpyxl.load_workbook(xlsx)["Products"]
    assert [ws["C%d" % i].value for i in (2, 3, 4)] == [0, 10, 0]
    assert ws["E1"].value == 50
