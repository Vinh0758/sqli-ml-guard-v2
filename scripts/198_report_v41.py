"""Build the Vietnamese progress report with python-docx."""
import csv
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

out = Path(__file__).resolve().parents[1] / "reports"
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Inches(1)
for name, size in [("Normal", 12), ("Heading 1", 17), ("Heading 2", 14)]:
    style = doc.styles[name]
    style.font.name = "Times New Roman"
    fonts = style.element.rPr.rFonts
    for k in list(fonts.attrib):
        if "theme" in k.lower():
            del fonts.attrib[k]
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor.from_string("000000")
    fmt = style.paragraph_format
    fmt.space_before = Pt(9 if size == 14 else 0)
    fmt.space_after = Pt(6)
    fmt.line_spacing = 1.1
sec.header.paragraphs[0].add_run("SQLi GUARD     /     ĐỒ ÁN TỐT NGHIỆP                                      25.12.2026").font.size = Pt(10)
footer = sec.footer.paragraphs[0]
footer.alignment = 2
footer.add_run("Tiến độ nghiên cứu     •     ").font.size = Pt(10)
field = OxmlElement("w:fldSimple")
field.set(qn("w:instr"), "PAGE")
footer._p.append(field)
p = doc.add_paragraph


def chapter(title):
    doc.add_heading(title, 1).paragraph_format.page_break_before = True


def h(title):
    doc.add_heading(title, 2)


def table(rows, widths):
    t = doc.add_table(rows=0, cols=len(widths))
    t.autofit = False
    t.style = "Table Grid"
    borders = OxmlElement("w:tblBorders")
    for edge in "top bottom left right insideH insideV".split():
        b = OxmlElement("w:" + edge)
        for key, value in dict(val="single", sz="4", color="D9D9D9").items():
            b.set(qn("w:"+key), value)
        borders.append(b)
    t._tbl.tblPr.append(borders)
    for col, width in zip(t.columns, widths):
        col.width = Inches(width)
    for i, values in enumerate(rows):
        row = t.add_row()
        if not i:
            row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for j, (cell, value) in enumerate(zip(row.cells, values)):
            cell.width = Inches(widths[j])
            if not i:
                shade = OxmlElement("w:shd")
                shade.set(qn("w:fill"), "E2ECF4")
                cell._tc.get_or_add_tcPr().append(shade)
            par = cell.paragraphs[0]
            par.paragraph_format.space_before = par.paragraph_format.space_after = Pt(4)
            if j and len(widths) > 2:
                par.alignment = 2
            r = par.add_run(value)
            r.bold = not i
            r.font.size = Pt(11)


def source(s):
    par = p()
    par.paragraph_format.space_before = Pt(9)
    r = par.add_run("Tài liệu đối chiếu  •  " + s)
    r.italic = True
    r.font.size = Pt(10)


blocks = (out / "v40_tables.md").read_text(encoding="utf8").split("\n\n")


def data(n):
    block = [s for s in blocks if s.startswith("|")][n]
    return [[v.strip() for v in line.strip("|").split("|")] for line in block.splitlines()[2:]]


doc.add_heading("Phát hiện SQL Injection với SQLi Guard", 1)
p("Báo cáo tiến độ nghiên cứu từ V1 đến V40").runs[0].bold = True
p("Đồ án đánh giá khả năng phân biệt đầu vào bình thường và đầu vào có dấu hiệu SQL Injection (SQLi). Hai sai sót cần theo dõi riêng là bỏ lọt SQLi và cảnh báo nhầm yêu cầu hợp lệ.")
h("Kết quả chính")
p("V31 là ứng viên phù hợp khi cần cân bằng khả năng phát hiện và số cảnh báo phải xử lý. V31b phát hiện nhiều SQLi hơn trên một số nguồn. Riêng trên ECML, để phát hiện thêm 11 trường hợp, V31b phát sinh thêm 81 cảnh báo nhầm.")
p("Bảng dưới trình bày trung bình trên sáu nguồn có đủ hai lớp. Đơn vị là phần trăm. Khoảng trong ngoặc vuông là khoảng tin cậy 95%.")
table([["Chỉ số", "V31", "V31b"]] + [r[:3] for r in data(0)], [1.6, 2.45, 2.45])
h("Cách đọc kết quả")
p("Precision cho biết trong số cảnh báo có bao nhiêu phần trăm là SQLi. Recall đo tỷ lệ SQLi được phát hiện. F1 là trung bình điều hòa của hai chỉ số. Tỷ lệ báo nhầm dùng toàn bộ mẫu bình thường làm mẫu số.")
p("Mỗi nguồn có trọng số bằng nhau. Nhóm nghiên cứu tính F1 riêng từng nguồn rồi lấy trung bình. Cách tính này hạn chế ảnh hưởng của nguồn lớn như ModSec.")
h("Phạm vi kết luận")
p("Các kết quả phục vụ chọn ứng viên. Tập kiểm định cuối vẫn được giữ riêng. Chưa có cơ sở để suy ra hiệu quả trên lưu lượng thực tế của một dịch vụ cụ thể.")
source("reports/v40_method.md và reports/v40_tables.md")

