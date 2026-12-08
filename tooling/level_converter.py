##################################
# Conqu3red https://github.com/Conqu3red/PolyEditor/blob/master/editor.py (also contains levels/PolyConverter.exe)
# Edited by Ryan O'Mullan
#	- PolyConverter.exe must be in the same directory as the levels 
##################################

from pathlib import Path
from subprocess import run, TimeoutExpired

POLYCONVERTER = Path("/home/rpomullan/utah/fem/proj/levels/PolyConverter.exe")
SUCCESS_CODE = 0

def run_polyconverter(levels_dir=None, timeout=120):
    levels_dir = Path(levels_dir) if levels_dir else POLYCONVERTER.parent
    program = run(
        [str(POLYCONVERTER)],      
        cwd=levels_dir,           
        input=b"\n",               
        capture_output=True,
    )
    
    out = program.stdout.decode(errors="replace").strip()
    err = program.stderr.decode(errors="replace").strip()
    if program.returncode != SUCCESS_CODE:
        raise RuntimeError(f"ERROR | conversion failed | {out}\n{err}".strip())
    return out

if __name__ == "__main__":
    print(run_polyconverter())