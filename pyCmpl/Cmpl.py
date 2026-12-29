# ***********************************************************************
#  This code is part of pyCMPL
#
#  Copyright (C) 
#  Mike Steglich - Technical University of Applied Sciences
#  Wildau, Germany
#
#  pyCMPL is a project of the Technical University of
#  Applied Sciences Wildau and the Institute for Operations Research
#  and Business Management at the Martin Luther University
#  Halle-Wittenberg.
#  Please visit the project homepage <www.coliop.org>
#
#  pyCMPL is free software; you can redistribute it and/or modify it
#  under the terms of the GNU Lesser General Public License as published by
#  the Free Software Foundation; either version 3 of the License, or
#  (at your option) any later version.
#
#  pyCMPL is distributed in the hope that it will be useful, but WITHOUT
#  ANY WARRANTY; without even the implied warranty of MERCHANTABILITY
#  or FITNESS FOR A PARTICULAR PURPOSE. See the GNU Lesser General Public
#  License for more details.
#
#  You should have received a copy of the GNU Lesser General Public License
#  along with this program; if not, see <http://www.gnu.org/licenses/>.
#
# **********************************************************************

__version__ = "4.0.0.dev0"

import os
import threading
import subprocess
import sys
import tempfile
import io
import numbers
import shutil
import collections

import platform

from .CmplDefs import *
from .CmplException import *
from .CmplMsg import *
from .CmplTools import *
from .CmplSolution import *
from .CmplSet import *
from .CmplParameter import *
from .CmplSolutionReport import *


def cmplBinary():
    """ path of the CMPL binary

        1. $CMPLHOME/bin/cmpl - the layout of a CMPL installation (bin/cmpl, bin/*.opt, Thirdparty/...)
        2. binMac, binWin or binLinux in this package - platform wheels (tools/build_wheel.py)
           and apps that bundle CMPL this way

        The cmpl start script in the PATH is not used, it does not accept the arguments of pyCmpl.
    """
    exe = 'cmpl.exe' if sys.platform == 'win32' else 'cmpl'

    cmplHome = os.environ.get('CMPLHOME')
    if cmplHome:
        binary = os.path.join(cmplHome, 'bin', exe)
    else:
        binDir = {'Windows': 'binWin', 'Linux': 'binLinux', 'Darwin': 'binMac'}.get(platform.system(), 'bin')
        binary = os.path.join(os.path.dirname(os.path.abspath(__file__)), binDir, exe)

    if not os.path.isfile(binary):
        raise CmplException("Can't find Cmpl binary: " + binary +
                            " - set CMPLHOME to the CMPL installation (CMPLHOME/bin/" + exe + ")")
    return binary

def _cmplIndex(v, symbol):
    """ index of a set or parameter in the cmpl data: integer or string

        CMPL accepts no real numbers as indices - integral floats (e.g. from Excel) become integers
    """
    if isinstance(v, str):
        return '"' + v + '"'
    if isinstance(v, numbers.Integral) and not isinstance(v, bool):
        return str(int(v))
    if isinstance(v, numbers.Real) and not isinstance(v, bool):
        if not float(v).is_integer():
            raise CmplException("set or parameter <" + symbol + ">: " + str(v) + " is not a valid index (only integers and strings)")
        return str(int(v))
    return '"' + str(v) + '"'

def _cmplValue(v):
    """ value of a parameter in the cmpl data """
    if isinstance(v, str):
        return '"' + v + '"'
    if isinstance(v, numbers.Integral) and not isinstance(v, bool):
        return str(int(v))
    if isinstance(v, numbers.Real) and not isinstance(v, bool):
        return str(float(v))
    return str(v)

def _cmplValueList(values):
    """ values of a (nested) list, one line per innermost list """
    if values and isinstance(values[0], list):
        return "".join(_cmplValueList(v) for v in values)
    return " ".join(_cmplValue(v) for v in values) + " \n"

def _indexKey(indices):
    """ key of an element of m.x[...] from the indices in its name, e.g. "1,a" -> (1, "a")

        CMPL writes the indices without quotes: numbers become int or float, other indices str
    """
    keys = tuple(_indexValue(i) for i in indices.split(","))
    return keys[0] if len(keys) == 1 else keys

