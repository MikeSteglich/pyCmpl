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

import json
import os

from .CmplDefs import *
from .CmplException import *
from .CmplTools import readTextFile, readJsonDocument


class CmplMsg(object):
    """ one message of CMPL (error or warning) """

    def __init__(self):
        self.__type = ""
        self.__module = ""
        self.__location = ""
        self.__description = ""

    @property
    def type(self):
        return self.__type

    def setType(self, type):
        self.__type = type

    @property
    def location(self):
        return self.__location

    def setLocation(self, file):
        self.__location = file

    @property
    def module(self):
        return self.__module

    def setModule(self, mod):
        self.__module = mod

    @property
    def description(self):
        return self.__description

    def setDescription(self, msg):
        self.__description = msg


class CmplMessages(object):
    """ messages of a CMPL run (CmplMessages file or string) """

    _STATUS = {"ok": CMPL_OK, "warning": CMPL_WARNINGS, "error": CMPL_FAILED}
    _TEXT = {"ok": "cmpl finished normal", "warning": "cmpl finished with warnings", "error": "cmpl finished with errors"}

    def __init__(self, msgFile=None):
        self.__cmplStatus = ""
        self.__document = {"format": "CmplMessages", "formatVersion": 2, "status": "", "messages": []}
        self.__msgFile = msgFile
        self.__cmplMessageList = []

    @property
    def cmplStatus(self):
        return self._STATUS.get(self.__cmplStatus, CMPL_UNKNOWN)

    @property
    def cmplMessageList(self):
        return self.__cmplMessageList

    @property
    def cmplMessage(self):
        return self._TEXT.get(self.__cmplStatus, "")

    def readCmplMessages(self, msgStr=None):
        if msgStr is None and self.__msgFile is None:
            raise CmplException("Neither cmplMessageFile nor cmplMessageString defined")

        source = "CmplMessages string"
        if self.__msgFile is not None:
            source = "CmplMessages file " + self.__msgFile
            if not os.path.isfile(self.__msgFile):
                raise CmplException("CMPL failed.")
            try:
                msgStr = readTextFile(self.__msgFile)
            except IOError:
                raise CmplException("IO error for " + source)

        self.__document = readJsonDocument(msgStr, "CmplMessages", source)
        self.__cmplStatus = self.__document.get("status", "")
        self.__cmplMessageList = []
        for m in self.__document.get("messages") or []:
            # further places of a message are messages of their own
            for part in [m] + (m.get("related") or []):
                x = CmplMsg()
                x.setType(m.get("type", ""))
                x.setModule(m.get("module", ""))
                x.setLocation(os.path.basename(part.get("locationText") or ""))
                x.setDescription(part.get("text", ""))
                self.__cmplMessageList.append(x)

    def writeCmplMessages(self, fileName):
        try:
            with open(fileName, "w", encoding="utf-8") as f:
                json.dump(self.__document, f, ensure_ascii=False, indent=2)
                f.write("\n")
        except IOError:
            raise CmplException("IO error for CmplMessage file " + fileName)
