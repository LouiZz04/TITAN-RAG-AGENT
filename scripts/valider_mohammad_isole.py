"""Run Mohammad's unchanged validator, routing its Python subprocesses to Bubblewrap."""
from pathlib import Path
import runpy
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from verifdoc.sandbox import Sandbox


def isolated_run(args, **kwargs):
    if not isinstance(args,list) or len(args)!=2 or args[0]!=sys.executable:
        raise RuntimeError('Sous-processus non prévu par le validateur de Mohammad')
    result=Sandbox()._run(Path(args[1]).read_text())
    return subprocess.CompletedProcess(args,0 if result['status']=='ok' else 1,
                                       result.get('stdout',''),result.get('stderr','') or result['status'])


if __name__=='__main__':
    original=subprocess.run
    try:
        subprocess.run=isolated_run
        runpy.run_path(str(ROOT/'scripts/valider_lot_mohammad.py'),run_name='__main__')
    finally:
        subprocess.run=original
