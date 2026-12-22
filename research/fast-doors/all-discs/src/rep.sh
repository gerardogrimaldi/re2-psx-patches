# rep.sh lab cue tag times : new game again and again; -> where each run ended
i=$1
for n in $(seq $4); do
  LAB=lab$i python -c "
import sys; sys.path.insert(0,'.')
from lab import Lab
Lab().stop()"
  LAB=lab$i timeout 60 python boot.py "$2" 8 >/dev/null 2>&1; LAB=lab$i timeout 200 python newrun.py >/dev/null 2>&1
  a=$(LAB=lab$i timeout 100 python st.py 8 | head -1); b=$(LAB=lab$i timeout 100 python st.py 8 | head -1)
  echo "$3 run $n: ${b#frames * }  (before: ${a#*byte })"
done
