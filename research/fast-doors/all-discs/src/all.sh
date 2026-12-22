# all.sh part parts : checks doors number i with i % parts = part*7 .. part*7+6 on seven emulators
P=$1; N=$2; rm -f v_?.txt
for i in 0 1 2 3 4 5 6; do (LAB=lab$((i+2)) timeout 110 python verify.py v_${P}_$i.json $((P*7+i))/$((N*7)) > v_$i.txt 2>&1) & done; wait; cat v_?.txt | cut -c1-420