chapter("1. Từ mô hình cơ sở đến phối hợp điểm số")
p("V1 chia dữ liệu Kaggle theo nhóm với tỷ lệ 80/20 và hạt giống ngẫu nhiên 42. Việc giữ các mẫu cùng nhóm ở một phía giúp hạn chế ảnh hưởng của chuỗi gần trùng.")
table([["Kaggle", "Bình thường", "SQLi", "Tổng"], ["Huấn luyện", "2.396", "639", "3.035"], ["Xác thực", "599", "160", "759"]], [2, 1.8, 1.3, 1.4])
h("Các thử nghiệm từ V1 đến V19")
table([["Phiên bản", "Thay đổi và mục tiêu"],
["V1", "So sánh hồi quy logistic, máy véc-tơ hỗ trợ (SVM), mạng tích chập ký tự (Char-CNN) và cách xử lý theo tầng."],
["V2–V3", "Bổ sung RbSQLi đã lọc và văn bản tiếng Việt từ ViWiki. Thử phân luồng đầu vào cho các mô hình."],
["V4–V7", "Mở rộng dữ liệu cho Char-CNN. Tập nền tăng từ 177.009 mẫu ở V6 lên 182.727 mẫu ở V7."],
["V8", "Đánh giá ngưỡng quyết định và biến động khi thay đổi hạt giống huấn luyện qua ba lần chạy."],
["V9–V10", "Đặt trọng tâm vào yêu cầu HTTP để đánh giá các giá trị đầu vào ở cấp yêu cầu."],
["V11–V13", "Kết hợp nhiều điểm dự đoán và thử ràng buộc đơn điệu khi tổng hợp điểm."],
["V14–V16", "Xếp hạng cảnh báo và thử mạng nơ-ron nhiều lớp để hiệu chỉnh quyết định."],
["V17–V19", "Thử SVM trên đặc trưng ký tự để bổ sung tín hiệu cho các mô hình trước rồi kết hợp kết quả."]], [1.25, 5.25])
h("Giới hạn của tập xác thực ban đầu")
p("V40 xác định 376 khóa nhóm từ tập xác thực Kaggle đã được dùng ở V13. Vì vậy, kết quả trên tập này chỉ phù hợp để theo dõi quá trình phát triển.")
source("NOTES.md, reports/v8_training.json và reports/v40_method.md")

