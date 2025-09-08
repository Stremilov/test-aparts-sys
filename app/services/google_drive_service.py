import os
import logging
from typing import List, Optional
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
import io

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

class GoogleDriveService:
	def __init__(self, service_account_json_path: Optional[str] = None):
		self._logger = logging.getLogger(self.__class__.__name__)
		path = service_account_json_path or os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON_PATH")
		if not path:
			raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_JSON_PATH is not set")
		creds = service_account.Credentials.from_service_account_file(path, scopes=SCOPES)
		self._service = build("drive", "v3", credentials=creds)

	def list_excel_files(self, folder_id: Optional[str]) -> List[dict]:
		self._logger.info("Listing excel files, folder_id=%s", folder_id)
		q_parts = [
			"mimeType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' or mimeType='application/vnd.ms-excel'"
		]
		if folder_id:
			q_parts.append(f"'{folder_id}' in parents")
		query = " and ".join([f"({p})" for p in q_parts])
		files = []
		page_token = None
		while True:
			resp = self._service.files().list(q=query, spaces="drive", fields="nextPageToken, files(id, name, mimeType)", pageToken=page_token).execute()
			files.extend(resp.get("files", []))
			page_token = resp.get("nextPageToken")
			if not page_token:
				break
		self._logger.info("Listed %d files", len(files))
		return files

	def download_file(self, file_id: str) -> bytes:
		self._logger.info("Downloading file %s", file_id)
		request = self._service.files().get_media(fileId=file_id)
		fh = io.BytesIO()
		downloader = MediaIoBaseDownload(fh, request)
		done = False
		while not done:
			status, done = downloader.next_chunk()
		fh.seek(0)
		self._logger.info("Downloaded file %s", file_id)
		return fh.read()
