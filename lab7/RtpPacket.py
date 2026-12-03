from struct import pack, unpack_from
from time import monotonic

HEADER_SIZE = 12


class RtpPacket:
    def encode(self, version, padding, extension, cc, seqnum, marker, pt, ssrc, payload):
        # The exercise uses the fixed header and one JPEG frame per datagram.
        first = (version << 6) | (padding << 5) | (extension << 4) | cc
        second = (marker << 7) | pt
        timestamp = int(monotonic() * 90_000) & 0xFFFFFFFF
        self.header = pack("!BBHII", first, second, seqnum & 0xFFFF, timestamp, ssrc)
        self.payload = payload

    def decode(self, data):
        if len(data) < HEADER_SIZE or data[0] != 0x80:
            raise ValueError("Expected a fixed RTP version 2 header")
        self.header = data[:HEADER_SIZE]
        self.payload = data[HEADER_SIZE:]

    def version(self):
        return self.header[0] >> 6

    def seqNum(self):
        return unpack_from("!H", self.header, 2)[0]

    def timestamp(self):
        return unpack_from("!I", self.header, 4)[0]

    def payloadType(self):
        return self.header[1] & 0x7F

    def getPayload(self):
        return self.payload

    def getPacket(self):
        return self.header + self.payload

