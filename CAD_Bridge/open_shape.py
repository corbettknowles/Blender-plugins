# ============================================================
# CAD Bridge (STEP)
# File: open_shape.py
# Maintainer: Corbett Knowles
# Version: 0.2.0 (development)
# Copyright (C) 2026 Corbett Knowles
# SPDX-License-Identifier: AGPL-3.0-only
#
# Description:
# Native Onshape cloud CAD integration using REST API
# and HMAC-SHA256 request authentication.
#
# Supported input formats:
# STEP, STP, OBJ and STL
#
# Target platforms:
# Windows, Linux and macOS
#
# Repository:
# https://github.com/corbettknowles/Blender-plugins
# ============================================================

import base64
import hashlib
import hmac
import json
import logging
import math
import os
from pathlib import Path
import re
import secrets
import ssl
import time

from email.utils import formatdate
from urllib.parse import urlsplit
from urllib.request import (
    Request,
    build_opener,
    HTTPRedirectHandler,
    HTTPSHandler,
)
from urllib.error import HTTPError, URLError


LOG = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://cad.onshape.com"
DEFAULT_API_VERSION = "v6"

SUPPORTED_FORMATS = (
    ".step",
    ".stp",
    ".obj",
    ".stl",
)

SUPPORTED_UNITS = (
    "millimeter",
    "centimeter",
    "meter",
    "inch",
    "foot",
    "yard",
)

MAX_UPLOAD_SIZE = 128 * 1024 * 1024


class OnshapeError(RuntimeError):
    """Onshape API or translation failure."""


class _NoRedirect(HTTPRedirectHandler):
    """Prevent automatic forwarding of credentials."""

    def redirect_request(
        self,
        req,
        fp,
        code,
        msg,
        headers,
        newurl
    ):
        return None


def _validate_id(value, label):
    """Validate an Onshape resource identifier."""

    if not isinstance(value, str):
        raise ValueError(f"Invalid {label}.")

    if not re.fullmatch(r"[a-fA-F0-9]{24}", value):
        raise ValueError(f"Invalid {label}: {value}")

    return value


def _validate_base_url(base_url):
    """Restrict API requests to HTTPS Onshape hosts."""

    parsed = urlsplit(base_url)

    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "Invalid Onshape server URL."
        )

    if not re.fullmatch(
        r"[a-zA-Z0-9-]+\.onshape\.com",
        parsed.hostname
    ):
        raise ValueError(
            "Only official Onshape hosts are allowed."
        )

    return f"https://{parsed.hostname}"


def _get_credentials(access_key=None, secret_key=None):
    """Read credentials without storing them in source code."""

    access_key = (
        access_key
        or os.environ.get("ONSHAPE_ACCESS_KEY")
    )

    secret_key = (
        secret_key
        or os.environ.get("ONSHAPE_SECRET_KEY")
    )

    if not access_key or not secret_key:
        raise OnshapeError(
            "Onshape API credentials are missing. "
            "Configure ONSHAPE_ACCESS_KEY and "
            "ONSHAPE_SECRET_KEY."
        )

    if not isinstance(access_key, str):
        raise ValueError("Invalid Onshape access key.")

    if not isinstance(secret_key, str):
        raise ValueError("Invalid Onshape secret key.")

    if any(ord(c) < 32 for c in access_key + secret_key):
        raise ValueError("Invalid credential characters.")

    return access_key, secret_key


def parse_document_url(document_url):
    """
    Extract the server, document ID and workspace ID.

    Only writable workspace URLs are supported.
    """

    parsed = urlsplit(document_url)

    base_url = _validate_base_url(
        f"{parsed.scheme}://{parsed.netloc}"
    )

    parts = parsed.path.strip("/").split("/")

    if (
        len(parts) < 4
        or parts[0] != "documents"
        or parts[2] != "w"
    ):
        raise ValueError(
            "A writable Onshape workspace URL "
            "is required."
        )

    document_id = _validate_id(
        parts[1],
        "document ID"
    )

    workspace_id = _validate_id(
        parts[3],
        "workspace ID"
    )

    return base_url, document_id, workspace_id


def _signed_headers(
    method,
    url,
    content_type,
    access_key,
    secret_key
):
    """Generate authenticated Onshape request headers."""

    nonce = secrets.token_hex(16)

    date = formatdate(usegmt=True)

    parsed = urlsplit(url)

    signing_string = (
        method.upper() + "\n"
        + nonce + "\n"
        + date + "\n"
        + content_type + "\n"
        + parsed.path + "\n"
        + parsed.query + "\n"
    ).lower()

    digest = hmac.new(
        secret_key.encode("utf-8"),
        signing_string.encode("utf-8"),
        hashlib.sha256
    ).digest()

    signature = base64.b64encode(
        digest
    ).decode("ascii")

    return {
        "Authorization": (
            f"On {access_key}:"
            f"HmacSHA256:{signature}"
        ),
        "Date": date,
        "On-Nonce": nonce,
        "Content-Type": content_type,
        "Accept": "application/json",
        "User-Agent": "CAD-Bridge/0.2.0",
    }


