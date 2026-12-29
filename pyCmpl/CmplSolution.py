#***********************************************************************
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
 #**********************************************************************

import os

from .CmplException import *
from .CmplTools import readTextFile, readJsonDocument


def _number(value, missing):
    return float(missing if value is None else value)


class CmplSolElement(object):
    """ variable or constraint of a solution """

    def __init__(self):
        self.__idx = 0
        self.__name = ""
        self.__symbol = ""
        self.__index = ()
        self.__type = ""
        self.__activity = 0
        self.__lowerBound = 0
        self.__upperBound = 0
        self.__marginal = 0

    @property
    def idx(self):
        return self.__idx

    def setIdx(self, idx):
        self.__idx = idx

    @property
    def name(self):
        return self.__name

    def setName(self, name):
        self.__name = name

    @property
    def symbol(self):
        """ name without the index """
        return self.__symbol

    def setSymbol(self, symbol):
        self.__symbol = symbol

    @property
    def index(self):
        """ elements of the index, an empty tuple without index """
        return self.__index

    def setIndex(self, index):
        self.__index = tuple(index)

    @property
    def type(self):
        return self.__type

    def setType(self, type):
        self.__type = type

    @property
    def activity(self):
        return self.__activity

    def setActivity(self, activity):
        self.__activity = activity

    @property
    def lowerBound(self):
        return self.__lowerBound

    def setLowerBound(self, lB):
        self.__lowerBound = lB

    @property
    def upperBound(self):
        return self.__upperBound

    def setUpperBound(self, uB):
        self.__upperBound = uB

    @property
    def marginal(self):
        return self.__marginal

    def setMarginal(self, marginal):
        self.__marginal = marginal


class CmplSolution(object):
    """ one solution: status, objective value, variables and constraints """

    def __init__(self):
        self.__idx = 0
        self.__status = ""
        self.__value = 0
        self.__variables = []
        self.__constraints = []

    @property
    def idx(self):
        return self.__idx

    def setIdx(self, idx):
        self.__idx = idx

    @property
    def status(self):
        return self.__status

    def setStatus(self, status):
        self.__status = status

    @property
    def value(self):
        return self.__value

    def setValue(self, val):
        self.__value = val

    @property
    def variables(self):
        return self.__variables

    def setVar(self, var):
        self.__variables.append(var)

    @property
    def constraints(self):
        return self.__constraints

    def setCon(self, con):
        self.__constraints.append(con)


class CmplSolutions(object):
    """ all solutions of a CMPL run (CmplSolution file or string) """

    def __init__(self, solFile=None):
        self._nrOfVariables = 0
        self._nrOfConstraints = 0
        self._objectiveName = ""
        self._objectiveSense = ""
        self._nrOfSolutions = 0
        self._solverName = ""
        self._solverMsg = ""
        self._varDisplayOptions = ""
        self._conDisplayOptions = ""
        self.__solList = []
        self.__solutionFile = solFile
        self.__solFileContent = ""
        self.__isIntegerProgram = False

    @property
    def nrOfVariables(self):
        return self._nrOfVariables

    @property
    def nrOfConstraints(self):
        return self._nrOfConstraints

    @property
    def objectiveName(self):
        return self._objectiveName

    @property
    def objectiveSense(self):
        return self._objectiveSense

    @property
    def nrOfSolutions(self):
        return self._nrOfSolutions

    @property
    def solver(self):
        return self._solverName

    @property
    def solverMessage(self):
        return self._solverMsg

    @property
    def varDisplayOptions(self):
        return self._varDisplayOptions

    @property
    def conDisplayOptions(self):
        return self._conDisplayOptions

    # never set - kept for compatibility
    asciiSolFile = csvSolFile = cmplSolFile = ""

    @property
    def solutions(self):
        return self.__solList

    @property
    def solution(self):
        return self.__solList[0]

    @property
    def solFileContent(self):
        return self.__solFileContent

    def delSolFileContent(self):
        self.__solFileContent = ""

    @property
    def isIntegerProgram(self):
        return self.__isIntegerProgram

    def __element(self, idx, e, isVariable):
        x = CmplSolElement()
        x.setIdx(idx)
        x.setName(e["name"])
        x.setSymbol(e.get("symbol") or e["name"])
        x.setIndex(e.get("index") or ())
        x.setType(e["type"])
        activity = float(e["activity"])
        if isVariable and x.type in ("I", "B"):
            self.__isIntegerProgram = True
            activity = int(round(activity))
        x.setActivity(activity)
        # null: there is no bound or no marginal
        x.setLowerBound(_number(e["lowerBound"], "-inf"))
        x.setUpperBound(_number(e["upperBound"], "inf"))
        x.setMarginal(_number(e["marginal"], "nan"))
        return x

    def readSolution(self, solStr=None):
        if not solStr and self.__solutionFile is None:
            raise CmplException("No solution found")

        source = "CmplSolution string"
        if self.__solutionFile is not None:
            source = "CmplSolution file " + self.__solutionFile
            if not os.path.isfile(self.__solutionFile):
                raise CmplException("No solution found")
            try:
                solStr = readTextFile(self.__solutionFile)
            except IOError:
                raise CmplException("IO error for " + source)

        doc = readJsonDocument(solStr, "CmplSolution", source)
        try:
            self._nrOfVariables = doc["model"]["variables"]
            self._nrOfConstraints = doc["model"]["constraints"]
            self._objectiveName = doc["objective"]["name"]
            self._objectiveSense = doc["objective"]["sense"]
            self._solverName = doc["solver"]["name"]
            self._solverMsg = doc["solver"]["message"]
            self._varDisplayOptions = doc["display"]["variables"]
            self._conDisplayOptions = doc["display"]["constraints"]
            self._nrOfSolutions = len(doc["solutions"])

            self.__solFileContent = solStr
            self.__isIntegerProgram = False
            self.__solList = []
            for nr, sol in enumerate(doc["solutions"]):
                s = CmplSolution()
                s.setIdx(nr)
                s.setStatus(sol.get("solverStatus") or sol["status"])
                s.setValue(_number(sol["objectiveValue"], "nan"))
                for i, e in enumerate(sol["variables"]):
                    s.setVar(self.__element(i, e, True))
                for i, e in enumerate(sol["constraints"]):
                    s.setCon(self.__element(i, e, False))
                self.__solList.append(s)
        except (KeyError, TypeError) as e:
            raise CmplException("Can't read " + source + " - incomplete: " + str(e))
