class VideoStream:
    def __init__(self, filename):
        self.file = open(filename, "rb")
        self.frame_number = 0

    def next_frame(self):
        prefix = self.file.read(5)
        if not prefix:
            return b""
        frame = self.file.read(int(prefix))
        if len(frame) != int(prefix):
            raise ValueError("Incomplete JPEG frame")
        self.frame_number += 1
        return frame

    def close(self):
        self.file.close()

