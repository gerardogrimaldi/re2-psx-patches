import sys,time; sys.path.insert(0,'.')
from lab import Lab
from pathlib import Path
import os
os.environ.setdefault('LABS', str(Path(__file__).parent))
L=Lab(os.environ.get('LAB','lab4'))
def shot(name):
    import shutil; p=L.shot(); 
    if p: shutil.copy(p, Path(__file__).parent/(name+'.png'))
    print(name,p)
