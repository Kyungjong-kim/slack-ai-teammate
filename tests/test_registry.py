from worker.registry import ToolRegistry
from worker.tools import register_builtins

PARAMS = {"type": "object", "properties": {"x": {"type": "string"}}, "required": ["x"]}


def test_register_and_schemas():
    r = ToolRegistry()
    r.register("echo", "에코", PARAMS, lambda x: x)
    s = r.schemas()
    assert len(s) == 1
    assert s[0]["type"] == "function"
    assert s[0]["function"]["name"] == "echo"
    assert s[0]["function"]["description"] == "에코"
    assert s[0]["function"]["parameters"] == PARAMS


def test_dispatch_calls_fn():
    r = ToolRegistry()
    r.register("add", "", {"type": "object", "properties": {}}, lambda a, b: a + b)
    assert r.dispatch("add", {"a": 1, "b": 2}) == "3"


def test_dispatch_unknown():
    r = ToolRegistry()
    assert r.dispatch("nope", {}) == "[unknown tool: nope]"


def test_dispatch_error_fed_back():
    r = ToolRegistry()

    def boom():
        raise ValueError("터짐")

    r.register("boom", "", {"type": "object", "properties": {}}, boom)
    out = r.dispatch("boom", {})
    assert out.startswith("[tool error]")


def test_builtins_registered():
    r = ToolRegistry()
    register_builtins(r)
    assert set(r.names()) == {
        "github_search_code",
        "github_search_issues",
        "github_view_issue",
    }
    assert len(r.schemas()) == 3
