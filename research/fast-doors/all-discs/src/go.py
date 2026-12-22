"""go.py step ...  steps: key names, wait:N, shot, hold:key:sec, read:addr:len"""
import sys,time; sys.path.insert(0,str(__import__('pathlib').Path(__file__).parent))
from lab import Lab
L=Lab()
for s in sys.argv[1:]:
    k,*r=s.split(':')
    if k=='wait': time.sleep(float(r[0]))
    elif k=='shot': print(L.shot())
    elif k=='hold': L.tap(r[0],float(r[1]),.3)
    elif k=='read': print(r[0], L.peek(int(r[0],16),int(r[1])).hex())
    else: L.tap(k,after=.7)
