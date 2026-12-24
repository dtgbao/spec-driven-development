"""Offline edition of azure-storage-blob."""


class HttpResponseError(Exception):
    def __init__(self, message: str, status_code: int):
        super().__init__(message)
        self.status_code = status_code


class ResourceExistsError(HttpResponseError):
    pass


class ResourceNotFoundError(HttpResponseError):
    pass


class BlobClient:
    def __init__(self, service: "BlobServiceClient", container: str, blob: str):
        self._service, self._id, self.blob_name = service, (container, blob), blob

    def upload_blob(self, data: bytes, *, overwrite: bool = False, content_type: str = "application/octet-stream") -> dict:
        """Refuses a name that exists, unless overwrite is True."""
        self._service._fail()
        if not overwrite and self._id in self._service.objects:
            raise ResourceExistsError("The specified blob already exists.", 409)
        self._service.objects[self._id] = (data, content_type)
        return {"etag": str(len(data))}

    def download_blob(self) -> bytes:
        self._service._fail()
        if self._id not in self._service.objects:
            raise ResourceNotFoundError("The specified blob does not exist.", 404)
        return self._service.objects[self._id][0]


class BlobServiceClient:
    def __init__(self, account_url: str, credential: str):
        self.account_url = account_url
        self.objects: dict[tuple[str, str], tuple[bytes, str]] = {}
        self.faults: list[int | str] = []

    def _fail(self) -> None:
        if self.faults:
            fault = self.faults.pop(0)
            if fault == "timeout":
                raise TimeoutError("read timeout")
            raise HttpResponseError(f"status {fault}", int(fault))

    def get_blob_client(self, container: str, blob: str) -> BlobClient:
        return BlobClient(self, container, blob)
