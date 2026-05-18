from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import RedirectResponse
from urllib.parse import urlencode, urlparse
import regex
import json
import os
import secrets
from authlib.jose import JsonWebKey
from atproto_identity import (
    is_valid_did,
    is_valid_handle,
    resolve_identity,
    pds_endpoint,
)
from atproto_oauth import (
    refresh_token_request,
    revoke_token_request,
    resolve_pds_authserver,
    initial_token_request,
    send_par_auth_request,
    fetch_authserver_meta,
)
from atproto_security import is_safe_url
from pydantic import BaseModel

from db import query_db, Session
from dependencies import SessionDep, CurrentUserDep

router = APIRouter(prefix="/oauth")


# This is a "confidential" OAuth client, meaning it has access to a persistent secret signing key. parse that key as a global.
CLIENT_SECRET_JWK = JsonWebKey.import_key(json.loads(os.environ["CLIENT_SECRET_JWK"]))
CLIENT_PUB_JWK = json.loads(CLIENT_SECRET_JWK.as_json(is_private=False))
# Defensively check that the public JWK is really public and didn't somehow end up with secret cryptographic key info
assert "d" not in CLIENT_PUB_JWK

OAUTH_SCOPE = os.environ["OAUTH_SCOPE"]


# Dynamically compute our "client_id" based on the request HTTP Host
def compute_client_id(url_root: str):
    parsed_url = urlparse(url_root)
    if parsed_url.hostname in ["localhost", "127.0.0.1"]:
        # for localhost testing, see https://atproto.com/specs/oauth#localhost-client-development
        redirect_uri = f"http://127.0.0.1:{parsed_url.port}/oauth/callback"
        client_id = "http://localhost?" + urlencode(
            {
                "redirect_uri": redirect_uri,
                "scope": OAUTH_SCOPE,
            }
        )
    else:
        app_url = url_root.replace("http://", "https://")
        redirect_uri = f"{app_url}oauth/callback"
        client_id = f"{app_url}oauth-client-metadata.json"
    return client_id, redirect_uri


# In this example of a "confidential" OAuth client, we have only a single app key being used. In a production-grade client, it best practice to periodically rotate keys. Including both a "new key" and "old key" at the same time can make this process smoother.
@router.get("/jwks.json")
def oauth_jwks():
    return {
        "keys": [CLIENT_PUB_JWK],
    }


class Credentials(BaseModel):
    username: str


