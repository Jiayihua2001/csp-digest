"""How csp-digest signs in to the Claude API: an API key, or keyless sign-in in GitHub Actions.

Keyless sign-in (workload identity federation) lets the workflows prove who they are with GitHub's own
identity token, so no key is stored anywhere and nothing expires. It is on when the repository variables
ANTHROPIC_FEDERATION_RULE_ID and ANTHROPIC_ORGANIZATION_ID are set (README: "Signing in without an API
key"). Otherwise ANTHROPIC_API_KEY works exactly as before; runs on a laptop always use it.

credential() takes the place of os.environ.get("ANTHROPIC_API_KEY"): it returns the key, FEDERATION or
None, and the code passes it around where it used to pass the key. post() sends one Messages API request
with it. The key path is standard library only; keyless sign-in needs the Claude SDK (anthropic>=2.14),
which the workflows install when the variables are set.
"""
from __future__ import annotations

import email.message
import io
import json
import os
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.anthropic.com/v1/messages"
AUDIENCE = "https://api.anthropic.com"
FEDERATION = "workload-identity-federation"   # what credential() returns in place of a key


def federation_configured() -> bool:
    return bool(os.environ.get("ANTHROPIC_FEDERATION_RULE_ID") and os.environ.get("ANTHROPIC_ORGANIZATION_ID"))


def credential():
    """The API key, FEDERATION, or None when neither is set up. Keyless wins over a leftover key."""
    if federation_configured():
        return FEDERATION
    return os.environ.get("ANTHROPIC_API_KEY") or None


def describe(cred) -> str:
    """For logs: how this run signs in (never the key itself)."""
    if cred == FEDERATION:
        how = "GitHub OIDC" if os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL") else "identity token file"
        return f"workload identity federation ({how})"
    return "API key" if cred else "none"


def github_oidc_token() -> str:
    """A fresh GitHub Actions identity token for the Claude API (needs `id-token: write`).

    GitHub's tokens last about five minutes and can be exchanged only once, so the SDK asks for a new one
    each time it refreshes its access token."""
    url = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"]
    sep = "&" if urllib.parse.urlsplit(url).query else "?"
    req = urllib.request.Request(url + sep + urllib.parse.urlencode({"audience": AUDIENCE}),
                                 headers={"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["value"]


_client = None


def _sdk_client():
    """One SDK client per run, signed in with federation. Retries stay with the callers (max_retries=0)."""
    global _client
    if _client is None:
        import anthropic  # only keyless sign-in needs the SDK

        if os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"):
            creds = anthropic.WorkloadIdentityCredentials(
                identity_token_provider=github_oidc_token,
                federation_rule_id=os.environ["ANTHROPIC_FEDERATION_RULE_ID"],
                organization_id=os.environ["ANTHROPIC_ORGANIZATION_ID"],
                service_account_id=os.environ.get("ANTHROPIC_SERVICE_ACCOUNT_ID") or None,
                workspace_id=os.environ.get("ANTHROPIC_WORKSPACE_ID") or None,
            )
            _client = anthropic.Anthropic(credentials=creds, max_retries=0)
        else:
            # Outside Actions the SDK finds ANTHROPIC_IDENTITY_TOKEN_FILE itself. A key in the environment
            # would win over it, so it goes.
            os.environ.pop("ANTHROPIC_API_KEY", None)
            _client = anthropic.Anthropic(max_retries=0)
    return _client


def _http_error(code: int, body: bytes, headers=None) -> urllib.error.HTTPError:
    msg = email.message.Message()
    for k, v in (headers or {}).items():
        msg[k] = v
    return urllib.error.HTTPError(API, code, f"HTTP {code}", msg, io.BytesIO(body))


def post(body: dict, cred: str, betas=None, timeout: float = 240) -> dict:
    """Send one Messages API request and return the response JSON.

    Either way an HTTP error raises urllib.error.HTTPError with the API's error body, and a rejected
    identity token counts as a 401, so the callers' retry and error handling don't depend on how the run
    signed in."""
    if cred == FEDERATION:
        import anthropic

        options = {"timeout": timeout}
        if betas:
            options["headers"] = {"anthropic-beta": ",".join(betas)}
        try:
            return _sdk_client().post("/v1/messages", body=body, cast_to=object, options=options)
        except anthropic.APIStatusError as e:
            raise _http_error(e.status_code, e.response.content, e.response.headers) from e
        except Exception as e:  # noqa: BLE001 - the token exchange can fail inside the request
            for err in (e, e.__cause__, e.__context__):
                code = getattr(err, "status_code", None)
                if isinstance(code, int) and 400 <= code < 500:
                    raise _http_error(code, str(err).encode("utf-8", "replace")) from e
            raise
    headers = {"x-api-key": cred, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    if betas:
        headers["anthropic-beta"] = ",".join(betas)
    req = urllib.request.Request(API, data=json.dumps(body).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())
