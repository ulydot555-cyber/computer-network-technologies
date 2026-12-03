def read_message(reader):
    """Read one RTSP header block from a TCP byte stream."""
    line = reader.readline(4096)
    if not line:
        return None
    headers = {}
    for _ in range(16):
        header = reader.readline(4096)
        if header in (b"", b"\r\n", b"\n"):
            return line.decode("ascii").strip(), headers
        name, value = header.decode("ascii").split(":", 1)
        headers[name.lower()] = value.strip()
    raise ValueError("Too many RTSP headers")


def send_message(connection, first_line, headers, body=b""):
    if body:
        headers = {**headers, "Content-Length": len(body)}
    lines = [first_line, *(f"{name}: {value}" for name, value in headers.items()), "", ""]
    connection.sendall("\r\n".join(lines).encode("ascii") + body)