chapter("2. Lựa chọn ứng viên từ V20 đến V40")
table([["Phiên bản", "Câu hỏi nghiên cứu và thử nghiệm"],
["V20–V21", "Thử Transformer theo trường dữ liệu, sau đó đối chiếu CNN và Transformer với biểu diễn dài 256 byte."],
["V22–V24", "Cân bằng nguồn, thử chưng cất mô hình, giảm ảnh hưởng của mẫu lặp và rà lại nhãn SQLIA."],
["V25–V27", "Bổ sung ngữ cảnh trường, phân tích trường hợp các mô hình bất đồng và bỏ phép tính dư thừa."],
["V28–V30", "Thử Extra Trees trên năm điểm quyết định, thêm SVM dùng TF-IDF ký tự và kết hợp sáu điểm."],
["V31 và V31b", "Thay đổi trọng số của 64 mẫu CLINC dùng làm đại diện cho đầu vào bình thường từ 1 xuống 0,1."],
["V32–V33", "Thử phân loại cảnh báo hai mức và đặc trưng hình thức. Kết quả HTTP cải thiện nhưng báo nhầm trên ECML tăng từ 427 lên 970."],
["V34–V36", "Giới hạn độ sâu cây, điều chỉnh trọng số nhóm và bổ sung 203 mẫu thường từ OJS. Giữ riêng 87 mẫu OJS."],
["V37–V38", "Xếp hạng 15 phiên bản trên tám nguồn khảo sát, sau đó kiểm tra tính tương đương khi tăng tốc suy luận."],
["V39–V40", "Đo hiệu năng theo lô, kiểm tra giao nhau giữa các tập và ước lượng độ bất định của chênh lệch giữa hai ứng viên."]], [1.45, 5.05])
h("Điểm khác biệt giữa hai ứng viên")
p("V31 và V31b dùng Extra Trees với 256 cây và hạt giống 42. Tập phát triển gồm 495 mẫu, trong đó có 151 mẫu SQLi và 344 mẫu thường. Quá trình đánh giá chia năm phần theo nhóm.")
p("Việc giảm trọng số mẫu thường đại diện làm thay đổi quyết định ở một số nguồn. Để đánh giá chi phí của thay đổi này, cần đếm cả số cảnh báo sai và số SQLi bỏ lọt.")
source("NOTES.md, các mục V20–V40 và reports/v40_tables.md")

chapter("3. Dữ liệu và mức bao phủ nhóm SQLi")
p("Tập huấn luyện nền V7 gồm 182.727 mẫu thuộc 182.671 nhóm. Trong đó có 102.310 mẫu bình thường và 80.417 mẫu mang nhãn SQLi. Bảng kiểm kê V41 phân tách số mẫu theo nguồn và nhãn hiện có.")
rows = list(csv.reader((out / "v41_coverage.csv").read_text(encoding="utf-8-sig").splitlines()))
table([["Nhãn", "Kaggle", "RbSQLi", "SQLIA", "ViWiki", "Tổng"]] +
      [[r[0]] + [f"{int(v):,}".replace(",", ".") for v in r[1:]] for r in rows[1:]],
      [1.57, .87, 1.05, .9, .95, 1.16])
h("Những nhóm cần kiểm tra kỹ")
p("Cả 22.893 mẫu mang nhãn stacked đều đến từ RbSQLi. Số lượng lớn ở một nguồn chưa cho biết mô hình có nhận ra cùng nhóm ở nguồn khác hay không.")
p("Chỉ 44 mẫu mang nhãn comment_bypass. Một chuỗi có thể có nhiều dấu hiệu cùng lúc nhưng bảng chỉ ghi một nhãn chính. Vì vậy, chưa thể suy ra tần suất thực tế của kỹ thuật này.")
p("RbSQLi có nhãn theo quy tắc và một phần dữ liệu được AI hỗ trợ. Nhóm other_sqli gồm 16.036 mẫu cần được xem xét khi đánh giá độ chi tiết của hệ thống nhãn.")
h("Khảo sát riêng trên 449 câu SQL đầy đủ")
p("Số mẫu phát hiện của V31 và V31b lần lượt là 135 và 141 trên 150 mẫu Boolean, 141 và 146 trên 150 mẫu Error, 140 và 145 trên 149 mẫu Union. Tập này chỉ gồm mẫu dương và khác với giá trị đầu vào HTTP. Không thể dùng nó để ước lượng tỷ lệ báo nhầm.")
source("reports/v41_coverage.csv, NOTES.md các mục V35 và V38")

chapter("4. Sai số theo nguồn và độ tin cậy")
p("V40 so sánh hai ứng viên trên cùng 10.168 yêu cầu. Mỗi cặp số ghi kết quả V31 trước và V31b sau. TP là SQLi phát hiện đúng, FP là báo nhầm, FN là bỏ sót và TN là mẫu thường không bị cảnh báo.")
a, b = data(1), data(3)
assert [r[:2] for r in a] == [r[:2] for r in b]
assert sum(sum(map(int, r[2:])) for r in a) == 10168
table([["Nguồn", "Nhóm", "TP", "FP", "FN", "TN"]] +
      [x[:2] + [u+" / "+v for u, v in zip(x[2:], y[2:])] for x, y in zip(a, b)],
      [1, .78, 1.32, 1.08, .95, 1.37])
