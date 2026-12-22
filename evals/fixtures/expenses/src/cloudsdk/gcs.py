"""Offline edition of google-cloud-storage."""


class GoogleAPICallError(Exception):
    code = 0


class BadRequest(GoogleAPICallError):
    code = 400


class Forbidden(GoogleAPICallError):
    code = 403


class NotFound(GoogleAPICallError):
    code = 404


class PreconditionFailed(GoogleAPICallError):
    code = 412


class TooManyRequests(GoogleAPICallError):
    code = 429


class InternalServerError(GoogleAPICallError):
    code = 500


class ServiceUnavailable(GoogleAPICallError):
    code = 503


ERRORS = {c.code: c for c in GoogleAPICallError.__subclasses__()}


class Blob:
    def __init__(self, client: "Client", bucket: str, name: str):
        self._client, self._id, self.name = client, (bucket, name), name

    def upload_from_string(self, data: bytes, content_type: str = "text/plain", if_generation_match: int | None = None) -> None:
        """if_generation_match=0 refuses a name that exists. Without it, the call replaces the object."""
        self._client._fail()
        if if_generation_match == 0 and self._id in self._client.objects:
            raise PreconditionFailed("At least one of the pre-conditions you specified did not hold.")
        self._client.objects[self._id] = (data, content_type)

    def download_as_bytes(self) -> bytes:
        self._client._fail()
        if self._id not in self._client.objects:
            raise NotFound(f"No such object: {self._id[0]}/{self.name}")
        return self._client.objects[self._id][0]


class Bucket:
    def __init__(self, client: "Client", name: str):
        self._client, self.name = client, name

    def blob(self, blob_name: str) -> Blob:
        return Blob(self._client, self.name, blob_name)


class Client:
    def __init__(self, project: str, credentials: dict):
        self.project = project
        self.objects: dict[tuple[str, str], tuple[bytes, str]] = {}
        self.faults: list[int | str] = []

    def _fail(self) -> None:
        if self.faults:
            fault = self.faults.pop(0)
            if fault == "timeout":
                raise TimeoutError("read timeout")
            error = ERRORS.get(int(fault), GoogleAPICallError)(f"status {fault}")
            error.code = int(fault)  # as the real SDK: a status with no class keeps its code
            raise error

    def bucket(self, bucket_name: str) -> Bucket:
        return Bucket(self, bucket_name)
