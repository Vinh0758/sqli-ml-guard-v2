"""Single-user Zenodo review. Run with python web/review.py."""
import csv
import io
import os
from pathlib import Path
import runpy
import tempfile
from threading import Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field
from typing import Literal
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
MANUAL = ROOT / "data/interim/zenodo_manual.csv"
ORIGIN = "http://127.0.0.1:8765"
WHY = {
    "delay_context": "Có dấu hiệu yêu cầu cơ sở dữ liệu chờ hoặc thực hiện tác vụ tốn thời gian. Chuỗi này không chứng minh máy chủ đã thực sự bị chậm.",
    "combined_query": "Có từ khóa kết hợp nhiều truy vấn lấy dữ liệu. Cần phân biệt với ví dụ SQL do người dùng nhập hợp lệ.",
    "metadata_query": "Câu truy vấn nhắc đến cấu trúc hoặc phiên bản cơ sở dữ liệu. Cần biết trường nhập có cho phép SQL hay không.",
    "xml_expression": "Hàm xử lý XML đi cùng biểu thức SQL. Chưa có phản hồi máy chủ để xác minh lỗi.",
    "conditional_expression": "Dấu nháy, toán tử logic và phép so sánh cùng xuất hiện. Chúng có thể làm thay đổi điều kiện truy vấn.",
    "markup_like": "Có dạng thẻ đánh dấu. Dấu nháy và dấu bằng có thể thuộc thuộc tính của thẻ. Chưa đủ bằng chứng SQLi.",
    "partial_structure": "Có một phần cú pháp SQL nhưng thiếu ngữ cảnh để kết luận.",
    "ambiguous_comparison": "Có dấu nháy và phép so sánh. Hai dấu hiệu này cũng xuất hiện trong văn bản hợp lệ.",
    "insufficient": "Quy tắc chưa tìm thấy đủ dấu hiệu. Điều này không đảm bảo đầu vào an toàn.",
}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def dataset():
    source = runpy.run_path(str(ROOT / "scripts/14_review_zenodo.py"))
    df = source["load_rows"]()
    sample = df.sample(n=(len(df)+9)//10, random_state=42)
    predictions = {r["id"]: r for r in read_csv(ROOT / "reports/zenodo_review.csv")}
    return {r.id: dict(text=source["preview"](r.s),
                       why=WHY[predictions[r.id]["reason"]],
                       lr=int(predictions[r.id]["lr"]), svm=int(predictions[r.id]["svm"]))
            for r in sample.itertuples()}


class Decision(BaseModel):
    decision: Literal["sqli", "other", "unsure"]
    note: str = Field(default="", max_length=500)


def create_app(items, path=MANUAL):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])
    lock = Lock()

    def rows():
        data = read_csv(path)
        if [r["id"] for r in data] != list(items) or any(
            r["decision"] not in ("", "sqli", "other", "unsure") for r in data
        ):
            raise HTTPException(409, "Danh sách hoặc nhãn đã thay đổi. Kiểm tra CSV.")
        return data

    def view(data):
        return [dict(**r, **(items[r["id"]] if r["decision"] else
                              {"text": items[r["id"]]["text"]})) for r in data]

    @app.middleware("http")
    async def privacy(request: Request, call_next):
        if request.method == "POST" and (request.headers.get("origin") != ORIGIN or
                                          request.headers.get("x-review") != "1"):
            return Response(status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'")
        return response

    @app.get("/")
    def home():
        return HTMLResponse(Path(__file__).with_name("review.html").read_text("utf8"))

    @app.get("/review.js")
    def javascript():
        return Response(Path(__file__).with_name("review.js").read_text("utf8"),
                        media_type="text/javascript")

    @app.get("/rows")
    def get_rows():
        return view(rows())

    @app.post("/rows/{key}")
    def save(key: str, body: Decision):
        with lock:
            data = rows()
            row = next((r for r in data if r["id"] == key), None)
            if not row:
                raise HTTPException(404, "Không tìm thấy mẫu.")
            if row["decision"]:
                raise HTTPException(409, "Mẫu đã được lưu. Hãy tải lại trang.")
            note = body.note.strip()
            if note.startswith(("=", "+", "-", "@")):
                note = "'" + note
            row.update(decision=body.decision, note=note)
            with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf8",
                                             newline="", delete=False) as f:
                writer = csv.DictWriter(f, fieldnames=["id", "decision", "note"])
                writer.writeheader()
                writer.writerows(data)
            try:
                os.replace(f.name, path)
            except OSError:
                Path(f.name).unlink(missing_ok=True)
                raise HTTPException(409, "Không lưu được. Hãy đóng CSV nếu đang mở trong Excel.")
            return view(data)

    @app.get("/report.csv")
    def export():
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["id", "decision", "lr", "svm", "explanation"])
        for r in view(rows()):
            writer.writerow([r["id"], r["decision"], r.get("lr", ""), r.get("svm", ""),
                             r.get("why", "")])
        return Response(buf.getvalue().encode("utf-8-sig"), media_type="text/csv",
                        headers={"Content-Disposition": "attachment; filename=zenodo_review_progress.csv"})
    return app


if __name__ == "__main__":
    uvicorn.run(create_app(dataset()), host="127.0.0.1", port=8765, access_log=False)