def _request(
    method,
    url,
    access_key,
    secret_key,
    *,
    data=None,
    content_type="application/json",
    timeout=60
):
    """Execute an authenticated HTTPS API request."""

    headers = _signed_headers(
        method,
        url,
        content_type,
        access_key,
        secret_key
    )

    request = Request(
        url,
        data=data,
        headers=headers,
        method=method
    )

    opener = build_opener(
        _NoRedirect(),
        HTTPSHandler(
            context=ssl.create_default_context()
        )
    )

    try:

        with opener.open(
            request,
            timeout=timeout
        ) as response:

            payload = response.read()

    except HTTPError as exc:

        messages = {
            400: "Invalid API request.",
            401: "Authentication failed.",
            403: "Insufficient API permissions.",
            404: "Document or API endpoint not found.",
            413: "Uploaded file is too large.",
            429: "Onshape API rate limit exceeded.",
        }

        message = messages.get(
            exc.code,
            "Unexpected Onshape API response."
        )

        raise OnshapeError(
            f"HTTP {exc.code}: {message}"
        ) from None

    except (URLError, TimeoutError, OSError) as exc:

        raise OnshapeError(
            f"Onshape connection failed: {exc}"
        ) from exc

    try:

        result = json.loads(
            payload.decode("utf-8")
        )

    except (ValueError, UnicodeError) as exc:

        raise OnshapeError(
            "Onshape returned an invalid JSON response."
        ) from exc

    if not isinstance(result, dict):

        raise OnshapeError(
            "Unexpected Onshape API response format."
        )

    return result


def _make_multipart(source, fields):
    """Construct a multipart CAD file upload."""

    boundary = secrets.token_hex(24)

    sections = []

    for name, value in fields.items():

        sections.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; '
                f'name="{name}"\r\n\r\n'
                f"{value}\r\n"
            ).encode("utf-8")
        )

    # Protect multipart headers from malformed filenames.
    filename = source.name.replace('"', "_")

    if any(ord(c) < 32 for c in filename):
        raise ValueError(
            "Invalid source filename."
        )

    sections.append(
        (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; '
            f'name="file"; filename="{filename}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
        ).encode("utf-8")
    )

    with source.open("rb") as stream:

        file_data = stream.read(
            MAX_UPLOAD_SIZE + 1
        )

    if len(file_data) > MAX_UPLOAD_SIZE:

        raise ValueError(
            "Source exceeds the current 128 MiB "
            "upload limit."
        )

    if not file_data:
        raise ValueError("Source file is empty.")

    sections.append(file_data)

    sections.append(b"\r\n")

    sections.append(
        f"--{boundary}--\r\n".encode("ascii")
    )

    return (
        b"".join(sections),
        f"multipart/form-data; boundary={boundary}"
    )


def _validate_api_version(api_version):

    if not re.fullmatch(r"v[1-9][0-9]*", api_version):
        raise ValueError("Invalid Onshape API version.")

    return api_version


def get_translation_status(
    translation_id,
    *,
    access_key=None,
    secret_key=None,
    base_url=DEFAULT_BASE_URL,
    api_version=DEFAULT_API_VERSION,
    timeout=60
):
    """Check an existing Onshape translation job."""

    translation_id = _validate_id(
        translation_id,
        "translation ID"
    )

    base_url = _validate_base_url(base_url)

    api_version = _validate_api_version(api_version)

    access_key, secret_key = _get_credentials(
        access_key,
        secret_key
    )

    url = (
        f"{base_url}/api/{api_version}"
        f"/translations/{translation_id}"
    )

    return _request(
        "GET",
        url,
        access_key,
        secret_key,
        timeout=timeout
    )


