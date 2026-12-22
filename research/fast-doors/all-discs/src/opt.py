"""opt.py key ... : press keys on the Option screen; after each say where the highlight is and what is switched"""
import sys,time,struct; sys.path.insert(0,'.')
from auto import *
import optstate
L=Lab()
def state(): return optstate.state(L)
for k in sys.argv[1:]:
    if k=='shot': print(L.shot()); continue
    if k!='.': L.tap(k,after=2.5 if k in ('select','s','enter','q') else .5)
    print(k,'->',state())
