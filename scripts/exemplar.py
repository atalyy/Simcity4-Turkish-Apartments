"""Binary SimCity 4 exemplar IO for independently authored building and lot data."""
import struct

EXEMPLAR = 0x6534284A
COHORT = 0x05342861
UINT8, UINT16, UINT32, SINT32, SINT64, FLOAT32, BOOL, STRING = (
    0x0100, 0x0200, 0x0300, 0x0700, 0x0800, 0x0900, 0x0B00, 0x0C00
)
FORMATS = {UINT8:"B", UINT16:"H", UINT32:"I", SINT32:"i", SINT64:"q", FLOAT32:"f", BOOL:"B"}


def encode(properties, parent=(0, 0, 0)):
    data = bytearray(struct.pack("<8s4I", b"EQZB1###", *parent, len(properties)))
    for prop, (kind, value) in sorted(properties.items()):
        if kind == STRING:
            raw = value.encode("cp1252")
            data += struct.pack("<IHHBI", prop, kind, 0x80, 0, len(raw)) + raw
        elif isinstance(value, (tuple, list)):
            data += struct.pack("<IHHBI", prop, kind, 0x80, 0, len(value))
            data += struct.pack("<" + FORMATS[kind] * len(value), *value)
        else:
            data += struct.pack("<IHHB" + FORMATS[kind], prop, kind, 0, 0, value)
    return bytes(data)


def decode(data):
    magic, t, g, i, count = struct.unpack_from("<8s4I", data)
    if magic not in (b"EQZB1###", b"CQZB1###"):
        raise ValueError("Unsupported binary exemplar header")
    props = {}
    offset = 24
    for _ in range(count):
        prop, kind, key, _ = struct.unpack_from("<IHHB", data, offset)
        offset += 9
        if key == 0x80:
            number, = struct.unpack_from("<I", data, offset)
            offset += 4
        elif key == 0:
            number = 1
        else:
            raise ValueError(f"Unknown exemplar key type: {key:04x}")
        if kind == STRING:
            value = data[offset:offset + number].decode("cp1252", errors="replace")
            offset += number
        else:
            fmt = "<" + FORMATS[kind] * number
            values = struct.unpack_from(fmt, data, offset)
            offset += struct.calcsize(fmt)
            value = values if key else values[0]
        if prop in props:
            raise ValueError(f"Duplicate property {prop:08x}")
        props[prop] = kind, value
    if offset != len(data):
        raise ValueError(f"Unexpected exemplar remainder of {len(data) - offset} bytes")
    return (t, g, i), props
