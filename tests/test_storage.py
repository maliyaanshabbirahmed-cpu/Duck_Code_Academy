from io import BytesIO

from PIL import Image

from duck_code_academy.storage import save_teacher_image


class Upload:
    def __init__(self, data: bytes, size: int):
        self.data = data
        self.size = size
        self.position = 0

    def seek(self, position: int) -> None:
        self.position = position

    def getvalue(self) -> bytes:
        return self.data


def test_teacher_image_uses_generated_name_and_allowed_format(tmp_path):
    buffer = BytesIO()
    Image.new("RGB", (8, 8), "gold").save(buffer, format="PNG")
    data = buffer.getvalue()
    stored = save_teacher_image(Upload(data, len(data)), upload_dir=tmp_path)
    assert stored.startswith(str(tmp_path))
    assert stored.endswith(".png")
    assert ".." not in stored


def test_teacher_image_rejects_non_image(tmp_path):
    try:
        save_teacher_image(Upload(b"not an image", 12), upload_dir=tmp_path)
    except ValueError as error:
        assert "valid JPG" in str(error)
    else:
        raise AssertionError("invalid image was accepted")
