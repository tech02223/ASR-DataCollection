import datetime as dt
import io
import logging
import os
from pathlib import Path
from typing import Optional

import google.auth
from google.auth.transport import requests as google_requests
from google.cloud import storage
from google.oauth2 import service_account

logger = logging.getLogger(__name__)

# Configuration - set via environment variables
GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID", "")
GCP_BUCKET_NAME = os.getenv("GCP_BUCKET_NAME", "")
GCP_CREDENTIALS_PATH = os.getenv("GCP_CREDENTIALS_PATH", "")


class GCPStorageClient:
    """Client for interacting with GCP Storage"""

    def __init__(self):
        self.client: Optional[storage.Client] = None
        self.bucket: Optional[storage.Bucket] = None
        self.credentials = None
        self._initialize()

    def _initialize(self):
        """Initialize the GCP storage client"""
        if not GCP_BUCKET_NAME:
            logger.warning(
                "GCP_BUCKET_NAME not configured. Storage operations will fail."
            )
            return

        try:
            # Use Application Default Credentials in Cloud Run, or service account locally
            if GCP_CREDENTIALS_PATH and os.path.exists(GCP_CREDENTIALS_PATH):
                logger.info(f"Loading GCP credentials from: {GCP_CREDENTIALS_PATH}")
                self.credentials = (
                    service_account.Credentials.from_service_account_file(
                        GCP_CREDENTIALS_PATH
                    )
                )
                self.client = storage.Client(
                    credentials=self.credentials,
                    project=GCP_PROJECT_ID or self.credentials.project_id,
                )
                project_id = GCP_PROJECT_ID or self.credentials.project_id
                logger.info(
                    f"GCP Storage initialized with service account for project: {project_id}"
                )
            else:
                logger.warning(
                    f"GCP_CREDENTIALS_PATH not found or not set: {GCP_CREDENTIALS_PATH}"
                )
                logger.info("Falling back to Application Default Credentials")
                # Use Application Default Credentials (works in Cloud Run)
                # Request broad cloud-platform scope so IAM signBlob has required scopes
                credentials, project_id = google.auth.default(
                    scopes=["https://www.googleapis.com/auth/cloud-platform"]
                )
                self.client = storage.Client(
                    credentials=credentials,
                    project=GCP_PROJECT_ID or project_id,
                )
                self.credentials = credentials
                logger.info(
                    f"GCP Storage initialized with default credentials for project: {GCP_PROJECT_ID or project_id}"
                )

            self.bucket = self.client.bucket(GCP_BUCKET_NAME)
            logger.info(f"GCP Storage bucket connected: {GCP_BUCKET_NAME}")
        except Exception as e:
            logger.error(f"Failed to initialize GCP storage: {e}", exc_info=True)

    def is_configured(self) -> bool:
        """Check if GCP storage is properly configured"""
        return self.client is not None and self.bucket is not None

    def upload_segment_temp(
        self, audio_bytes: bytes, session_id: int, segment_index: int, ipa: str
    ) -> str:
        """Upload segment to temporary folder in GCP"""
        if not self.is_configured():
            logger.error("GCP Storage not configured - cannot upload segment")
            raise RuntimeError("GCP Storage not configured")

        # Create temp path: temp/{session_id}/{segment_index}_{ipa}.wav
        blob_name = f"temp/{session_id}/{segment_index:03d}_{ipa}.wav"
        blob = self.bucket.blob(blob_name)

        logger.debug(f"Uploading {len(audio_bytes)} bytes to {blob_name}")
        blob.upload_from_string(audio_bytes, content_type="audio/wav")
        logger.info(f"Successfully uploaded segment to GCP: {blob_name}")

        return f"gs://{GCP_BUCKET_NAME}/{blob_name}"

    def upload_bytes(
        self,
        data: bytes,
        blob_path: str,
        content_type: str = "application/octet-stream",
    ) -> str:
        """Upload bytes to a specific path in GCP Storage"""
        if not self.is_configured():
            logger.error("GCP Storage not configured - cannot upload")
            raise RuntimeError("GCP Storage not configured")

        blob = self.bucket.blob(blob_path)
        logger.debug(f"Uploading {len(data)} bytes to {blob_path}")
        blob.upload_from_string(data, content_type=content_type)
        logger.info(f"Successfully uploaded to GCP: {blob_path}")

        return f"gs://{GCP_BUCKET_NAME}/{blob_path}"

    def move_to_permanent(self, temp_path: str, ipa: str) -> str:
        """Move segment from temp to permanent storage with timestamp"""
        if not self.is_configured():
            raise RuntimeError("GCP Storage not configured")

        # Extract blob name from temp_path
        temp_blob_name = temp_path.replace(f"gs://{GCP_BUCKET_NAME}/", "")

        # Create permanent path: segments/{timestamp}_{ipa}.wav
        # Use microsecond-resolution timestamp to prevent collisions
        now = dt.datetime.utcnow()
        timestamp = int(now.timestamp() * 1_000_000)  # microseconds since epoch
        permanent_blob_name = f"segments/{timestamp}_{ipa}.wav"

        source_blob = self.bucket.blob(temp_blob_name)
        self.bucket.copy_blob(source_blob, self.bucket, permanent_blob_name)

        # Delete temp file
        source_blob.delete()

        return f"gs://{GCP_BUCKET_NAME}/{permanent_blob_name}"

    def move_to_temp(
        self, permanent_path: str, session_id: int, segment_index: int, ipa: str
    ) -> str:
        """Move segment from permanent storage back to temp folder"""
        if not self.is_configured():
            raise RuntimeError("GCP Storage not configured")

        # Extract blob name from permanent_path
        permanent_blob_name = permanent_path.replace(f"gs://{GCP_BUCKET_NAME}/", "")

        # Recreate temp path: temp/{session_id}/{segment_index}_{ipa}.wav
        temp_blob_name = f"temp/{session_id}/{segment_index:03d}_{ipa}.wav"

        source_blob = self.bucket.blob(permanent_blob_name)
        self.bucket.copy_blob(source_blob, self.bucket, temp_blob_name)

        # Delete permanent file
        source_blob.delete()

        logger.info(f"Moved segment back to temp: {temp_blob_name}")
        return f"gs://{GCP_BUCKET_NAME}/{temp_blob_name}"

    def delete_temp_folder(self, session_id: int):
        """Delete all files in a temporary session folder"""
        if not self.is_configured():
            return

        prefix = f"temp/{session_id}/"
        blobs = self.bucket.list_blobs(prefix=prefix)
        for blob in blobs:
            blob.delete()

    def get_signed_url(self, gcp_path: str, expiration_minutes: int = 360) -> str:
        """Generate a signed URL for temporary access to a file"""
        if not self.is_configured():
            logger.error("GCP Storage not configured")
            raise RuntimeError("GCP Storage not configured")

        blob_name = gcp_path.replace(f"gs://{GCP_BUCKET_NAME}/", "")
        blob = self.bucket.blob(blob_name)
        logger.debug(f"Generating signed URL for blob: {blob_name}")

        try:
            # Try direct signing if we have a service account with private key
            if isinstance(self.credentials, service_account.Credentials):
                logger.debug("Using service account credentials for signed URL")
                url = blob.generate_signed_url(
                    version="v4",
                    expiration=dt.timedelta(minutes=expiration_minutes),
                    method="GET",
                )
                logger.info(f"Successfully generated signed URL for: {blob_name}")
                return url
            else:
                logger.warning(
                    "Using IAM signBlob API (requires iam.serviceAccounts.signBlob permission)"
                )
                # Use IAM signBlob for compute engine credentials
                # Get the service account email from credentials
                auth_req = google_requests.Request()
                self.credentials.refresh(auth_req)
                service_account_email = self.credentials.service_account_email
                logger.debug(f"Service account email: {service_account_email}")

                # Use the storage library's built-in IAM signing support
                url = blob.generate_signed_url(
                    version="v4",
                    expiration=dt.timedelta(minutes=expiration_minutes),
                    method="GET",
                    service_account_email=service_account_email,
                    access_token=self.credentials.token,
                )
                logger.info(
                    f"Successfully generated signed URL using IAM signBlob for: {blob_name}"
                )
                return url

        except Exception as e:
            logger.error(
                f"Failed to generate signed URL for {blob_name}: {e}", exc_info=True
            )
            raise


# Singleton instance
gcp_storage = GCPStorageClient()
