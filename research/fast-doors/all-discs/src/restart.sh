# restart.sh : new disc, all fast copies started again
for n in 2 3 4 5 6 7 8; do LAB=lab$n python -c "
import sys; sys.path.insert(0,'.')
from lab import Lab
Lab().stop()" & done; wait
python mkdisc2.py || exit 1
for n in 2 3 4 5 6 7 8; do python restate.py lab$n "../fast/Resident Evil 2 (USA) (Disc 1).cue" >/dev/null; LAB=lab$n timeout 60 python boot.py "$J/fast/Resident Evil 2 (USA) (Disc 1).cue" 9 >/dev/null & done; wait