def _indexValue(s):
    try:
        return int(s)
    except ValueError:
        pass
    if CmplTools.strIsNumber(s):
        try:
            return float(s)
        except ValueError:
            pass
    return s

_helpTexts = {}

def _cmplHasOption(cmplBin, option):
    """ whether the help of the CMPL binary contains the option

        cmpl only warns about an unknown option and solves the model locally
    """
    if cmplBin not in _helpTexts:
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) if sys.platform == 'win32' else 0
        try:
            res = subprocess.run([cmplBin, "-help"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, creationflags=flags, timeout=30)
        except (OSError, subprocess.SubprocessError) as e:
            raise CmplException("Can't run Cmpl binary " + cmplBin + ": " + str(e))
        _helpTexts[cmplBin] = res.stdout.decode("utf-8", errors="replace")
    return any(line.split()[:1] == [option] for line in _helpTexts[cmplBin].splitlines())

def supportsUrl(cmplBin):
    """ whether the CMPL binary can solve a model on a CMPL server (option -url) """
    return _cmplHasOption(cmplBin, "-url")


class Cmpl(threading.Thread):

    # Constructor and destructor

    def __init__(self, model):

        threading.Thread.__init__(self)

        if type(model) != str:
            raise CmplException(str(model) + " is not a valid file name for a Cmpl file")

        self.__cmplFile = model
        self.__tmpDir = None

        if not os.path.exists(model):
            raise CmplException("CMPL file " + model + " does not exist."  )

        self.__baseName = os.path.splitext(self.__cmplFile)[0]

        self.__cmplDataStr = io.StringIO()

        self.__setList = []
        self.__parameterList = []
        self.__optionsList = {}

        self.__dataFile = None
        self.__xlsDataFile = None
        self.__serverArgs = []

        self.__status = None
        self.__solutions = None

        self.__printOutput = False

        self.__isCleaned = False
        self.__debug = False

        self.__cmplBinHandler = None
        self.__cmplBinName = cmplBinary()

        self.__solReport = None

        self.__outputLeadString = os.path.basename(os.path.splitext(self.__cmplFile)[0]) + "> "
        self.__flushCounter=0

    def __del__(self):
        try:
            self.__cleanUp()
            self.__cmplDataStr.close()
        except Exception:
            pass

    def __reduce__(self):
        return (self.__class__, (self.__cmplFile,))

    # public methods

    @property
    def modelName(self):
        return self.__cmplFile

    @property
    def problem(self):
        return self.__baseName

    @property
    def cmplMessages(self):
        return self.__status.cmplMessageList if self.__status else []

    def __checkSolved(self):
        if self.__solutions is None or self.__solReport is None:
            raise CmplException("No Solution found so far")

    def __solutionInfo(self, attr, msg="No Solution found so far"):
        if self.__solutions is None:
            raise CmplException(msg)
        return getattr(self.__solutions, attr)

    @property
    def solutionPool(self):
        if self.__solutions is None or self.__solutions.nrOfSolutions == 0:
            raise CmplException("No Solution found so far")
        return self.__solutions.solutions

    @property
    def solution(self):
        if self.__solutions is None or self.__solutions.nrOfSolutions == 0:
            raise CmplException("No Solution found so far")
        return self.__solutions.solution

    @property
    def nrOfVariables(self):
        return self.__solutionInfo("nrOfVariables", "The model isn't generated yet.")

    @property
    def nrOfConstraints(self):
        return self.__solutionInfo("nrOfConstraints", "The model isn't generated yet.")

    @property
    def objectiveName(self):
        return self.__solutionInfo("objectiveName")

    @property
    def objectiveSense(self):
        return self.__solutionInfo("objectiveSense")

    @property
    def nrOfSolutions(self):
        return self.__solutionInfo("nrOfSolutions")

    @property
    def solver(self):
        return self.__solutionInfo("solver", "Since the model isn't solved the solver is not known.")

    @property
    def solverMessage(self):
        return self.__solutionInfo("solverMessage", "Since the model isn't solved the solver message is not known.")

    @property
    def varDisplayOptions(self):
        return self.__solutionInfo("varDisplayOptions", "Since the model isn't solved this option isn't known.")

    @property
    def conDisplayOptions(self):
        return self.__solutionInfo("conDisplayOptions", "Since the model isn't solved this option isn't known.")

    @property
    def cmplStatus(self):
        return self.__status.cmplStatus if self.__status else CMPL_UNKNOWN

    @property
    def cmplStatusText(self):
        return CMPL_STATUS_TXT[self.cmplStatus]

    @property
    def solverStatus(self):
        if self.__solutions is None or self.__solutions.nrOfSolutions == 0:
            return SOLVER_FAILED
        return SOLVER_OK

    @property
    def solverStatusText(self):
        return "SOLVER_OK" if self.solverStatus == SOLVER_OK else "SOLVER_FAILED"

    @property
    def isDebug(self):
        return self.__debug

    def setDataFile(self, dataFile):
        """ CmplData file that is read instead of <model>.cdat (%data without a file name in the model) """
        self.__dataFile = self.__existingFile(dataFile)

    def setXlsDataFile(self, xlsDataFile):
        """ CmplXlsData file that is read instead of <model>.xdat (%xlsdata without a file name in the model)

            cmpl reads the Excel file and writes the solution to it, Excel is not needed
        """
        self.__xlsDataFile = self.__existingFile(xlsDataFile)

    @staticmethod
    def __existingFile(fileName):
        if fileName is None:
            return None
        if not os.path.isfile(fileName):
            raise CmplException("data file " + str(fileName) + " does not exist.")
        # relative to the working directory of the application
        return os.path.abspath(fileName)

    def setOutput(self, ok=False, lStr=None):
        self.__printOutput = ok
        if lStr is not None:
            self.__outputLeadString = lStr

    def setSet(self, set):
        if not isinstance(set, CmplSet):
            raise CmplException(str(set) + " is not a CMPL set ")
        if len(set.valueList) == 0:
            raise CmplException("set " + set.name + " contains no elements ")
        self.__setList.append(set)
        self.__setModelAttr(set.name, set)

    def setSets(self, *set):
        for s in set:
            if type(s)==list:
                for e in s:
                    self.setSet(e)
            else:
                self.setSet(s)

    def setParameter(self, param):
        if not isinstance(param, CmplParameter):
            raise CmplException("Cmpl.setParameter: " + str(param) + " is not a CMPL parameter ")
        if len(param.values) == 0:
            raise CmplException("parameter " + param.name + " contains no elements ")
        self.__parameterList.append(param)
        self.__setModelAttr(param.name, param)

    def setParameters(self, *params):
        for p in params:
            if type(p)==list:
                for e in p:
                    self.setParameter(e)
            else:
                self.setParameter(p)

    def setOption(self, option):
        if type(option) != str:
            raise CmplException(str(option) + " is not a valid CMPL option ")
        else:
            # a new position - len() could be the position of an existing option after delOption
            pos = max(self.__optionsList, default=-1) + 1
            self.__optionsList[pos] = option
        return pos

    def setOptionsList(self, optionList):
        if type(optionList) != dict:
            raise CmplException("Wrong option list ")
        else:
            self.__optionsList = optionList

    def delOption(self, pos):
        if pos not in self.__optionsList:
            raise CmplException(str(pos) + " is not a valid CMPL option ")
        else:
            del self.__optionsList[pos]

    def delOptions(self):
        self.__optionsList = {}

    def debug(self, mode=True):
        self.__debug = mode

    def getVarByName(self, name, solNr=0):
        self.__checkSolved()
        if solNr < 0 or solNr > self.__solutions.nrOfSolutions - 1:
            raise CmplException("Solution with index " + str(solNr) + " doesn't exist.")
        s = self.__solByNr(solNr)
        return self.__getElementByName(name, s.variables)

    def getConByName(self, name, solNr=0):
        self.__checkSolved()
        if solNr < 0 or solNr > self.__solutions.nrOfSolutions - 1:
            raise CmplException("Solution with index " + str(solNr) + " doesn't exist.")
        s = self.__solByNr(solNr)
        return self.__getElementByName(name, s.constraints)

    def varByName(self, solNr=0):
        if self.__solutions is not None and self.__solutions.nrOfSolutions >0:
            if solNr < 0 or solNr > self.__solutions.nrOfSolutions - 1:
                raise CmplException("Solution with index " + str(solNr) + " doesn't exist.")
            s = self.__solByNr(solNr)
            self.__elementByName(s.variables)

    def conByName(self, solNr=0):
        if self.__solutions is not None and self.__solutions.nrOfSolutions >0:
            if solNr < 0 or solNr > self.__solutions.nrOfSolutions - 1:
                raise CmplException("Solution with index " + str(solNr) + " doesn't exist.")
            s = self.__solByNr(solNr)
            self.__elementByName(s.constraints)

    def solve(self):
        """ solves the model with cmpl - locally or on the CMPL server of connect() """
        self.__isCleaned = False
        try:
            # temporary files in an own directory - the model directory stays untouched
            # and parallel runs of the same model don't interfere
            self.__tmpDir = tempfile.mkdtemp(prefix="cmpl_")
            tmpPrefix = os.path.join(self.__tmpDir, os.path.basename(self.__baseName))
            cmplMsgFile = tmpPrefix + ".messages.json"
            cmplSolFile = tmpPrefix + ".solution.json"

            self.__cmplDataElements()

            self.__status = CmplMessages(cmplMsgFile)
            self.__solutions = CmplSolutions(cmplSolFile)

            cmdList = [self.__cmplBinName, self.__cmplFile, "-solution", cmplSolFile]
            for option in self.__optionsList.values():
                cmdList += option.split()
            cmdList += self.__serverArgs
            cmdList += ["-cmsg", cmplMsgFile]

            dataArgs, cmplData = self.__cmplDataArgs(tmpPrefix + ".cdat")
            cmdList += dataArgs

            self.__runCmpl(cmdList, cmplData)

            self.__solutions.readSolution()
            self.__solReport = CmplSolutionReport(self.__solutions)

            self.conByName()
            self.varByName()
        finally:
            self.__cleanUp()

    def run(self):
        try:
            self.solve()
        except CmplException as e:
            sys.stderr.write(e.msg + "\n")

    def connect(self, cmplUrl=None):
        """ solve() uses the CMPL server at this url, without url the default server of cmpl

            cmpl communicates with the server (options -url and -onServer) and also finds the API key
        """
        if cmplUrl is None:
            serverArgs = ["-onServer"]
        elif type(cmplUrl) != str or not cmplUrl.strip():
            raise CmplException(str(cmplUrl) + " is not a valid url of a CMPL server")
        else:
            serverArgs = ["-url", cmplUrl.strip()]
        if not _cmplHasOption(self.__cmplBinName, serverArgs[0]):
            raise CmplException("This CMPL can't solve models on a CMPL server (no option " + serverArgs[0] + "): " +
                                self.__cmplBinName)
        self.__serverArgs = serverArgs

    def disconnect(self):
        """ solve() runs locally again """
        self.__serverArgs = []

    def cancel(self):
        """ stops a running solve() - cmpl and all processes it has started """
        self.__cleanUp()

    def saveSolution(self, solFileName=None):
        self.__checkSolved()
        if self.__solutions.nrOfSolutions > 0:

            if solFileName == None:
                solFile = self.__baseName + ".solution.json"
            else:
                solFile = solFileName

            self.__solReport.saveSolution(self.__baseName + ".cmpl", solFile)
            self.__handleOutput("CMPL: Solution has been written to cmplSolution file: " + solFile)

    def saveSolutionAscii(self, solFileName=None):
        self.__checkSolved()
        if self.__solutions.nrOfSolutions > 0:
            if solFileName == None:
                solFile = self.__baseName + ".sol"
            else:
                solFile = solFileName
            self.solutionReport(solFile)
            self.__handleOutput("CMPL: Solution has been written to ASCII file: " + solFile)
        else:
            raise CmplException("No Solution found so far")

    def saveSolutionCsv(self, solFileName=None):
        self.__checkSolved()
        if self.__solutions.nrOfSolutions > 0:
            if solFileName == None:
                solFile = self.__baseName + ".csv"
            else:
                solFile = solFileName
            self.__solReport.saveSolutionCsv( os.path.basename(self.__cmplFile), solFile )
            self.__handleOutput("CMPL: Solution has been written to CSV file: " + solFile)
        else:
            raise CmplException("No Solution found so far")

    def solutionReport(self, fileName=None):
        self.__checkSolved()
        self.__solReport.solutionReport(os.path.basename(self.__cmplFile), fileName)

    def saveCmplMessageFile(self, msgFileName=None):
        if msgFileName == None or msgFileName == "":
            fName = self.__baseName + ".messages.json"
        else:
            fName = msgFileName
        if self.__status is None:
            raise CmplException("The model isn't solved yet.")
        self.__handleOutput("CMPL: Writing CmplMessages to file: " + fName)
        self.__status.writeCmplMessages(fName)

    # private methods								*

    def __runCmpl(self, cmdList, inputData=""):
        # no console window on Windows (GUI apps like LogisticsLab or the CMPL IDE)
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) if sys.platform == 'win32' else 0
        # without output stdout is not read - DEVNULL, otherwise cmpl could block on a full pipe
        stdout = subprocess.PIPE if self.__printOutput else subprocess.DEVNULL
        stdin = subprocess.PIPE if inputData else None
        inputBytes = inputData.encode("utf-8") if inputData else None
        self.__cmplBinHandler = subprocess.Popen(cmdList, stdin=stdin, stdout=stdout, stderr=subprocess.PIPE, creationflags=flags)

        try:
            if self.__printOutput:
                if inputBytes:
                    # cmpl reads stdin completely while parsing its command line options,
                    # before it writes more than its start message - so no deadlock with stdout
                    try:
                        self.__cmplBinHandler.stdin.write(inputBytes)
                        self.__cmplBinHandler.stdin.close()
                    except BrokenPipeError:
                        # cmpl has finished early, its errors are read from stderr
                        pass
                while True:
                    line = self.__cmplBinHandler.stdout.readline()
                    if line:
                        self.__handleOutput(line)
                    else:
                        break
                errors = self.__cmplBinHandler.stderr.read()
            else:
                _, errors = self.__cmplBinHandler.communicate(input=inputBytes)

            returnCode = self.__cmplBinHandler.wait()
            if returnCode != 0:
                if not errors.strip():
                    errors = "cmpl terminated with exit code " + str(returnCode)
                raise CmplException(errors)

        except BaseException:
            # e.g. KeyboardInterrupt - cmpl and the solver must not keep running
            stopProcessTree(self.__cmplBinHandler)
            raise

        self.__status.readCmplMessages()

        if self.__status.cmplStatus == CMPL_FAILED:
            raise CmplException("Cmpl finished with errors", self.__status.cmplMessageList)

    def __cleanUp(self):
        if not self.__isCleaned:
            if self.__debug:
                input("Hit Enter to exit")

            # cmpl and the solver it has started (e.g. HiGHS)
            stopProcessTree(self.__cmplBinHandler)

            if self.__tmpDir:
                shutil.rmtree(self.__tmpDir, ignore_errors=True)
                self.__tmpDir = None

            self.__isCleaned = True

    def __cmplDataArgs(self, debugFile):
        """ command line arguments that hand the data over to cmpl

            returns the arguments and the data to write to stdin of cmpl
        """
        args = []
        if self.__dataFile:
            args += ["-cdat", self.__dataFile]
        if self.__xlsDataFile:
            args += ["-xdat", self.__xlsDataFile]

        cmplData = self.__cmplDataStr.getvalue()
        if cmplData:
            if self.__dataFile:
                raise CmplException("Use either setDataFile or sets and parameters of the application - "
                                    "both are the data of %data without a file name")
            if self.__debug:
                self.__writeCmplDataFile(debugFile, cmplData)
            # cmpl treats the data from stdin as content of the default data file of the model
            args += ["-data-stdin", "{}.cdat"]
        return args, cmplData

    def __writeCmplDataFile(self, fileName, cmplData):
        try:
            with open(fileName, 'w', encoding="utf-8") as f:
                f.write(cmplData)
        except IOError as e:
            raise CmplException("IO error for cmplDataFile " + fileName + ": " + e.strerror)

    def __cmplDataElements(self):
        """ generates the cmpl data of the sets and parameters (anew for every run) """
        out = []
        setNames = set(s.name for s in self.__setList)

        for s in self.__setList:
            out.append("%" + s.name + (" set[" + str(s.rank) + "] < " if s.rank > 1 else " set < "))
            if s.type == 0:
                out.append("\n")
                for e in s.valueList:
                    out.append(_cmplIndex(e, s.name) + " \n")
            elif s.type == 1:
                out.append("\n")
                for t in s.valueList:
                    out.append(" ".join(_cmplIndex(e, s.name) for e in t) + " \n")
            elif s.type == 2:
                out.append("%d..%d " % tuple(s.valueList))
            elif s.type == 3:
                out.append("%d(%d)%d " % tuple(s.valueList))
            out.append(">\n")

        for p in self.__parameterList:
            out.append("%" + p.name)

            if p.rank == 0:
                out.append(" < " + _cmplValue(p.values[0]) + " >\n")
                continue

            for s in p.setList:
                if s.name not in setNames:
                    raise CmplException("The set " + s.name + " used for the parameter " + p.name + " doesn't exist.")
            out.append("[" + ",".join(s.name for s in p.setList) + "] ")

            if isinstance(p.values, list):
                out.append(" <\n")
                for e in p.values:
                    out.append(_cmplValueList(e) if isinstance(e, list) else _cmplValue(e) + "\n")
            else:
                if p.defaultValue is not None:
                    out.append(" = " + _cmplValue(p.defaultValue) + " ")
                out.append(" indices <\n")
                for key, val in p.values.items():
                    keys = key if isinstance(key, tuple) else (key,)
                    out.append(" ".join(_cmplIndex(k, p.name) for k in keys) + " " + _cmplValue(val) + "\n")
            out.append(">\n")

        self.__cmplDataStr = io.StringIO("".join(out))

    def __solByNr(self, solNr):
        if self.__solutions.nrOfSolutions > 0:
            if 0 <= solNr < self.__solutions.nrOfSolutions:
                return self.__solutions.solutions[solNr]
            else:
                raise CmplException("Solution with number: " + str(solNr) + " doesn't exist.")
        else:
            raise CmplException("No Solution found so far")

    def __getElementByName(self, name, solObj):
        if self.__solutions.nrOfSolutions > 0:
            solElements = []
            solElement = None
            isArray = False
            isFound = False

            for e in solObj:
                if e.name.startswith(name):
                    if e.name.find("[") != -1:
                        if e.name.split('[')[0] == name:
                            isArray = True
                            solElements.append(e)
                            isFound = True
                    else:
                        if e.name == name:
                            isArray = False
                            solElement = e
                            isFound = True

            if not isFound:
                raise CmplException(name + " does not exist.")
            if isArray:
                return solElements
            else:
                return solElement
        else:
            raise CmplException("No Solution found so far")

    def __elementByName(self, solObj):
        """ makes the variables or constraints accessible as attributes: m.x[1], m.y[(1, "a")], m.z """
        arrays = {}
        for e in solObj:
            pos = e.name.find("[")
            if pos == -1:
                self.__setModelAttr(e.name, e)
            else:
                name = e.name[:pos]
                if name not in arrays:
                    arrays[name] = collections.OrderedDict()
                arrays[name][_indexKey(e.name[pos + 1:-1])] = e
        for name, elements in arrays.items():
            self.__setModelAttr(name, elements)

    def __setModelAttr(self, name, value):
        # a set, parameter, variable or constraint must not replace a method or property of Cmpl,
        # e.g. a variable "send" - it is still available with getVarByName
        if not hasattr(Cmpl, name):
            setattr(self, name, value)

    def __handleOutput(self, oStr):
        if type(oStr)==bytes:
            oStr=oStr.decode("utf-8", errors="replace")
        if oStr:
            if self.__printOutput:
                self.__flushCounter+=1
                if self.__outputLeadString :
                    print(self.__outputLeadString  +oStr.strip())
                else:
                    print(oStr.strip())
                if self.__flushCounter>10:
                    sys.stdout.flush()
                    self.__flushCounter=0
