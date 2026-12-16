from django.core.files.storage import FileSystemStorage


class ScanStorage(FileSystemStorage):
    """Scans keep their name. A second upload of the same name is an error, not a copy."""

    def get_available_name(self, name, max_length=None):
        if self.exists(name):
            raise FileExistsError(name)
        return name