@router.post("/login")
async def oauth_login(request: Request, credentials: Credentials):
    # Login can start with a handle, DID, or auth server URL. We are calling whatever the user supplied the "username".

    # strip unicode control/formatting codepoints (common in copy-pasted handles)
    username = regex.sub(r"[\p{C}]", "", credentials.username)
    if is_valid_handle(username.removeprefix("@")):
        username = username.removeprefix("@")
    if is_valid_handle(username) or is_valid_did(username):
        # If starting with an account identifier, resolve the identity (bi-directionally), fetch the PDS URL, and resolve to the Authorization Server URL
        login_hint = username
        try:
            did, handle, did_doc = resolve_identity(username)
        except Exception as e:
            raise HTTPException(
                status_code=400, detail=f"Could not resolve identity {e}"
            ) from e
        pds_url = pds_endpoint(did_doc)
        print(f"account PDS: {pds_url}")
        authserver_url = resolve_pds_authserver(pds_url)
    elif username.startswith("https://") and is_safe_url(username):
        # When starting with an auth server, we don't know about the account yet.
        did, handle, pds_url = None, None, None
        login_hint = None
        # Check if this is a Resource Server (PDS) URL; otherwise assume it is authorization server
        initial_url = username
        try:
            authserver_url = resolve_pds_authserver(initial_url)
        except Exception:
            # If initial_url is an AS url, strip any trailing slashes
            authserver_url = initial_url.rstrip("/")
    else:
        raise HTTPException(
            status_code=400, detail="Invalid handle, DID, or auth server URL"
        )
    # Fetch Auth Server metadata. For a self-hosted PDS, this will be the same server (the PDS). For large-scale PDS hosts like Bluesky, this may be a separate "entryway" server filling the Auth Server role.
    # IMPORTANT: Authorization Server URL is untrusted input, SSRF mitigations are needed
    print(f"account Authorization Server: {authserver_url}")
    assert is_safe_url(authserver_url)
    try:
        authserver_meta = fetch_authserver_meta(authserver_url)
    except Exception as err:
        print(f"failed to fetch auth server metadata: {err}")
        raise HTTPException(
            status_code=400, detail="Failed to fetch Auth Server OAuth metadata"
        ) from err
    # Generate DPoP private signing key for this account session. In theory this could be defered until the token request at the end of the athentication flow, but doing it now allows early binding during the PAR request.
    dpop_private_jwk = JsonWebKey.generate_key("EC", "P-256", is_private=True)
    # Dynamically compute our "client_id" based on the request HTTP Host
    client_id, redirect_uri = compute_client_id(str(request.base_url))
    # Submit OAuth Pushed Authentication Request (PAR). We could have constructed a more complex authentication request URL below instead, but there are some advantages with PAR, including failing fast, early DPoP binding, and no URL length limitations.
    pkce_verifier, state, dpop_authserver_nonce, resp = send_par_auth_request(
        authserver_url,
        authserver_meta,
        login_hint,
        client_id,
        redirect_uri,
        OAUTH_SCOPE,
        CLIENT_SECRET_JWK,
        dpop_private_jwk,
    )
    if resp.status_code == 400:
        print(f"PAR HTTP 400: {resp.json()}")
    resp.raise_for_status()
    # This field is confusingly named: it is basically a token to refering back to the successful PAR request.
    par_request_uri = resp.json()["request_uri"]

    print(f"saving oauth_auth_request to DB  state={state}")

    with Session() as session:

        query_db(
            session,
            "INSERT INTO oauth_auth_request (state, authserver_iss, did, handle, pds_url, pkce_verifier, scope, dpop_authserver_nonce, dpop_private_jwk) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?);",
            [
                state,
                authserver_meta["issuer"],
                did,  # might be None
                handle,  # might be None
                pds_url,  # might be None
                pkce_verifier,
                OAUTH_SCOPE,
                dpop_authserver_nonce,
                dpop_private_jwk.as_json(is_private=True),
            ],
        )

    # Forward the user to the Authorization Server to complete the browser auth flow.
    # IMPORTANT: Authorization endpoint URL is untrusted input, security mitigations are needed before redirecting user
    auth_url = authserver_meta["authorization_endpoint"]
    assert is_safe_url(auth_url)
    qparam = urlencode({"client_id": client_id, "request_uri": par_request_uri})
    return RedirectResponse(f"{auth_url}?{qparam}", status_code=303)


