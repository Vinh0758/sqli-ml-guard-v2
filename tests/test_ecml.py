from io import BytesIO
from pathlib import Path
import runpy

survey = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/129_ecml_survey.py"))


def test_request_labels():
    data = b"""<dataset xmlns="urn:example"><sample><class><type>Valid</type></class>
    <request><query><![CDATA[a=blue&b=chair]]></query></request></sample></dataset>"""
    rows, counts = survey["collect"](survey["records"](BytesIO(data)), lambda k: False)
    assert rows == [(["blue", "chair"], 0)]
    assert counts["valid"] == 1


def test_conflicts_and_scope():
    samples = [({"Valid"}, "a=red&b=chair"), ({"SqlInjection"}, "a=chair&b=red"),
               ({"Valid", "SqlInjection"}, "a=lamp"), ({"Valid"}, ""),
               ({"Valid"}, "a=blue")]
    rows, counts = survey["collect"](samples, lambda k: k == "blue")
    assert not rows
    assert counts["conflicts"] == counts["other_or_mixed"] == 1
    assert counts["overlap"] == counts["out_of_scope"] == 1
