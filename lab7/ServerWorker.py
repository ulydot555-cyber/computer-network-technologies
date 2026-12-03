from pathlib import Path
from random import randint
from socket import AF_INET, SOCK_DGRAM, socket
from threading import Event, Thread

from RtpPacket import RtpPacket
from VideoStream import VideoStream
from rtsp import read_message, send_message


class ServerWorker:
    def __init__(self, connection, address, media_folder):
        self.connection = connection
        self.address = address
        self.media_folder = media_folder
        self.state = "INIT"
        self.session = str(randint(100_000, 999_999))
        self.video = None
        self.sender = None
        self.stopped = Event()
        self.ssrc = randint(1, 0xFFFFFFFF)

    def run(self):
        try:
            with self.connection, self.connection.makefile("rb") as reader:
                while (message := read_message(reader)) is not None:
                    first_line, headers = message
                    command, filename, version = first_line.split(" ")
                    seq = headers["cseq"]
                    try:
                        if version != "RTSP/1.0":
                            raise ValueError("Invalid version")
                        self.handle(command, filename, headers, seq)
                    except FileNotFoundError:
                        self.reply(seq, "404 Not Found")
                    except (IndexError, KeyError, ValueError, OSError):
                        self.reply(seq, "500 Connection Error")
                    else:
                        if command == "TEARDOWN":
                            return
        except (KeyError, ValueError, OSError):
            return
        finally:
            self.stop_stream()
            if self.video is not None:
                self.video.close()

    def media_file(self, filename):
        path = self.media_folder / filename
        if filename != Path(filename).name or path.suffix.lower() != ".mjpeg" or not path.is_file():
            raise FileNotFoundError(filename)
        return path

    def handle(self, command, filename, headers, seq):
        if command == "DESCRIBE":
            self.media_file(filename)
            sdp = ("v=0\r\no=- 1 1 IN IP4 127.0.0.1\r\ns=Lab 7 MJPEG\r\n"
                   "c=IN IP4 127.0.0.1\r\nt=0 0\r\nm=video 0 RTP/AVP 26\r\n"
                   "a=rtpmap:26 JPEG/90000\r\na=framerate:20\r\n")
            send_message(self.connection, "RTSP/1.0 200 OK",
                         {"CSeq": seq, "Content-Type": "application/sdp"}, sdp.encode("ascii"))
            return
        if command == "SETUP" and self.state == "INIT":
            port = int(headers["transport"].split("client_port=", 1)[1])
            if not 1 <= port <= 65535:
                raise ValueError("Invalid RTP port")
            self.video = VideoStream(self.media_file(filename))
            self.rtp_port = port
            self.state = "READY"
            self.reply(seq)
            return
        if headers.get("session") != self.session or self.state == "INIT":
            raise ValueError("Unknown RTSP session")
        if command == "PLAY" and self.state == "READY":
            self.state = "PLAYING"
            self.reply(seq)
            self.stopped.clear()
            self.sender = Thread(target=self.send_rtp, daemon=True)
            self.sender.start()
        elif command == "PAUSE" and self.state == "PLAYING":
            self.stop_stream()
            self.state = "READY"
            self.reply(seq)
        elif command == "TEARDOWN":
            self.stop_stream()
            self.state = "INIT"
            self.reply(seq)
        else:
            raise ValueError("Invalid RTSP transition")

    def reply(self, seq, status="200 OK"):
        send_message(self.connection, f"RTSP/1.0 {status}", {"CSeq": seq, "Session": self.session})

    def stop_stream(self):
        self.stopped.set()
        if self.sender is not None:
            self.sender.join()
            self.sender = None

    def send_rtp(self):
        with socket(AF_INET, SOCK_DGRAM) as udp:
            while not self.stopped.wait(0.05):
                try:
                    frame = self.video.next_frame()
                    if not frame:
                        return
                    packet = RtpPacket()
                    packet.encode(2, 0, 0, 0, self.video.frame_number, 0, 26, self.ssrc, frame)
                    udp.sendto(packet.getPacket(), (self.address, self.rtp_port))
                except (OSError, ValueError):
                    return