# Endpoint for receiving "callback" responses from the Authorization Server, to complete the auth flow.
@router.get("/callback")
def oauth_callback(
    request: Request,
    state: str,
    iss: str,
    code: str,
    session: SessionDep,
    error: str | None = None,
    error_description: str | None = None,
):
    if error:
        query = urlencode({"error": error, "error_description": error_description})
        return RedirectResponse(f"{os.environ["CLIENT_APP_URL"]}?{query}")

    authserver_iss = iss
    authorization_code = code

    # Lookup auth request by the "state" token (which we randomly generated earlier)
    row = query_db(
        session,
        "SELECT * FROM oauth_auth_request WHERE state = ?;",
        [state],
        one=True,
    )
    if row is None:
        raise HTTPException(status_code=400, detail="OAuth request not found")

    # Delete row to prevent response replay
    query_db(session, "DELETE FROM oauth_auth_request WHERE state = ?;", [state])

    # Verify query param "iss" against earlier oauth request "iss"
    assert row["authserver_iss"] == authserver_iss
    # This is redundant with the above SQL query, but also double-checking that the "state" param matches the original request
    assert row["state"] == state

    # Complete the auth flow by requesting auth tokens from the authorization server.
    client_id, redirect_uri = compute_client_id(str(request.base_url))
    tokens, dpop_authserver_nonce = initial_token_request(
        row,
        authorization_code,
        client_id,
        redirect_uri,
        CLIENT_SECRET_JWK,
    )

    # Now we verify the account authentication against the original request
    if row["did"]:
        # If we started with an account identifier, this is simple
        did, handle, pds_url = row["did"], row["handle"], row["pds_url"]
        assert tokens["sub"] == did
    else:
        # If we started with an auth server URL, now we need to resolve the identity
        did = tokens["sub"]
        assert is_valid_did(did)
        did, handle, did_doc = resolve_identity(did)
        pds_url = pds_endpoint(did_doc)
        authserver_url = resolve_pds_authserver(pds_url)

        # Verify that Authorization Server matches
        assert authserver_url == authserver_iss

    # Verify that returned scope matches request (waiting for PDS update)
    assert row["scope"] == tokens["scope"]

    # Save session (including auth tokens) in database
    print(f"saving oauth_session to DB  {did}")
    session_id = secrets.token_urlsafe(32)
    query_db(
        session,
        "INSERT OR REPLACE INTO oauth_session (did, session_id, handle, pds_url, authserver_iss, access_token, refresh_token, dpop_authserver_nonce, dpop_private_jwk) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?);",
        [
            did,
            session_id,
            handle,
            pds_url,
            authserver_iss,
            tokens["access_token"],
            tokens["refresh_token"],
            dpop_authserver_nonce,
            row["dpop_private_jwk"],
        ],
    )

    response = RedirectResponse(f"{os.environ["CLIENT_APP_URL"]}/oauth/signed-in")
    # Set a (secure) session cookie in the user's browser, for authentication between the browser and this app
    response.set_cookie(
        key="user_did",
        value=did,
        secure=True,
        samesite="lax",
        httponly=True,
        path="/",
        max_age=60 * 60 * 24 * 31,
    )

    response.set_cookie(
        key="session_id",
        value=session_id,
        secure=True,
        samesite="lax",
        httponly=True,
        path="/",
        max_age=60 * 60 * 24 * 31,
    )

    return response


# Example endpoint demonstrating manual refreshing of auth token.
# This isn't something you would do in a real application, it is just to trigger this codepath.
@router.get("/refresh")
def oauth_refresh(
    request: Request,
    session: SessionDep,
    user: CurrentUserDep,
    status_code=204,
):
    client_id, _ = compute_client_id(str(request.base_url))

    tokens, dpop_authserver_nonce = refresh_token_request(
        user, client_id, CLIENT_SECRET_JWK
    )

    # persist updated tokens (and DPoP nonce) to database
    query_db(
        session,
        "UPDATE oauth_session SET access_token = ?, refresh_token = ?, dpop_authserver_nonce = ? WHERE did = ? AND session_id = ?;",
        [
            tokens["access_token"],
            tokens["refresh_token"],
            dpop_authserver_nonce,
            user["did"],
            user["session_id"],
        ],
    )


@router.post("/logout")
def oauth_logout(
    request: Request,
    response: Response,
    session: SessionDep,
    user: CurrentUserDep,
):
    client_id, _ = compute_client_id(str(request.base_url))
    try:
        revoke_token_request(user, client_id, CLIENT_SECRET_JWK)
    except Exception as e:
        print("Error during token revocation:", e)
        # but still proceed to delete the session on our end

    query_db(
        session,
        "DELETE FROM oauth_session WHERE did = ? AND session_id = ?;",
        [user["did"], user["session_id"]],
    )
    response.delete_cookie("user_did")
    response.delete_cookie("session_id")
