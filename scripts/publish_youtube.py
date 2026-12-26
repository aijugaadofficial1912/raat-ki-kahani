import os, json, io
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload
from google.auth.transport.requests import Request
from drive_upload import _svc

ROOT = Path(__file__).resolve().parent.parent
ep_id = os.environ["EPISODE_ID"]
pending = json.loads((ROOT / "pending.json").read_text())
ep = next(e for e in pending["episodes"] if e["id"] == ep_id)

svc = _svc()
req = svc.files().get_media(fileId=ep["drive_video_id"])
buf = io.BytesIO()
dl = MediaIoBaseDownload(buf, req)
done = False
while not done:
    _, done = dl.next_chunk()

tmp = ROOT / "output" / f"{ep_id}.mp4"
tmp.parent.mkdir(exist_ok=True)
tmp.write_bytes(buf.getvalue())

info = json.loads(os.environ["YOUTUBE_TOKEN_JSON"])
creds = Credentials.from_authorized_user_info(info)
if creds.expired and creds.refresh_token:
    creds.refresh(Request())
yt = build("youtube", "v3", credentials=creds)

body = {
    "snippet": {
        "title": ep["title"],
        "description": ep["description"] + "\n\n" + ep["hashtags"],
        "tags": [h.lstrip("#") for h in ep["hashtags"].split()],
        "categoryId": "24",
    },
    "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
}
media = MediaFileUpload(str(tmp), mimetype="video/mp4", resumable=True)
resp = yt.videos().insert(
    part="snippet,status", body=body, media_body=media
).execute()
print("YouTube video id:", resp["id"])
