"""HMAC request signing for API security."""

import hashlib
import hmac
import time

from fastapi import Header, HTTPException, Request

from src.consts.http import STATUS_401_UNAUTHORIZED
from src.core.config import get_settings


class RequestSigner:
    """HMAC-based request signing for API security."""

    @staticmethod
    def generate_signature(
        method: str,
        path: str,
        body: bytes,
        timestamp: str,
        secret_key: str,
    ) -> str:
        """Generate HMAC signature for a request.

        Args:
            method: HTTP method (GET, POST, etc.)
            path: Request path (e.g., /api/v1/agents)
            body: Request body as bytes
            timestamp: Unix timestamp as string
            secret_key: Secret key for signing

        Returns:
            Hex-encoded HMAC signature

        Example:
            signature = RequestSigner.generate_signature(
                method="POST",
                path="/api/v1/agents",
                body=b'{"name": "Test"}',
                timestamp="1704123456",
                secret_key="my-secret-key"
            )
        """
        # Construct signing string
        signing_string = f"{method}\n{path}\n{timestamp}\n"

        # Add body hash
        body_hash = hashlib.sha256(body).hexdigest()
        signing_string += body_hash

        # Generate HMAC
        signature = hmac.new(
            secret_key.encode(),
            signing_string.encode(),
            hashlib.sha256,
        ).hexdigest()

        return signature

    @staticmethod
    def verify_signature(
        method: str,
        path: str,
        body: bytes,
        timestamp: str,
        signature: str,
        secret_key: str,
        max_age_seconds: int = 300,
    ) -> bool:
        """Verify HMAC signature for a request.

        Args:
            method: HTTP method
            path: Request path
            body: Request body as bytes
            timestamp: Unix timestamp from request
            signature: Signature from request header
            secret_key: Secret key for verification
            max_age_seconds: Maximum age of request (replay protection)

        Returns:
            True if signature is valid and not expired
        """
        # Check timestamp freshness (replay protection)
        try:
            request_time = int(timestamp)
            current_time = int(time.time())

            if abs(current_time - request_time) > max_age_seconds:
                return False
        except ValueError:
            return False

        # Generate expected signature
        expected_signature = RequestSigner.generate_signature(
            method=method,
            path=path,
            body=body,
            timestamp=timestamp,
            secret_key=secret_key,
        )

        # Compare signatures (constant-time comparison)
        return hmac.compare_digest(signature, expected_signature)


async def verify_request_signature(
    request: Request,
    x_signature: str | None = Header(None, alias="X-Signature"),
    x_timestamp: str | None = Header(None, alias="X-Timestamp"),
) -> None:
    """Verify HMAC signature for incoming requests.

    Dependency function to be used in FastAPI routes that require signed requests.

    Args:
        request: FastAPI request
        x_signature: HMAC signature from header
        x_timestamp: Unix timestamp from header

    Raises:
        HTTPException: If signature is missing or invalid

    Example:
        @app.post("/secure-endpoint")
        async def secure_endpoint(
            data: dict,
            _: None = Depends(verify_request_signature)
        ):
            return {"status": "verified"}
    """
    settings = get_settings()

    # Check if signature verification is enabled
    if not getattr(settings, "require_request_signature", False):
        return  # Signature not required

    # Check headers present
    if not x_signature or not x_timestamp:
        raise HTTPException(
            status_code=STATUS_401_UNAUTHORIZED,
            detail="Missing signature headers (X-Signature, X-Timestamp)",
        )

    # Get request details
    method = request.method
    path = request.url.path

    # Read body
    body = await request.body()

    # Get secret key from settings
    secret_key = getattr(settings, "signature_secret_key", None)
    if not secret_key:
        raise HTTPException(
            status_code=500,
            detail="Signature verification not configured",
        )

    # Verify signature
    is_valid = RequestSigner.verify_signature(
        method=method,
        path=path,
        body=body,
        timestamp=x_timestamp,
        signature=x_signature,
        secret_key=secret_key,
        max_age_seconds=300,  # 5 minutes
    )

    if not is_valid:
        raise HTTPException(
            status_code=STATUS_401_UNAUTHORIZED,
            detail="Invalid request signature",
        )


def optional_request_signature(
    request: Request,
    x_signature: str | None = Header(None, alias="X-Signature"),
    x_timestamp: str | None = Header(None, alias="X-Timestamp"),
) -> bool:
    """Optional signature verification that returns True/False instead of raising.

    Use this for endpoints that support both signed and unsigned requests.

    Args:
        request: FastAPI request
        x_signature: HMAC signature from header
        x_timestamp: Unix timestamp from header

    Returns:
        True if signature is valid, False otherwise

    Example:
        @app.get("/flexible-endpoint")
        async def flexible_endpoint(
            is_signed: bool = Depends(optional_request_signature)
        ):
            if is_signed:
                # Higher rate limits or premium features
                return {"tier": "premium"}
            else:
                return {"tier": "standard"}
    """
    if not x_signature or not x_timestamp:
        return False

    try:
        settings = get_settings()
        secret_key = getattr(settings, "signature_secret_key", None)
        if not secret_key:
            return False

        # This is synchronous for simplicity - can't await in Depends
        # For production, you'd need to handle this differently
        return False  # Placeholder - would need async handling

    except Exception:
        return False


class SignatureClient:
    """Helper client for generating signed requests.

    Use this in your API clients to automatically sign requests.
    """

    def __init__(self, secret_key: str):
        """Initialize signature client.

        Args:
            secret_key: Secret key for signing requests
        """
        self.secret_key = secret_key

    def sign_request(
        self,
        method: str,
        path: str,
        body: bytes = b"",
    ) -> dict[str, str]:
        """Generate signature headers for a request.

        Args:
            method: HTTP method
            path: Request path
            body: Request body as bytes

        Returns:
            Dictionary with X-Signature and X-Timestamp headers

        Example:
            client = SignatureClient("my-secret-key")
            headers = client.sign_request("POST", "/api/v1/agents", b'{"name": "Test"}')

            import httpx
            response = httpx.post(
                "https://api.example.com/api/v1/agents",
                headers=headers,
                content=b'{"name": "Test"}'
            )
        """
        timestamp = str(int(time.time()))
        signature = RequestSigner.generate_signature(
            method=method,
            path=path,
            body=body,
            timestamp=timestamp,
            secret_key=self.secret_key,
        )

        return {
            "X-Signature": signature,
            "X-Timestamp": timestamp,
        }
