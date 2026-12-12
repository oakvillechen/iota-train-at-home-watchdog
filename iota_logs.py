import io
from typing import BinaryIO, List


def read_tail(stream: BinaryIO, limit: int) -> List[str]:
    """Read the last lines, leaving the stream at the snapshot's end."""
    if limit <= 0:
        raise ValueError("limit must be positive")
    end = stream.seek(0, io.SEEK_END)
    pos = end
    blocks = []
    newlines = 0
    # One extra delimiter keeps a partial first line out of the result.
    while pos and newlines <= limit:
        size = min(pos, 32768)
        pos -= size
        stream.seek(pos)
        block = stream.read(size)
        if len(block) != size:
            raise OSError("Log truncated while reading")
        blocks.append(block)
        newlines += block.count(b"\n")
    stream.seek(end)
    text = b"".join(reversed(blocks)).decode("utf-8", errors="ignore")
    return io.StringIO(text, newline=None).readlines()[-limit:]
