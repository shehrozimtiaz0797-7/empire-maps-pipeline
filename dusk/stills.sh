# stills.sh story plan out width samples shots...   one small picture per shot, for looking (run from the folder dusk)
S=$1;P=$2;O=$3;W=$4;N=$5;shift 5;mkdir -p $O
for i in "$@";do F=$(python3 -c "import json,sys;a,b=json.load(open('$P'))['ranges'][$i];print(int(a+(b-a)*${U:-.72}))");timeout 400 python3 render.py $S $P $i $F-$F $O/t$i $N $W 2>&1|grep -E "Error|error|line [0-9]+, in"|grep -v "^Fra"|tail -3;cp $O/t$i/f*.png $O/s$(printf %02d $i).png 2>/dev/null||echo "shot $i failed";done
