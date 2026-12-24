"""Offline edition of the S3 client of boto3."""
import hashlib


class ClientError(Exception):
    def __init__(self, code: str, status: int, operation: str):
        super().__init__(f"An error occurred ({code}) when calling the {operation} operation")
        self.response = {"Error": {"Code": code}, "ResponseMetadata": {"HTTPStatusCode": status}}


CODES = {400: "InvalidRequest", 403: "AccessDenied", 429: "SlowDown", 500: "InternalError", 503: "SlowDown"}


class S3Client:
    def __init__(self, *, aws_access_key_id: str, aws_secret_access_key: str, region_name: str):
        self.region_name = region_name
        self.objects: dict[tuple[str, str], dict] = {}
        self.faults: list[int | str] = []

    def _fail(self, operation: str) -> None:
        if self.faults:
            fault = self.faults.pop(0)
            if fault == "timeout":
                raise TimeoutError("read timeout")
            raise ClientError(CODES.get(int(fault), "Error"), int(fault), operation)

    def put_object(self, *, Bucket: str, Key: str, Body: bytes, ContentType: str = "binary/octet-stream",
                   IfNoneMatch: str | None = None) -> dict:
        """IfNoneMatch="*" refuses a key that exists. Without it, the call replaces the object."""
        self._fail("PutObject")
        if IfNoneMatch == "*" and (Bucket, Key) in self.objects:
            raise ClientError("PreconditionFailed", 412, "PutObject")
        self.objects[Bucket, Key] = {"Body": Body, "ContentType": ContentType}
        return {"ETag": f'"{hashlib.md5(Body).hexdigest()}"'}

    def get_object(self, *, Bucket: str, Key: str) -> dict:
        self._fail("GetObject")
        if (Bucket, Key) not in self.objects:
            raise ClientError("NoSuchKey", 404, "GetObject")
        return dict(self.objects[Bucket, Key])
