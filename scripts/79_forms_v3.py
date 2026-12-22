"""Supplementary offline survey of POST form values, outside middleware coverage."""
from pathlib import Path
import json
import re
import runpy
import sys
from urllib.parse import parse_qs
from zipfile import ZipFile

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from sqliguard.cascade import Cascade
from sqliguard.routing import V2, load_candidate
from sqliguard.dataio import group_key


def flagged_form(record):
    sections = re.split(rb"(?m)^--[\da-fA-F]+-([A-Z])--\r?\n",record)
    parts = dict(zip(sections[1::2],sections[2::2]))
    head = parts.get(b"B",b"")
    if not head.startswith(b"POST ") or not re.search(
            rb"(?im)^Content-Type:\s*application/x-www-form-urlencoded(?:;|\s|$)",head):
        return []
    body = parts.get(b"C",b"").rstrip(b"\r\n")
    if not body or len(body)>65536:
        return []
    try:
        parsed = parse_qs(body.decode(),keep_blank_values=True,errors="strict",max_num_fields=128)
    except ValueError:
        return []
    names = set()
    for line in parts.get(b"H",b"").splitlines():
        if line.startswith(b"Message:") and re.search(rb'\[id "942\d{3}"\]',line):
            names.update(re.findall(rb"found within ARGS:([A-Za-z0-9_.-]+):",line))
    query = head.splitlines()[0].split(b" ")[1].partition(b"?")[2]
    try:
        other = parse_qs(query.decode(),keep_blank_values=True,errors="strict")
    except ValueError:
        return []
    return [parsed[n][0] for n in sorted(k.decode() for k in names)
            if n not in other and len(parsed.get(n,[]))==1 and
            not re.search("pass|secret|token|email|cookie|auth|session",n,re.I)]


def main():
    torch.set_num_threads(2)
    module = runpy.run_path(str(ROOT/"scripts/72_split_v2.py"))
    known = module["reserved"]()
    for file in ("interim/v2_titles.csv","interim/v2_rb.csv"):
        d = module["read"](file)
        known.update(d.iloc[:,0].map(group_key))
    values = []
    with ZipFile(ROOT/"data/raw/zenodo_17178461.zip") as z:
        for item in z.infolist():
            for r in re.split(rb"(?m)^--[\da-fA-F]+-A--\r?\n",z.read(item)):
                if b'\nPOST ' in r and b'[id "942' in r:
                    values.extend(flagged_form(r))
    chosen = {}
    for v in values:
        key = group_key(v)
        if key and key not in known and len(v)<=1000:
            chosen.setdefault(key,v)
    v3 = load_candidate(ROOT/"models")
    v2 = Cascade(v3.lr,v3.cnn,v3.vocab,*V2)
    report = dict(matched_values=len(values),new_groups=len(chosen),
                  v2_alerts=sum(r.label for r in v2.classify(list(chosen.values()))),
                  v3_alerts=sum(r.label for r in v3.classify(list(chosen.values()))))
    print(report)
    (ROOT/"reports/v3_forms.json").write_text(json.dumps(report,indent=2)+"\n","utf8")


if __name__ == "__main__":
    main()
