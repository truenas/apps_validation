from .attrs_params import TEXT_MAX_LENGTH, IPAddrAttrs, StringAttrs, TextAttrs
from .base import BaseSchema


class StringSchema(BaseSchema):
    ATTRS = StringAttrs
    SCHEMA_NAME = "string"

    def __init__(self, data):
        self.min_length = self.max_length = self.enum = self.private = (
            self.valid_chars
        ) = self.valid_chars_error = None
        super().__init__(data=data)


class TextFieldSchema(StringSchema):
    ATTRS = TextAttrs
    SCHEMA_NAME = "text"

    def __init__(self, data):
        super().__init__(data)
        self.max_length = TEXT_MAX_LENGTH


class PathSchema(BaseSchema):
    ATTRS = StringAttrs
    SCHEMA_NAME = "path"


class HostPathSchema(BaseSchema):
    ATTRS = StringAttrs
    SCHEMA_NAME = "hostpath"


class HostPathDirSchema(BaseSchema):
    ATTRS = StringAttrs
    SCHEMA_NAME = "hostpathdirectory"


class HostPathFileSchema(BaseSchema):
    ATTRS = StringAttrs
    SCHEMA_NAME = "hostpathfile"


class URISchema(BaseSchema):
    ATTRS = StringAttrs
    SCHEMA_NAME = "uri"


class IPAddrSchema(BaseSchema):
    ATTRS = IPAddrAttrs
    SCHEMA_NAME = "ipaddr"

    def __init__(self, data):
        self.ipv4 = self.ipv6 = self.cidr = None
        super().__init__(data=data)
