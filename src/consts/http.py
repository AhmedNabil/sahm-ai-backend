"""HTTP status codes and related constants."""

from enum import IntEnum


class HTTPStatus(IntEnum):
    """HTTP status codes following RFC 7231."""

    # 2xx Success
    OK = 200
    CREATED = 201
    ACCEPTED = 202
    NO_CONTENT = 204

    # 4xx Client Errors
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    FORBIDDEN = 403
    NOT_FOUND = 404
    METHOD_NOT_ALLOWED = 405
    CONFLICT = 409
    UNPROCESSABLE_ENTITY = 422
    TOO_MANY_REQUESTS = 429

    # 5xx Server Errors
    INTERNAL_SERVER_ERROR = 500
    BAD_GATEWAY = 502
    SERVICE_UNAVAILABLE = 503
    GATEWAY_TIMEOUT = 504


# Backward compatibility (deprecated - use HTTPStatus enum instead)
HTTP_200_OK = HTTPStatus.OK
HTTP_201_CREATED = HTTPStatus.CREATED
HTTP_202_ACCEPTED = HTTPStatus.ACCEPTED
HTTP_204_NO_CONTENT = HTTPStatus.NO_CONTENT
HTTP_400_BAD_REQUEST = HTTPStatus.BAD_REQUEST
HTTP_401_UNAUTHORIZED = HTTPStatus.UNAUTHORIZED
HTTP_403_FORBIDDEN = HTTPStatus.FORBIDDEN
HTTP_404_NOT_FOUND = HTTPStatus.NOT_FOUND
HTTP_405_METHOD_NOT_ALLOWED = HTTPStatus.METHOD_NOT_ALLOWED
HTTP_409_CONFLICT = HTTPStatus.CONFLICT
HTTP_422_UNPROCESSABLE_ENTITY = HTTPStatus.UNPROCESSABLE_ENTITY
HTTP_429_TOO_MANY_REQUESTS = HTTPStatus.TOO_MANY_REQUESTS
HTTP_500_INTERNAL_SERVER_ERROR = HTTPStatus.INTERNAL_SERVER_ERROR
HTTP_502_BAD_GATEWAY = HTTPStatus.BAD_GATEWAY
HTTP_503_SERVICE_UNAVAILABLE = HTTPStatus.SERVICE_UNAVAILABLE
HTTP_504_GATEWAY_TIMEOUT = HTTPStatus.GATEWAY_TIMEOUT


class HTTPHeader(str):
    """Common HTTP headers."""

    CONTENT_TYPE = "Content-Type"
    AUTHORIZATION = "Authorization"
    X_API_KEY = "X-API-Key"
    X_REQUEST_ID = "X-Request-ID"
    X_RATE_LIMIT = "X-RateLimit-Limit"
    X_RATE_LIMIT_REMAINING = "X-RateLimit-Remaining"
    X_RATE_LIMIT_RESET = "X-RateLimit-Reset"


# Backward compatibility (deprecated - use HTTPHeader class instead)
HEADER_CONTENT_TYPE = HTTPHeader.CONTENT_TYPE
HEADER_AUTHORIZATION = HTTPHeader.AUTHORIZATION
HEADER_X_API_KEY = HTTPHeader.X_API_KEY
HEADER_X_REQUEST_ID = HTTPHeader.X_REQUEST_ID
HEADER_X_RATE_LIMIT = HTTPHeader.X_RATE_LIMIT
HEADER_X_RATE_LIMIT_REMAINING = HTTPHeader.X_RATE_LIMIT_REMAINING
HEADER_X_RATE_LIMIT_RESET = HTTPHeader.X_RATE_LIMIT_RESET


class ContentType(str):
    """Common content types."""

    JSON = "application/json"
    TEXT = "text/plain"
    HTML = "text/html"
    XML = "application/xml"
    FORM = "application/x-www-form-urlencoded"
    MULTIPART = "multipart/form-data"


# Backward compatibility (deprecated - use ContentType class instead)
CONTENT_TYPE_JSON = ContentType.JSON
CONTENT_TYPE_TEXT = ContentType.TEXT
CONTENT_TYPE_HTML = ContentType.HTML
CONTENT_TYPE_XML = ContentType.XML
CONTENT_TYPE_FORM = ContentType.FORM
CONTENT_TYPE_MULTIPART = ContentType.MULTIPART


class HTTPMethod(str):
    """HTTP methods following RFC 7231."""

    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    OPTIONS = "OPTIONS"
    HEAD = "HEAD"


# Backward compatibility (deprecated - use HTTPMethod class instead)
METHOD_GET = HTTPMethod.GET
METHOD_POST = HTTPMethod.POST
METHOD_PUT = HTTPMethod.PUT
METHOD_PATCH = HTTPMethod.PATCH
METHOD_DELETE = HTTPMethod.DELETE
METHOD_OPTIONS = HTTPMethod.OPTIONS
METHOD_HEAD = HTTPMethod.HEAD
