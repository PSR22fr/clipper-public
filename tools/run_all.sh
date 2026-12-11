#!/bin/bash
# run_all.sh ID... - make Shorts one after another; stop before Claude's weekly usage passes the budget
BUDGET=${BUDGET:-84}
cd /c/Users/rauna/Code/clipper-public
for id in "$@"; do
  used=$(python -c "import json;print(int(json.load(open('C:/Users/rauna/.claude/usage-now.json'))['week'] or 0))")
  if [ "$used" -ge "$BUDGET" ]; then echo "STOP before $id: weekly usage $used% >= $BUDGET%"; break; fi
  echo "== $id (weekly $used%)"
  python tools/make_short.py "$id" > "out/$id.log" 2>&1 && tail -1 "out/$id.log" || echo "FAILED $id (see out/$id.log)"
done
echo ALL-DONE
