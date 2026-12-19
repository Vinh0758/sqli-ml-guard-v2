"""Local demonstration of bound values. No external requests or label updates."""
from contextlib import closing
from pathlib import Path
import html
import json
import runpy
import sqlite3

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
PRODUCTS = ("Bút mực", "Sổ O'Brien", "Áo 100% cotton", "Sách nhập môn SQL")
SQL = "SELECT name FROM products WHERE name = ?"


def lookup(value):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE products(name TEXT PRIMARY KEY)")
        db.executemany("INSERT INTO products VALUES (?)", [(n,) for n in PRODUCTS])
        db.execute("PRAGMA query_only=ON")
        return [row[0] for row in db.execute(SQL, (value,))]


def check(values):
    total = matches = correct = 0
    for value in values:
        rows = lookup(value)
        total += 1
        matches += bool(rows)
        correct += rows == [n for n in PRODUCTS if n == value]
    return dict(total=total, exact_behavior=correct, catalog_matches=matches)


def audit():
    tools = runpy.run_path(str(ROOT / "scripts/14_review_zenodo.py"))
    df = tools["load_rows"]()
    sample = df.sample(n=(len(df)+9)//10, random_state=42)
    result = {"engine": "SQLite", "query": SQL, "all": check(df.s),
              "subset": check(sample.s), "controls": check(PRODUCTS),
              "scope": "Exact equality only. No labels inferred."}
    (ROOT / "reports/binding_lab.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    return result


def create_app(report):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])

    @app.get("/")
    def page(q: str = Query(default="Sổ O'Brien", max_length=1000)):
        found = lookup(q)
        msg = "Tìm thấy " + html.escape(found[0]) if found else "Không có tên trùng khớp"
        a, b = report["all"], report["subset"]
        return HTMLResponse(f"""<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SQLi Guard · Kiểm tra truy vấn</title>
<style>
body{{margin:0;background:#edf3f5;color:#173446;font:16px/1.6 'Segoe UI',sans-serif}}
main{{max-width:800px;margin:4vh auto;padding:16px}}
section{{background:white;padding:24px;border-radius:16px;margin:18px 0}}
b,strong{{color:#006957}}h1,h2,p{{margin:6px 0 14px}}h2{{font-size:20px}}
code{{display:block;background:#102f41;color:#cdfff4;padding:16px;border-radius:8px;overflow-wrap:anywhere}}
input,button{{padding:12px;border:1px solid #9bb5bc;border-radius:8px;font:inherit;max-width:100%;box-sizing:border-box}}
button{{background:#006957;color:white;cursor:pointer}}input{{width:65%}}a{{color:#006957}}
</style><main><b>SQLi Guard / Lab cục bộ</b><h1>Giá trị nhập vào được xử lý thế nào?</h1>
<section><h2>Kho sản phẩm giả lập</h2><p>{html.escape(' · '.join(PRODUCTS))}</p>
<form><input name="q" aria-label="Tên sản phẩm" maxlength="1000" value="{html.escape(q, quote=True)}">
<button>Tìm tên</button></form><p><strong>{msg}</strong></p><code>{SQL}</code>
<p>SQLite nhận tên sản phẩm riêng tại vị trí dấu hỏi. Dấu nháy trong O'Brien vẫn là một phần của tên.</p>
Không nhập dữ liệu cá nhân. Từ khóa tìm kiếm xuất hiện trên thanh địa chỉ.</section>
<section><h2>Đối chiếu tự động với phép so sánh văn bản</h2>
<p><strong>{a['exact_behavior']} / {a['total']}</strong> giá trị Zenodo cho kết quả đúng như so sánh tên trong Python.
Trong đó có <strong>{b['exact_behavior']} / {b['total']}</strong> mẫu của phiên rà nhãn.</p>
<p>Số giá trị trùng tên sản phẩm trong toàn bộ tập là {a['catalog_matches']}. Đã kiểm tra riêng cả bốn tên hợp lệ.</p>
<p>Phép thử chỉ kiểm tra truy vấn này. Cả đầu vào vô hại và chuỗi có ý định tấn công đều có thể trả về kết quả rỗng.
Không dùng kết quả để gán nhãn SQLi.</p></section>
<a href="http://127.0.0.1:8765/">Quay về trang rà nhãn</a></main></html>""",
            headers={"Cache-Control":"no-store", "Referrer-Policy":"no-referrer",
                     "Content-Security-Policy":"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'"})
    return app


if __name__ == "__main__":
    uvicorn.run(create_app(audit()), host="127.0.0.1", port=8766, access_log=False)
