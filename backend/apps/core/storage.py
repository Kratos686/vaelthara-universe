from django.conf import settings
from django.core.files.storage import FileSystemStorage


class PublicAssetStorage(FileSystemStorage):
    def __init__(self):
        super().__init__(location=settings.PUBLIC_MEDIA_ROOT, base_url=settings.MEDIA_URL)


class PrivateAssetStorage(FileSystemStorage):
    def __init__(self):
        super().__init__(location=settings.PRIVATE_MEDIA_ROOT)

    def url(self, name):
        raise ValueError("Private assets do not have public URLs.")


public_asset_storage = PublicAssetStorage()
private_asset_storage = PrivateAssetStorage()
