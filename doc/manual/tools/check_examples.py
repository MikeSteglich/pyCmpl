#!/usr/bin/env python3
"""Runs the examples of the pyCMPL manual with the pyCmpl of this repository.

usage: check_examples.py [--update] [<chapter.md> ...]     (default: all chapters; needs CMPLHOME)

Blocks of code in the chapters can have these attributes:
  ```cmpl file=<name>, ```python file=<name>, ...   file for the examples of the chapter
  ```text output=<name>                             output of this Python script; checked, or replaced with --update

The files of the folder "files" are available.
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BLOCK = re.compile(r'^```(\S+ [^\n]*)\n(.*?)^```', re.M | re.S)


def attributes(info):
    return dict(x.split('=', 1) for x in info.split()[1:] if '=' in x)


def check(chapter, update):
    text = chapter.read_text(encoding='utf-8')
    bad = 0
    outputs = {}
    with tempfile.TemporaryDirectory() as folder:
        d = pathlib.Path(folder)
        for f in (ROOT / 'files').glob('*'):
            shutil.copy(f, d)
        wanted = []
        for info, code in BLOCK.findall(text):
            a = attributes(info)
            if 'file' in a:
                (d / a['file']).write_text(code, encoding='utf-8')
            if 'output' in a:
                wanted.append(a['output'])
        env = dict(os.environ, PYTHONPATH=str(ROOT.parent.parent), PYTHONIOENCODING='utf-8')
        for f in wanted:
            p = subprocess.run([sys.executable, f], cwd=d, env=env, capture_output=True, encoding='utf-8', timeout=300)
            outputs[f] = '\n'.join(line.rstrip() for line in p.stdout.strip().split('\n')) + '\n'
            ok = p.returncode == 0 and not p.stderr
            bad += not ok
            print('ok    ' if ok else 'FAILED', chapter.name, f, p.stderr.strip())

    def replace(m):
        nonlocal bad
        a = attributes(m[1])
        if 'output' not in a or m[2] == outputs[a['output']]:
            return m[0]
        if update:
            print('update', chapter.name, a['output'])
            return '```%s\n%s```' % (m[1], outputs[a['output']])
        print('FAILED', chapter.name, a['output'], 'other output')
        bad += 1
        return m[0]

    new = BLOCK.sub(replace, text)
    if new != text:
        chapter.write_text(new, encoding='utf-8')
    return bad


def main():
    args = sys.argv[1:]
    update = '--update' in args
    chapters = [pathlib.Path(a) for a in args if a != '--update'] or sorted(ROOT.glob('*.md'))
    sys.exit(sum(check(c, update) for c in chapters) > 0)


if __name__ == '__main__':
    main()
