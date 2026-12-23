#!/bin/bash
set -eu
cd "$(dirname "$0")"
source env.sh
kubectl --context kind-dwell-lab -n monitoring exec deployment/investigator -- python -c '
from pathlib import Path
import json
for p in sorted(Path("/reports").glob("*.json"),key=lambda p:p.stat().st_mtime,reverse=True)[:20]:
 r=json.loads(p.read_text())
 print(r["id"],r["evidence"]["alert"],r["evidence"]["active_at"],r["diagnosis"],r["narrative"],sep="\n")
'
