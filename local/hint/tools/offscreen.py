import sys,time,ctypes as c; sys.path.insert(0,'.')
from go import *
def hide():
    """keep the test window off the desktop so nobody plays it by mistake"""
    for _ in range(20):
        h=L.window()
        if h: break
        time.sleep(.5)
    c.windll.user32.SetWindowPos(h,0,-4000,100,0,0,0x0001|0x0004|0x0010)    # keep size and order, do not activate
