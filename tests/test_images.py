from PIL import Image
from fileconverter.handlers.images import convert_image
from fileconverter.registry import default_registry

def make_image(path, mode="RGB"):
    color = (255,0,0,128) if mode == "RGBA" else (255,0,0)
    Image.new(mode, (32,16), color).save(path)
    
def test_png_to_jpeg(tmp_path):
    src = tmp_path / "photo.png"
    dst = tmp_path / "photo.jpg"
    make_image(src)
    convert_image(src, dst, "JPEG")
    with Image.open(dst) as img:
        assert img.format == "JPEG"
        assert img.size == (32, 16)
        
def test_transparent_png_to_jpeg_does_not_fail(tmp_path):
    src = tmp_path / "logo.png"
    dst = tmp_path / "logo.jpg"
    make_image(src, mode="RGBA")
    convert_image(src, dst, "JPEG")
    assert dst.exists()
    
def test_default_registry_offers_jpg_for_png():
    assert "jpg" in default_registry().outputs_for("png")