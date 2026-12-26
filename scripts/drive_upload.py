import json, os
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/drive.file"]

def _svc():
    info = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
    creds = service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
    return build("drive", "v3", credentials=creds)

def upload(path, mime, name):
    svc = _svc()
    meta = {"name": name, "parents": [os.environ["GDRIVE_FOLDER_ID"]]}
    media = MediaFileUpload(path, mimetype=mime, resumable=True)
    f = svc.files().create(body=meta, media_body=media, fields="id").execute()
    return f["id"]
