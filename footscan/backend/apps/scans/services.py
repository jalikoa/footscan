import logging
from utils.storage import SecureStorage, SecurityError
from .models import ScanImage

logger = logging.getLogger(__name__)


class ScanService:

    @staticmethod
    def verify_scan_images(scan) -> int:
        """
        For each uploaded image: run ClamAV + MIME check + EXIF strip.
        Returns count of verified images.
        """
        storage = SecureStorage()
        verified = 0

        for image in scan.images.filter(is_verified=False):
            try:
                storage.verify_uploaded_image(image.s3_key)
                image.is_verified = True
                image.save(update_fields=["is_verified"])
                verified += 1
            except SecurityError as e:
                logger.warning(f"Security check failed for ScanImage {image.id}: {e}")
                image.delete()

        # Count total verified (includes previously verified ones)
        return scan.images.filter(is_verified=True).count()