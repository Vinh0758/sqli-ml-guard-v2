"""Lock experimental HTTP priorities without using the historical HTTP test."""
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
runpy.run_path(str(ROOT / "scripts/107_select_v8.py"))
from sqliguard.http_priority import choose


def main():
    ref = json.loads((ROOT / "reports/v9_selection.json").read_text())
    data = ROOT / "data/processed"
    with np.load(data / "v10/dev.npz") as pos, np.load(data / "v9/http.npz") as neg:
        if any(d["hashes"].tolist() != ref["hashes"] for d in (pos, neg)):
            raise ValueError("Different weights")
        if not np.all(pos["y"] == 1) or len(np.unique(pos["keys"])) != len(pos["y"]):
            raise ValueError("Unexpected positive groups")
        chosen, trials = choose((pos["cnn"], pos["lr"]), (neg["cnn"], neg["lr"], neg["starts"]))
        result = dict(positive=len(pos["lr"]), negative=len(neg["starts"]),
                      hashes=ref["hashes"], selected=chosen, trials=trials)
    print(chosen)
    (ROOT / "reports/v10_selection.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
