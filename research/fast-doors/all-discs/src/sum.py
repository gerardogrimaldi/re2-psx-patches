import json
r=sum((json.load(open(f't{k}.json')) for k in (1,2,3,4)),[])
f=[x['frames'] for x in r if x.get('frames')]
print('doors',len(r),'timed',len(f),'files',sum(x.get('files',0) for x in r),'wrong',sum(len(x.get('bad',[])) for x in r),'wrong room',[x['door'] for x in r if x.get('arrived') and x['arrived']!=x['door'].split('>')[1]][:8],'avg',f and round(sum(f)/len(f)/59.83,2))
for x in [x for x in r if not x.get('frames') or x['frames']>330][:14]:
    print(x['door'],x.get('frames') and round(x['frames']/59.83,2),x.get('over'),x.get('alive'),x.get('files'),x.get('problem','')[:60])
import collections
print('read the normal way', collections.Counter(n.split('+')[0] for x in r for n,z in x.get('normal',[])).most_common(8))