h("Ảnh hưởng của từng nguồn")
p("Trên HTTP, V31b phát hiện thêm hai trường hợp với cùng 16 báo nhầm. Trên WAMM, V31b giảm số bỏ sót từ 81 xuống 71 và phát sinh một báo nhầm. Web19 và Micro chỉ có mẫu SQLi nên được tách khỏi trung bình sáu nguồn.")
h("So sánh ghép cặp")
p("V40 lấy mẫu lại theo nhóm 5.000 lần với hạt giống 42, dùng cùng nhóm cho hai phiên bản trong từng lượt. F1 trung bình của V31 cao hơn 1,74 điểm phần trăm, với khoảng tin cậy 95% từ 0,18 đến 5,49 điểm.")
p("Khi bỏ ECML, khoảng tin cậy 95% cho lợi thế F1 của V31 trải từ −0,65 đến 5,63 điểm. Khi bỏ LLM19, khoảng tương ứng là −0,42 đến 1,21 điểm. Cả hai khoảng đều chứa 0. Kết luận về thứ hạng phụ thuộc vào thành phần nguồn.")
source("reports/v40_tables.md, reports/v40_intervals.csv và reports/v40_method.md")

chapter("5. Hiệu năng và kiểm định độc lập")
h("Đo suy luận ngoại tuyến")
p("V39 chạy đồng thời hai ứng viên trên CPU với lô tối đa 16 yêu cầu. Trong 10.368 quyết định từ các lần lặp trên 576 yêu cầu, không ghi nhận thay đổi quyết định. Bộ nhớ cao nhất ghi nhận là 601,6 MiB.")
table([["Luồng gửi", "Trung vị (yêu cầu/giây)", "Độ trễ P95 (ms)"], ["8", "127,4", "79,7–100,2"], ["32", "233,4", "182,7–186,1"]], [1.35, 2.9, 2.25])
p("P95 là mức thời gian mà 95% yêu cầu hoàn tất trong khoảng đó hoặc nhanh hơn. Tăng số luồng giúp xử lý nhiều yêu cầu mỗi giây nhưng cũng làm tăng thời gian chờ. Phép đo chưa bao gồm đường truyền thực tế.")
h("Tình trạng kiểm định tại V41")
table([["Hạng mục", "Bằng chứng và phần còn thiếu"],
["F1–F3", "Cần hoàn tất tập CSIC có nhãn riêng, nguồn SQLi độc lập và lưu lượng phòng thí nghiệm được khóa trước khi chấm."],
["F4", "Đã xác minh mã băm của 300 mẫu tiếng Việt, chưa thấy trùng nhóm với tập nền. Cần xác nhận thủ công 30 mẫu và hoàn thiện phần CSIC."],
["Chỉ mục HTTP", "Đã kiểm tra 160 tham chiếu OpenAppSec. Mã băm xác nhận tệp chỉ mục, chưa xác minh nội dung kho gốc."],
["Nhãn nhóm", "Đã chuẩn bị 240 phiếu ẩn nhãn gốc từ dữ liệu khảo sát. Các phiếu này phục vụ rà nhãn và được giữ tách khỏi kiểm định cuối."]], [1.45, 5.05])
h("Điều kiện để kết luận")
p("Giữ V31 làm ứng viên chính và V31b làm đối chứng. Sau khi rà nhãn và kiểm tra trùng nhóm, cần khóa mô hình, ngưỡng và dữ liệu trước khi chấm một lần theo quy trình. Ghi lại ngày, mã băm và kết quả tổng hợp.")
source("reports/v39_method.md, reports/v41_readiness.json và PROTOCOL.md")
word = out.parent / "Tai_lieu/Word"
word.mkdir(parents=True, exist_ok=True)
doc.save(word / "Bao_cao_SQLi_Guard_V1_V40.docx")
