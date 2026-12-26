"""Read SimCity 4 DBPF 1.0/7.0 and write uncompressed 1.0/7.0 packages."""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import struct

HEADER = 96
ROW = struct.Struct("<5I")
DIRECTORY = (0xE86B1EEF, 0xE86B1EEF, 0x286B1F03)
FSH = 0x7AB50E44
SC4PATH = 0x296678F7
RUL = 0x0A5BCF4B


class PackageError(ValueError):
    pass


@dataclass(frozen=True)
class Package:
    stream: object
    entries: dict
    compressed: dict

    def read_raw(self, key):
        offset, size = self.entries[key]
        self.stream.seek(offset)
        data = self.stream.read(size)
        if len(data) != size:
            raise PackageError("Truncated DBPF resource")
        return data

    def read(self, key):
        data = self.read_raw(key)
        if key in self.compressed:
            return decompress(data, self.compressed[key])
        return data


@contextmanager
def open_package(path, *, read_directory=True):
    path = Path(path)
    with path.open("rb") as stream:
        header = stream.read(HEADER)
        if len(header) != HEADER or header[:4] != b"DBPF":
            raise PackageError(f"{path}: missing DBPF header")
        major, minor = struct.unpack_from("<2I", header, 4)
        index_version, count, index_offset, index_size = struct.unpack_from("<4I", header, 32)
        file_size = path.stat().st_size
        if (major, minor, index_version) != (1, 0, 7):
            raise PackageError(f"{path}: unsupported DBPF version {major}.{minor}/{index_version}")
        if count and (index_size != count * ROW.size or index_offset < HEADER
                      or index_offset + index_size > file_size):
            raise PackageError(f"{path}: invalid DBPF index range")
        stream.seek(index_offset)
        entries = {}
        for kind, group, instance, offset, size in ROW.iter_unpack(stream.read(index_size)):
            if size and (offset < HEADER or offset + size > file_size):
                raise PackageError(f"{path}: invalid DBPF resource range")
            key = kind, group, instance
            if key in entries:
                raise PackageError(f"{path}: duplicate DBPF key {key}")
            entries[key] = offset, size
        compressed = {}
        package = Package(stream, entries, compressed)
        if read_directory and DIRECTORY in entries:
            for kind, group, instance, size in struct.iter_unpack("<4I", package.read_raw(DIRECTORY)):
                compressed[kind, group, instance] = size
        yield package


def decompress(data, expected):
    if data[4:6] != b"\x10\xfb" or int.from_bytes(data[6:9], "big") != expected:
        raise PackageError("Invalid SC4 RefPack header or size")
    cursor = 9
    result = bytearray()
    while cursor < len(data):
        command = data[cursor]
        cursor += 1
        length = distance = 0
        if command >= 0xFC:
            literals = command & 3
        elif command >= 0xE0:
            literals = ((command & 0x1F) << 2) + 4
        elif command >= 0xC0:
            a, b, c = data[cursor:cursor + 3]
            cursor += 3
            literals = command & 3
            length = ((command & 0x0C) << 6) + c + 5
            distance = ((command & 0x10) << 12) + (a << 8) + b + 1
        elif command >= 0x80:
            a, b = data[cursor:cursor + 2]
            cursor += 2
            literals = a >> 6
            length = (command & 0x3F) + 4
            distance = ((a & 0x3F) << 8) + b + 1
        else:
            a = data[cursor]
            cursor += 1
            literals = command & 3
            length = ((command & 0x1C) >> 2) + 3
            distance = ((command & 0x60) << 3) + a + 1
        if cursor + literals > len(data) or len(result) + literals + length > expected:
            raise PackageError("RefPack command exceeds input/output size")
        result.extend(data[cursor:cursor + literals])
        cursor += literals
        if command >= 0xFC:
            if len(result) != expected:
                raise PackageError("Unexpected RefPack output size")
            return bytes(result)
        if length and distance > len(result):
            raise PackageError("Invalid RefPack back-reference")
        for _ in range(length):
            result.append(result[-distance])
    raise PackageError("Missing RefPack end command")


def write_package(path, resources):
    path = Path(path)
    data = bytearray(HEADER)
    index = bytearray()
    for key, payload in sorted(resources.items()):
        index += ROW.pack(*key, len(data), len(payload))
        data += payload
    struct.pack_into("<4s2I", data, 0, b"DBPF", 1, 0)
    struct.pack_into("<4I", data, 32, 7, len(resources), len(data), len(index))
    path.write_bytes(data + index)
    with open_package(path) as package:
        if set(package.entries) != set(resources):
            raise PackageError("Generated DBPF has wrong resource keys")
        for key, payload in resources.items():
            if package.read(key) != payload:
                raise PackageError(f"Generated DBPF readback failed at {key}")
