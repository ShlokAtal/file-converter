import pytest

from fileconverter.registry import Registry, Route, UnsupportedConversion, normalize_ext


def do_nothing(src, dst):
    pass


def make_route(src, dst):
    return Route(src_ext=src, dst_ext=dst, category="test", convert=do_nothing)


def test_extension_is_normalized():
    assert normalize_ext(".PNG") == "png"
    assert normalize_ext("png") == "png"


def test_registered_route_is_found_with_any_spelling():
    registry = Registry()
    route = make_route("png", "jpg")
    registry.register(route)
    assert registry.find(".PNG", "JPG") == route


def test_unknown_pair_raises():
    registry = Registry()
    with pytest.raises(UnsupportedConversion):
        registry.find("png", "jpg")


def test_outputs_are_sorted():
    registry = Registry()
    for dst in ["webp", "bmp", "jpg"]:
        registry.register(make_route("png", dst))
    assert registry.outputs_for("PNG") == ["bmp", "jpg", "webp"]