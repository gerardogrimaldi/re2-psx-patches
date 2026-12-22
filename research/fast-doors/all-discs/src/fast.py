import json
def patches(**k):
    d=json.load(open('fast.json')); return [(a,bytes.fromhex(b)) for a,b in d['code']],d['sym']
