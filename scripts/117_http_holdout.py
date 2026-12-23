"""Index a deterministic remote sample in memory. Save no raw requests."""
import hashlib
import io
import json
from pathlib import Path
import zipfile

import httpx

ROOT = Path(__file__).resolve().parents[1]
URL = "https://downloads.openappsec.io/waf-comparison-project/legitimate.zip"
ETAG = '"7f7b53e6e8d780e4d390c8070bffce88-71"'
SIZE = 1203983791


class RemoteZip(io.RawIOBase):
    def __init__(self, client):
        self.client = client
        self.pos = 0
        self.start = 0
        self.buf = b""

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (0, self.pos, SIZE)[whence] + offset
        if not 0 <= self.pos <= SIZE:
            raise OSError("Invalid range")
        return self.pos

    def read(self, n=-1):
        n = SIZE-self.pos if n < 0 else min(n, SIZE-self.pos)
        if not n:
            return b""
        if n > 8_000_000:
            raise ValueError("Range too large")
        if not self.start <= self.pos <= self.start+len(self.buf)-n:
            self.start = self.pos
            end = min(SIZE, self.pos+max(131072, n+512))-1
            with self.client.stream("GET", URL, headers={
                    "Range": f"bytes={self.pos}-{end}", "If-Match": ETAG}) as resp:
                if (resp.status_code != 206 or resp.headers.get("etag") != ETAG
                        or resp.headers.get("content-range") != f"bytes {self.pos}-{end}/{SIZE}"):
                    raise ValueError("Unexpected remote revision or range")
                self.buf = resp.read()
        index = self.pos-self.start
        self.pos += n
        return self.buf[index:index+n]


def members(z):
    files = [item for item in z.infolist() if item.filename.endswith(".json")
             and 10000 <= item.compress_size <= 500000 and item.file_size < 8000000]
    return sorted(files, key=lambda item: hashlib.sha256(item.filename.encode()).digest())[:16]


def query_values(row):
    from urllib.parse import parse_qsl
    import re
    if row.get("method") != "GET" or not isinstance(row.get("url"), str):
        return []
    try:
        fields = parse_qsl(row["url"].partition("?")[2].partition("#")[0],
                           max_num_fields=16, errors="strict")
    except ValueError:
        return []
    if any(re.search("user|mail|pass|token|auth|key|session|phone|cookie|address|secret", k, re.I)
           or len(v) > 200 or "@" in v for k, v in fields):
        return []
    return [v for _, v in fields if v]


def main():
    from contextlib import closing
    import runpy
    import sqlite3
    import numpy as np
    dev = runpy.run_path(str(ROOT / "scripts/113_http_v10.py"))
    from sqliguard.dataio import group_key
    prior = dev["prior"]
    excluded = dev["exclude"]()
    with np.load(ROOT / "data/processed/v10/dev.npz") as cache:
        fingerprints = set(cache["keys"].tolist())
    f4 = ROOT / "data/frozen/f4_vi_v1.jsonl"
    manifest = json.loads((ROOT / "reports/f4_vi_manifest.json").read_text())
    if hashlib.sha256(f4.read_bytes()).hexdigest() != manifest["sha256"]:
        raise ValueError("F4 changed")
    excluded.update(group_key(json.loads(line)["text"]) for line in f4.read_text("utf8").splitlines())
    files, index = [], []
    total = 0
    with closing(sqlite3.connect(prior["DB"].as_uri()+"?mode=ro", uri=True)) as db, \
            httpx.Client(timeout=60) as client, zipfile.ZipFile(RemoteZip(client)) as z:
        if db.execute("SELECT COUNT(*) FROM prior").fetchone()[0] != 2715700:
            raise ValueError("Incomplete inventory")
        for i, item in enumerate(members(z)):
            raw = z.read(item)
            files.append(hashlib.sha256(raw).hexdigest())
            rows = json.loads(raw)
            if not isinstance(rows, list):
                raise ValueError("Unexpected schema")
            total += len(rows)
            for j, row in enumerate(rows):
                keys = {group_key(s) for s in query_values(row)}
                if not keys or "" in keys or keys & excluded:
                    continue
                if any(prior["digest"](k).hex() in fingerprints or db.execute(
                        "SELECT 1 FROM prior WHERE k=?", (prior["digest"](k),)).fetchone()
                       for k in keys):
                    continue
                excluded.update(keys)
                index.append((i, j))
    if not index:
        raise ValueError("No eligible groups")
    path = ROOT / "data/frozen/http_normal_v1.json"
    payload = json.dumps(dict(etag=ETAG, files=files, rows=index), sort_keys=True).encode()
    if path.exists() and path.read_bytes() != payload:
        raise ValueError("Holdout changed. Preserve the old version")
    if not path.exists():
        with path.open("xb") as out:
            out.write(payload)
    report = dict(url=URL, etag=ETAG, files=len(files), raw=total, retained=len(index),
                  overlap=0, sha256=hashlib.sha256(payload).hexdigest(), status="unscored")
    print(report)
    (ROOT / "reports/http_normal_manifest.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
