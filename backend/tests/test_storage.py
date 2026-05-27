"""文件存储服务测试。"""
import os
import tempfile
import pytest
from app.services.storage import LocalStorage


class TestLocalStorage:
    @pytest.fixture
    def storage(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            yield LocalStorage(tmpdir)

    @pytest.mark.asyncio
    async def test_save_and_read_text(self, storage):
        content = "这是一段测试文本".encode("utf-8")
        path = await storage.save("test.txt", content)
        assert os.path.exists(path)
        read_back = await storage.read(path)
        assert read_back == content

    @pytest.mark.asyncio
    async def test_save_preserves_extension(self, storage):
        path = await storage.save("image.png", b"fake-image-data")
        assert path.endswith(".png")

    @pytest.mark.asyncio
    async def test_delete(self, storage):
        content = b"temp file"
        path = await storage.save("temp.txt", content)
        await storage.delete(path)
        assert not os.path.exists(path)
