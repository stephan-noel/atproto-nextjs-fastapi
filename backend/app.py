import os
from fastapi import FastAPI, Request
import oauth, post
from db import init_db

app = FastAPI()


# Every atproto OAuth client must have a public client metadata JSON document. It does not need to be at this specific path. The full URL to this file is the "client_id" of the app.
# This implementation dynamically uses the HTTP request Host name to infer the "client_id".
@app.get("/oauth-client-metadata.json")
def oauth_client_metadata(request: Request):
    # Note: this endpoint is never reached during localhost testing
    app_url = str(request.base_url).replace("http://", "https://")
    client_id = f"{app_url}oauth-client-metadata.json"

    return {
        # simply using the full request URL for the client_id
        "client_id": client_id,
        "dpop_bound_access_tokens": True,
        "application_type": "web",
        "redirect_uris": [f"{app_url}oauth/callback"],
        "grant_types": ["authorization_code", "refresh_token"],
        "response_types": ["code"],
        "scope": os.environ["OAUTH_SCOPE"],
        "token_endpoint_auth_method": "private_key_jwt",
        "token_endpoint_auth_signing_alg": "ES256",
        # NOTE: in theory we can return the public key (in JWK format) inline
        # "jwks": { #    "keys": [CLIENT_PUB_JWK], #},
        "jwks_uri": f"{app_url}oauth/jwks.json",
        # the following are optional fields, which might not be displayed by auth server
        "client_name": "atproto OAuth Flask Backend Demo",
        "client_uri": app_url,
    }


app.include_router(oauth.router)
app.include_router(post.router)

init_db()
