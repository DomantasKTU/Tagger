from fastapi import status


UNAUTHORIZED_ERROR = {
    status.HTTP_401_UNAUTHORIZED: {"description": "Authentication is required or invalid"}
}
FORBIDDEN_ERROR = {
    status.HTTP_403_FORBIDDEN: {"description": "The caller is not allowed to perform this operation"}
}
VALIDATION_ERROR = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "description": "Request validation failed"
    }
}
NOT_FOUND_ERROR = {
    status.HTTP_404_NOT_FOUND: {"description": "Requested resource was not found"}
}
BAD_REQUEST_ERROR = {
    status.HTTP_400_BAD_REQUEST: {"description": "Request conflicts with the resource URL"}
}
CONFLICT_ERROR = {
    status.HTTP_409_CONFLICT: {"description": "Request conflicts with existing data"}
}
PAYLOAD_TOO_LARGE_ERROR = {
    status.HTTP_413_CONTENT_TOO_LARGE: {"description": "Uploaded image is too large"}
}
UNSUPPORTED_MEDIA_ERROR = {
    status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: {
        "description": "Uploaded file is not a supported image type"
    }
}
SERVER_ERROR = {
    status.HTTP_500_INTERNAL_SERVER_ERROR: {
        "description": "An unexpected database or storage error occurred"
    }
}