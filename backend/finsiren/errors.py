from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class ServiceError(APIException):
    def __init__(self, status, code, message):
        self.status_code = status
        super().__init__(message, code)


def handle(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    data = response.data
    field = ""
    while isinstance(data, (dict, list)) and data:
        if isinstance(data, list):
            data = data[0]
        else:
            key = next(iter(data))
            if key not in ("detail", "non_field_errors"):
                field = key + " "
            data = data[key]
    response.content_type = "application/json"
    response.data = {"error": {
        "code": getattr(data, "code", "request_error").upper(),
        "message": field + str(data),
    }}
    return response
