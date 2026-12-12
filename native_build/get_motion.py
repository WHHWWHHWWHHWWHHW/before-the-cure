"""Retrieve the three motion sources only when rebuilding the rig, never at runtime."""
from pathlib import Path
import subprocess
folder=Path(__file__).resolve().parent/'cache'/'motion'
folder.mkdir(parents=True,exist_ok=True)
base='https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/09a07f54f3bbb58797325f009282d0b2048a2871/'
for name in ('READMEFIRST.txt','data/007/07_01.bvh','data/016/16_35.bvh','data/009/09_01.bvh'):
    dest=folder/Path(name).name
    if not dest.is_file():subprocess.run(['curl','--fail','-L',base+name,'-o',str(dest)],check=True)
