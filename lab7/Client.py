import socket
from pathlib import Path

from RtpPacket import RtpPacket
from rtsp import read_message, send_message


class Client:
    def __init__(self, server, server_port, rtp_port, filename):
        self.server = (server, server_port)
        self.connection = None
        self.reader = None
        self.filename = Path(filename).name
        self.port = rtp_port
        self.sequence = 0
        self.session = None
        self.udp = None
        self.state = "INIT"

    def request(self, method, headers):
        if self.connection is None:
            self.connection = socket.create_connection(self.server, timeout=3)
            self.reader = self.connection.makefile("rb")
        self.sequence += 1
        send_message(self.connection, f"{method} {self.filename} RTSP/1.0",
                     {"CSeq": self.sequence, **headers})
        response = read_message(self.reader)
        if response is None:
            raise OSError("Сервер закрыл RTSP-соединение")
        status, fields = response
        if fields.get("cseq") != str(self.sequence) or not status.startswith("RTSP/1.0 200 "):
            raise OSError(f"Некорректный ответ: {status}")
        session = fields.get("session")
        if method != "DESCRIBE" and (not session or (self.session and session != self.session)):
            raise OSError("Ответ содержит неверный идентификатор сеанса")
        body = self.reader.read(int(fields.get("content-length", 0)))
        return session, body

    def describe(self):
        _, body = self.request("DESCRIBE", {"Accept": "application/sdp"})
        return body.decode("ascii")

    def setup(self):
        if self.state != "INIT":
            return
        udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            udp.bind(("", self.port))
            udp.settimeout(0.5)
            self.session, _ = self.request("SETUP", {
                "Transport": f"RTP/UDP; client_port= {udp.getsockname()[1]}",
            })
        except OSError:
            udp.close()
            raise
        self.udp = udp
        self.state = "READY"

    def play(self):
        if self.state == "READY":
            self.request("PLAY", {"Session": self.session})
            self.state = "PLAYING"

    def pause(self):
        if self.state == "PLAYING":
            self.request("PAUSE", {"Session": self.session})
            self.state = "READY"
            self.udp.setblocking(False)
            try:
                while True:
                    self.udp.recv(65535)
            except BlockingIOError:
                pass
            finally:
                self.udp.settimeout(0.5)

    def receive(self, timeout=0.5):
        self.udp.settimeout(timeout)
        packet = RtpPacket()
        packet.decode(self.udp.recv(65535))
        return packet

    def close(self):
        try:
            if self.session is not None:
                self.request("TEARDOWN", {"Session": self.session})
        finally:
            self.session = None
            self.state = "INIT"
            if self.udp is not None:
                self.udp.close()
                self.udp = None
            if self.reader is not None:
                self.reader.close()
                self.reader = None
            if self.connection is not None:
                self.connection.close()
                self.connection = None

