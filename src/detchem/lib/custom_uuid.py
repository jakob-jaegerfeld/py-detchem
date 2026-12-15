import os

int_ = int

def uuid_int_to_str(int: int):
    hex = '%032x' % int
    return '%s-%s-%s-%s-%s' % (
        hex[:8], hex[8:12], hex[12:16], hex[16:20], hex[20:])

def uuid4() -> str:
    version = 4
    bytes = os.urandom(16)
    int = int_.from_bytes(bytes)  # big endian
    if int is not None:
        if not 0 <= int < 1 << 128:
            raise ValueError('int is out of range (need a 128-bit value)')
    # Set the variant to RFC 4122.
    int &= ~(0xc000 << 48)
    int |= 0x8000 << 48
    # Set the version number.
    int &= ~(0xf000 << 64)
    int |= version << 76
    return uuid_int_to_str(int)