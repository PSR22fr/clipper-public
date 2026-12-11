#!/bin/bash
# run_all.sh ID... - make Shorts one after another; stop before Claude's weekly usage passes the budget
BUDGET=${BUDGET:-71}
cd /c/Users/rauna/Code/clipper-public
for id in "$@"; do
  used=$(python -c "import json;d=json.load(open('C:/Users/rauna/.claude/jobs-tools/claude-usage.json'));print(next(l['percentUsed'] for l in d['limits'] if l['kind']=='seven_day'))")
  if [ "$used" -ge "$BUDGET" ]; then echo "STOP before $id: weekly usage $used% >= $BUDGET%"; break; fi
  echo "== $id (weekly $used%)"
  python tools/make_short.py "$id" > "out/$id.log" 2>&1 && tail -1 "out/$id.log" || echo "FAILED $id (see out/$id.log)"
done
echo ALL-DONE
