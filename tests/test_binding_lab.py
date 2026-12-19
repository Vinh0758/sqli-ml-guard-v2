from pathlib import Path
import runpy

lab = runpy.run_path(str(Path(__file__).parents[1] / "web/binding_lab.py"))


def test_exact_lookup():
    assert lab["check"]([*lab["PRODUCTS"], "", "%", "O'Brien"]) == {
        "total": 7, "exact_behavior": 7, "catalog_matches": 4}


def test_page_escapes_text():
    app = lab["create_app"]({"all": lab["check"]([]), "subset": lab["check"]([])})
    page = app.routes[0].endpoint('<b>demo</b>').body
    assert b"<b>demo</b>" not in page and b"&lt;b&gt;" in page
