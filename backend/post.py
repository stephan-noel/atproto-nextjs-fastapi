from fastapi import APIRouter

from datetime import datetime, timezone
from atproto_oauth import (
    pds_authed_req,
)
from atproto_util import parse_full_aturi
from bsky_util import extract_facets


from pydantic import BaseModel
from dependencies import SessionDep, CurrentUserDep

router = APIRouter(prefix="/post")


class Post(BaseModel):
    text: str


class PostResponse(BaseModel):
    repo: str
    rkey: str
    pds_url: str
    at_uri: str


@router.post("/")
def bsky_post(
    post: Post,
    session: SessionDep,
    user: CurrentUserDep,
):
    pds_url = user["pds_url"]
    req_url = f"{pds_url}/xrpc/com.atproto.repo.createRecord"

    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    body = {
        "repo": user["did"],
        "collection": "app.bsky.feed.post",
        "record": {
            "$type": "app.bsky.feed.post",
            "text": post.text,
            "facets": extract_facets(post.text),
            "createdAt": now,
        },
    }

    resp = pds_authed_req("POST", req_url, body=body, user=user, db=session)
    if resp.status_code not in [200, 201]:
        print(f"PDS HTTP Error: {resp.json()}")
    resp.raise_for_status()

    at_uri = resp.json()["uri"]
    record_repo, _, record_rkey = parse_full_aturi(at_uri)

    return PostResponse(
        repo=record_repo, rkey=record_rkey, pds_url=pds_url, at_uri=at_uri
    )
