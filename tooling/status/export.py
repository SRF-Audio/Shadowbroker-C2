import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import snapshot as snap


def export(client, config, now):
    snapshot = snap.build(client, lambda: None, config)
    snapshot["heartbeat_at"] = now.isoformat()
    ancestor = snap.collect.ancestry(client, config["fork"])
    rows = snap.table.build_rows(snapshot, ancestor, config["owner"], now)
    meta = {
        "generated_at": now.isoformat(),
        "fork": config["fork"],
        "upstream": config["upstream"],
        "sources": snapshot["sources"],
        "coverage": snap.table.coverage(rows, snapshot),
        "cluster": "not included in this export, rows that depend on the cluster show it as unavailable",
    }
    return {"meta": meta, "rows": rows}


def main():
    config = json.loads(os.environ["STATUS_CONFIG"])
    client = snap.collect.GitHub(os.environ["GITHUB_TOKEN"])
    data = export(client, config, datetime.now(timezone.utc))
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    print(f"{len(data['rows'])} rows saved")


if __name__ == "__main__":
    main()
