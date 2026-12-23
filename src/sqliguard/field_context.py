"""Opt-in metadata for offline studies. Do not retain raw parameter names."""
from contextlib import contextmanager
from contextvars import ContextVar
import json
import re

from .middleware import json_values

_enabled = ContextVar("offline_context", default=False)
ROLES = {
    "search": {"q", "query", "keyword", "keywords", "search", "s", "term", "searchterm"},
    "identifier": {"id", "uid", "pid", "userid", "productid", "itemid", "categoryid"},
    "paging": {"page", "limit", "offset", "size", "pagesize", "start", "count"},
    "order": {"sort", "orderby", "order", "direction", "sortby"},
    "text": {"message", "comment", "content", "description", "title", "body", "text"},
    "account": {"user", "username", "login", "email", "name", "password"},
    "link": {"url", "link", "next", "returnurl", "redirect", "redirecturi"},
}


@contextmanager
def with_context():
    token = _enabled.set(True)
    try:
        yield
    finally:
        _enabled.reset(token)


class Field(str):
    pass


def tagged(name, value, location="query"):
    if not _enabled.get() or not isinstance(value, str):
        return value
    key = re.sub(r"[-_]", "", name.casefold())
    field = Field(value)
    field.role = next((role for role, names in ROLES.items() if key in names), "other")
    field.location = location
    return field


def json_fields(body):
    if not _enabled.get():
        yield from json_values(body)
        return
    stack = [("", json.loads(body))]
    while stack:
        key, value = stack.pop()
        if isinstance(value, dict):
            stack.extend(value.items())
        elif isinstance(value, list):
            stack.extend((key, item) for item in value)
        elif isinstance(value, str):
            value.encode("utf8")
            yield tagged(key, value, "json")
