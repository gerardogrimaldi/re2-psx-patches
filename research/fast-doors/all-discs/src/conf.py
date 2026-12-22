"""what differs from disc to disc: profile.json in the work folder"""
import json; from pathlib import Path
C=json.load(open(Path(__file__).with_name('profile.json')))
def M(a):
    """address on SLUS-00421 -> the same thing on this disc"""
    k=hex(a)
    if k in C['addr']:
        assert C['addr'][k] is not None,f'no address for {k}'; return C['addr'][k]
    for d in (4,-4):                       # the second word of a table pair
        if hex(a-d) in C['addr']: return C['addr'][hex(a-d)]+d
    raise KeyError(k)
ORIG=Path(C['orig']) if 'orig' in C else None; PATCHED=Path(C['patched']) if 'patched' in C else None
def T(a):
    """for the test tools: an address that only feeds a report may be missing"""
    try: return M(a)
    except (KeyError,AssertionError): return 0x80010000
