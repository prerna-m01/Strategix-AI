class ResourceNotFoundException(Exception):
    def __init__(self, resource: str):
        self.resource = resource


class InvalidFieldException(Exception):
    """One field of the request is wrong in a way only the database can tell."""

    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message


class DuplicateResourceException(Exception):
    def __init__(self, resource: str):
        self.resource = resource


class ValidationException(Exception):
    def __init__(self, message: str):
        self.message = message