from django.conf import settings
from django.core.files.storage import FileSystemStorage


def private_storage():
    """Storage for customer uploads that must never be served publicly."""
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)
