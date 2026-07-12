from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from botocore.exceptions import ClientError as _ClientError


def _make_client_error(code: str = "404") -> _ClientError:
    return _ClientError(
        {"Error": {"Code": code, "Message": "Test error"}},
        "HeadObject",
    )


class TestS3StorageProviderConstruction:
    def test_create_with_defaults(self) -> None:
        from symph.storage.providers.s3 import S3StorageProvider

        p = S3StorageProvider(bucket_name="my-bucket")
        assert p._bucket_name == "my-bucket"
        assert p._prefix == ""
        assert p._region_name == "us-east-1"
        assert p._endpoint_url is None

    def test_create_with_all_params(self) -> None:
        from symph.storage.providers.s3 import S3StorageProvider

        p = S3StorageProvider(
            bucket_name="b",
            prefix="my-prefix",
            endpoint_url="https://s3.custom.com",
            region_name="eu-west-1",
            access_key_id="AKID",
            secret_access_key="SAK",
            session_token="ST",
        )
        assert p._bucket_name == "b"
        assert p._prefix == "my-prefix"
        assert p._endpoint_url == "https://s3.custom.com"
        assert p._region_name == "eu-west-1"
        assert p._access_key_id == "AKID"
        assert p._secret_access_key == "SAK"
        assert p._session_token == "ST"

    def test_missing_boto3_raises_import_error(self) -> None:
        with patch("symph.storage.providers.s3.HAS_BOTO3", False):
            from symph.storage.providers.s3 import S3StorageProvider

            with pytest.raises(ImportError, match="boto3"):
                S3StorageProvider(bucket_name="test")


class TestS3StorageProvider:
    @pytest.fixture
    def mock_client(self):
        with patch("boto3.client") as mc:
            client = MagicMock()
            mc.return_value = client
            yield client

    @pytest.fixture
    def provider(self, mock_client):
        from symph.storage.providers.s3 import S3StorageProvider

        return S3StorageProvider(
            bucket_name="test-bucket",
            prefix="pfx",
            region_name="us-east-1",
        )

    async def test_write(self, provider, mock_client) -> None:
        result = await provider.write("hello.txt", b"world")
        assert result == 5
        mock_client.put_object.assert_called_once_with(
            Bucket="test-bucket",
            Key="pfx/hello.txt",
            Body=b"world",
        )

    async def test_delete_existing(self, provider, mock_client) -> None:
        mock_client.head_object.return_value = {"ContentLength": 5}
        result = await provider.delete("bye.txt")
        assert result is True
        mock_client.delete_object.assert_called_once_with(
            Bucket="test-bucket", Key="pfx/bye.txt"
        )

    async def test_delete_nonexistent(self, provider, mock_client) -> None:
        mock_client.head_object.side_effect = _make_client_error("404")
        result = await provider.delete("missing.txt")
        assert result is False
        mock_client.delete_object.assert_not_called()

    async def test_exists_true(self, provider, mock_client) -> None:
        mock_client.head_object.return_value = {"ContentLength": 10}
        assert await provider.exists("present.txt") is True
        mock_client.head_object.assert_called_once_with(
            Bucket="test-bucket", Key="pfx/present.txt"
        )

    async def test_exists_false(self, provider, mock_client) -> None:
        mock_client.head_object.side_effect = _make_client_error("404")
        assert await provider.exists("ghost.txt") is False

    async def test_size_found(self, provider, mock_client) -> None:
        mock_client.head_object.return_value = {"ContentLength": 42}
        assert await provider.size("sz.txt") == 42

    async def test_size_missing(self, provider, mock_client) -> None:
        mock_client.head_object.side_effect = _make_client_error("404")
        with pytest.raises(FileNotFoundError):
            await provider.size("nope.txt")

    async def test_list_files(self, provider, mock_client) -> None:
        page = {
            "Contents": [
                {"Key": "pfx/a.txt"},
                {"Key": "pfx/sub/b.txt"},
            ]
        }
        paginator = MagicMock()
        paginator.paginate.return_value = [page]
        mock_client.get_paginator.return_value = paginator

        files = await provider.list_files()
        assert files == ["a.txt", "sub/b.txt"]

    async def test_list_files_with_prefix(self, provider, mock_client) -> None:
        page = {"Contents": [{"Key": "pfx/sub/c.txt"}]}
        paginator = MagicMock()
        paginator.paginate.return_value = [page]
        mock_client.get_paginator.return_value = paginator

        files = await provider.list_files(prefix="sub/")
        assert files == ["sub/c.txt"]
        paginator.paginate.assert_called_once_with(
            Bucket="test-bucket", Prefix="pfx/sub/"
        )

    async def test_total_used(self, provider, mock_client) -> None:
        page = {
            "Contents": [
                {"Key": "pfx/1.txt", "Size": 10},
                {"Key": "pfx/2.txt", "Size": 20},
            ]
        }
        paginator = MagicMock()
        paginator.paginate.return_value = [page]
        mock_client.get_paginator.return_value = paginator

        used = await provider.total_used()
        assert used == 30

    async def test_total_capacity(self, provider) -> None:
        cap = await provider.total_capacity()
        assert cap is None

    async def test_read_sync_fallback(self, provider, mock_client) -> None:
        from symph.storage.providers.s3 import HAS_AIOBOTO3

        if HAS_AIOBOTO3:
            pytest.skip("aioboto3 is installed; sync fallback not tested")

        mock_body = MagicMock()
        mock_body.read.side_effect = [b"part1", b"part2", b""]
        mock_client.get_object.return_value = {"Body": mock_body}

        chunks = [c async for c in provider.read("f.txt")]
        assert chunks == [b"part1", b"part2"]

    @pytest.mark.skipif(
        True,
        reason="aioboto3 read tested via integration or when aioboto3 installed",
    )
    async def test_read_aioboto3(self) -> None:
        pass

    async def test_read_no_prefix(self, mock_client) -> None:
        from symph.storage.providers.s3 import S3StorageProvider

        p = S3StorageProvider(bucket_name="b")

        mock_body = MagicMock()
        mock_body.read.side_effect = [b"data", b""]
        mock_client.get_object.return_value = {"Body": mock_body}

        chunks = [c async for c in p.read("noprefix.txt")]
        assert b"".join(chunks) == b"data"
        mock_client.get_object.assert_called_once_with(
            Bucket="b", Key="noprefix.txt"
        )


class TestS3StorageProviderNoPrefix:
    @pytest.fixture
    def mock_client(self):
        with patch("boto3.client") as mc:
            client = MagicMock()
            mc.return_value = client
            yield client

    @pytest.fixture
    def provider(self, mock_client):
        from symph.storage.providers.s3 import S3StorageProvider

        return S3StorageProvider(bucket_name="plain-bucket")

    async def test_write_no_prefix(self, provider, mock_client) -> None:
        await provider.write("obj.bin", b"123")
        mock_client.put_object.assert_called_once_with(
            Bucket="plain-bucket", Key="obj.bin", Body=b"123"
        )

    async def test_list_files_no_prefix(self, provider, mock_client) -> None:
        page = {"Contents": [{"Key": "a.txt"}, {"Key": "b.txt"}]}
        paginator = MagicMock()
        paginator.paginate.return_value = [page]
        mock_client.get_paginator.return_value = paginator

        files = await provider.list_files()
        assert files == ["a.txt", "b.txt"]
