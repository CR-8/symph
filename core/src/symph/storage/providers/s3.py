from __future__ import annotations

import asyncio
import importlib.util
import logging
from collections.abc import AsyncIterator
from typing import Any, cast

_CHUNK_SIZE = 65536
_logger = logging.getLogger(__name__)

try:
    import boto3  # type: ignore[import-untyped]
    from botocore.exceptions import ClientError  # type: ignore[import-untyped]

    HAS_BOTO3 = True
except ImportError:
    HAS_BOTO3 = False
    _ClientError: type[Exception] = Exception
    ClientError = _ClientError
    _NoBoto: None = None
    boto3 = _NoBoto

HAS_AIOBOTO3 = importlib.util.find_spec("aioboto3") is not None


class S3StorageProvider:
    def __init__(
        self,
        bucket_name: str,
        prefix: str = "",
        endpoint_url: str | None = None,
        region_name: str = "us-east-1",
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
        session_token: str | None = None,
    ) -> None:
        if not HAS_BOTO3:
            msg = (
                "S3StorageProvider requires boto3. "
                "Install it with: pip install boto3"
            )
            raise ImportError(msg)
        self._bucket_name = bucket_name
        self._prefix = prefix
        self._endpoint_url = endpoint_url
        self._region_name = region_name
        self._access_key_id = access_key_id
        self._secret_access_key = secret_access_key
        self._session_token = session_token
        self._sync_client = None

    def _get_sync_client(self) -> Any:
        if self._sync_client is None:
            self._sync_client = boto3.client(
                "s3",
                endpoint_url=self._endpoint_url,
                region_name=self._region_name,
                aws_access_key_id=self._access_key_id,
                aws_secret_access_key=self._secret_access_key,
                aws_session_token=self._session_token,
            )
        return self._sync_client

    def _full_key(self, path: str) -> str:
        if self._prefix:
            return f"{self._prefix}/{path}"
        return path

    def _strip_prefix(self, key: str) -> str:
        if self._prefix:
            prefix = self._prefix + "/"
            if key.startswith(prefix):
                return key[len(prefix) :]
        return key

    async def read(self, path: str) -> AsyncIterator[bytes]:
        if HAS_AIOBOTO3:
            async for chunk in self._read_aioboto3(path):
                yield chunk
        else:
            async for chunk in self._read_sync(path):
                yield chunk

    async def _read_aioboto3(self, path: str) -> AsyncIterator[bytes]:
        key = self._full_key(path)
        import aioboto3  # type: ignore[import-not-found]

        session = aioboto3.Session()
        async with session.client(
            "s3",
            endpoint_url=self._endpoint_url,
            region_name=self._region_name,
            aws_access_key_id=self._access_key_id,
            aws_secret_access_key=self._secret_access_key,
            aws_session_token=self._session_token,
        ) as s3:
            response = await s3.get_object(Bucket=self._bucket_name, Key=key)
            async with response["Body"] as stream:
                while chunk := await stream.read(_CHUNK_SIZE):
                    yield chunk

    async def _read_sync(self, path: str) -> AsyncIterator[bytes]:
        loop = asyncio.get_running_loop()
        key = self._full_key(path)
        s3 = self._get_sync_client()
        response = await loop.run_in_executor(
            None, lambda: s3.get_object(Bucket=self._bucket_name, Key=key)
        )
        body = response["Body"]
        while True:
            chunk = await loop.run_in_executor(None, body.read, _CHUNK_SIZE)
            if not chunk:
                break
            yield chunk

    async def write(self, path: str, data: bytes) -> int:
        loop = asyncio.get_running_loop()
        key = self._full_key(path)
        s3 = self._get_sync_client()
        await loop.run_in_executor(
            None,
            lambda: s3.put_object(
                Bucket=self._bucket_name, Key=key, Body=data
            ),
        )
        return len(data)

    async def delete(self, path: str) -> bool:
        key = self._full_key(path)
        if not await self.exists(path):
            return False
        loop = asyncio.get_running_loop()
        s3 = self._get_sync_client()
        await loop.run_in_executor(
            None,
            lambda: s3.delete_object(Bucket=self._bucket_name, Key=key),
        )
        return True

    async def exists(self, path: str) -> bool:
        loop = asyncio.get_running_loop()
        key = self._full_key(path)
        s3 = self._get_sync_client()
        try:
            await loop.run_in_executor(
                None,
                lambda: s3.head_object(Bucket=self._bucket_name, Key=key),
            )
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                return False
            raise

    async def size(self, path: str) -> int:
        loop = asyncio.get_running_loop()
        key = self._full_key(path)
        s3 = self._get_sync_client()
        try:
            response = await loop.run_in_executor(
                None,
                lambda: s3.head_object(Bucket=self._bucket_name, Key=key),
            )
            return cast(int, response["ContentLength"])
        except ClientError as e:
            if e.response["Error"]["Code"] == "404":
                raise FileNotFoundError(f"Object not found: {key}") from e
            raise

    async def list_files(self, prefix: str = "") -> list[str]:
        loop = asyncio.get_running_loop()
        s3 = self._get_sync_client()
        if prefix:
            full_prefix = self._full_key(prefix)
        elif self._prefix:
            full_prefix = self._prefix
        else:
            full_prefix = ""

        def _list() -> list[str]:
            paginator = s3.get_paginator("list_objects_v2")
            keys: list[str] = []
            for page in paginator.paginate(
                Bucket=self._bucket_name, Prefix=full_prefix
            ):
                for obj in page.get("Contents", []):
                    keys.append(obj["Key"])
            return keys

        keys = await loop.run_in_executor(None, _list)
        return [self._strip_prefix(k) for k in keys]

    async def total_used(self) -> int:
        loop = asyncio.get_running_loop()
        s3 = self._get_sync_client()

        def _sum() -> int:
            paginator = s3.get_paginator("list_objects_v2")
            total = 0
            for page in paginator.paginate(Bucket=self._bucket_name):
                for obj in page.get("Contents", []):
                    total += obj["Size"]
            return total

        return await loop.run_in_executor(None, _sum)

    async def total_capacity(self) -> int | None:
        return None