def export_onshape(
    source_path,
    document_url,
    *,
    access_key=None,
    secret_key=None,
    api_version=DEFAULT_API_VERSION,
    timeout=900,
    request_timeout=120,
    poll_interval=5,
    flatten_assemblies=False,
    mesh_units=None,
    confirm_upload=False
):
    """
    Import STEP, STP, OBJ or STL into Onshape.

    Returns translation information and native
    Onshape document URLs.

    No local native Onshape file is generated.
    """

    # Require explicit authorization for cloud transfer.
    if confirm_upload is not True:

        raise OnshapeError(
            "Cloud upload requires explicit confirmation."
        )

    source = Path(
        source_path
    ).expanduser().resolve(strict=True)

    if (
        not source.is_file()
        or source.suffix.lower()
        not in SUPPORTED_FORMATS
    ):
        raise ValueError(
            "A STEP, STP, OBJ or STL file is required."
        )

    size = source.stat().st_size

    if size == 0:

        raise ValueError(
            "Source geometry file is empty."
        )

    if size > MAX_UPLOAD_SIZE:

        raise ValueError(
            "Source exceeds the current 128 MiB "
            "upload limit."
        )

    for value in (
        timeout,
        request_timeout,
        poll_interval
    ):

        if not math.isfinite(value) or value <= 0:
            raise ValueError(
                "Timeouts and polling intervals "
                "must be finite and positive."
            )

    base_url, document_id, workspace_id = (
        parse_document_url(document_url)
    )

    api_version = _validate_api_version(api_version)

    access_key, secret_key = _get_credentials(
        access_key,
        secret_key
    )

    fields = {
        "formatName": "",
        "translate": "true",
        "storeInDocument": "true",
        "flattenAssemblies": (
            "true" if flatten_assemblies else "false"
        ),
    }

    # OBJ and STL files do not reliably encode units.
    if source.suffix.lower() in (".obj", ".stl"):

        if mesh_units not in SUPPORTED_UNITS:

            raise ValueError(
                "Select explicit mesh units: "
                + ", ".join(SUPPORTED_UNITS)
            )

        fields["unit"] = mesh_units

    payload, content_type = _make_multipart(
        source,
        fields
    )

    upload_url = (
        f"{base_url}/api/{api_version}/translations"
        f"/d/{document_id}/w/{workspace_id}"
    )

    deadline = time.monotonic() + timeout

    LOG.info(
        "Starting Onshape import: %s",
        source.name
    )

    # Do not automatically retry POST requests.
    # A retry could create duplicate Onshape elements.

    result = _request(
        "POST",
        upload_url,
        access_key,
        secret_key,
        data=payload,
        content_type=content_type,
        timeout=min(request_timeout, timeout)
    )

    del payload

    translation_id = _validate_id(
        result.get("id"),
        "translation ID"
    )

    LOG.info(
        "Onshape translation ID: %s",
        translation_id
    )

    # Poll the asynchronous translation.
    while True:

        state = str(
            result.get("requestState", "")
        ).upper()

        if state == "DONE":
            break

        if state in (
            "FAILED",
            "CANCELED",
            "CANCELLED",
            "ABORTED"
        ):

            raise OnshapeError(
                "Onshape translation failed: "
                + str(
                    result.get("failureReason")
                    or state
                )
                + f" (job {translation_id})"
            )

        if state not in (
            "ACTIVE",
            "PENDING",
            "RUNNING",
            "QUEUED",
            "PROCESSING"
        ):

            raise OnshapeError(
                f"Unexpected translation state: {state}. "
                f"Job: {translation_id}"
            )

        remaining = deadline - time.monotonic()

        if remaining <= 0:

            raise OnshapeError(
                f"Translation timed out after "
                f"{timeout} seconds. "
                f"Job ID: {translation_id}. "
                "The cloud job may still be running."
            )

        time.sleep(
            min(poll_interval, remaining)
        )

        remaining = deadline - time.monotonic()

        if remaining <= 0:

            raise OnshapeError(
                "Translation polling timed out. "
                f"Job ID: {translation_id}"
            )

        try:

            result = get_translation_status(
                translation_id,
                access_key=access_key,
                secret_key=secret_key,
                base_url=base_url,
                api_version=api_version,
                timeout=min(
                    request_timeout,
                    remaining
                )
            )

        except OnshapeError as exc:

            raise OnshapeError(
                f"{exc} Translation ID: "
                f"{translation_id}"
            ) from exc

    # Validate the resulting cloud document.
    result_document_id = _validate_id(
        result.get("resultDocumentId")
        or document_id,
        "result document ID"
    )

    result_workspace_id = _validate_id(
        result.get("resultWorkspaceId")
        or workspace_id,
        "result workspace ID"
    )

    element_ids = (
        result.get("resultElementIds") or []
    )

    if not isinstance(element_ids, list):

        raise OnshapeError(
            "Unexpected result element format."
        )

    if not element_ids:

        raise OnshapeError(
            "Translation completed but no result "
            "elements were reported. "
            f"Job ID: {translation_id}"
        )

    element_ids = [
        _validate_id(item, "element ID")
        for item in element_ids
    ]

    workspace_url = (
        f"{base_url}/documents/{result_document_id}"
        f"/w/{result_workspace_id}"
    )

    element_urls = [
        f"{workspace_url}/e/{element_id}"
        for element_id in element_ids
    ]

    LOG.info(
        "Onshape translation completed: %s",
        translation_id
    )

    return {
        "translation_id": translation_id,
        "state": "DONE",
        "document_id": result_document_id,
        "workspace_id": result_workspace_id,
        "element_ids": element_ids,
        "document_url": workspace_url,
        "element_urls": element_urls,
        "failure_reason": result.get("failureReason"),
    }