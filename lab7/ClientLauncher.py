import argparse
from io import BytesIO
import tkinter as tk
from tkinter import messagebox

from PIL import Image, ImageTk

from Client import Client


def show_player(client, auto_setup=False):
    root = tk.Tk()
    root.title("RTSP / RTP")
    hint = "Нажмите Play" if auto_setup else "Нажмите Setup, затем Play"
    video = tk.Label(root, text=hint, width=50, height=18)
    video.grid(row=0, column=0, columnspan=4, padx=8, pady=8)
    status = tk.Label(root, text=client.state)
    status.grid(row=2, column=0, columnspan=4, pady=5)

    def act(action):
        try:
            action()
        except OSError as error:
            messagebox.showerror("RTSP", str(error))
        status.config(text=client.state)

    def close():
        root.after_cancel(refresh)
        act(client.close)
        root.destroy()

    def play():
        if auto_setup and client.state == "INIT":
            client.setup()
        client.play()

    def stop():
        client.close()
        client.sequence = 0
        video.config(image="", text=hint, width=50, height=18)
        video.image = None

    buttons = [("Play", play), ("Pause", client.pause)]
    buttons = buttons + [("Stop", stop)] if auto_setup else [("Setup", client.setup), *buttons, ("Teardown", close)]
    for column, (name, action) in enumerate(buttons):
        callback = close if action is close else lambda action=action: act(action)
        tk.Button(root, text=name, width=12, command=callback).grid(row=1, column=column)
    root.protocol("WM_DELETE_WINDOW", close)

    def update():
        nonlocal refresh
        if client.state == "PLAYING":
            try:
                packet = client.receive(timeout=0)
                with Image.open(BytesIO(packet.getPayload())) as frame:
                    photo = ImageTk.PhotoImage(frame)
                video.config(image=photo, text="", width=photo.width(), height=photo.height())
                video.image = photo
                status.config(text=f"PLAYING  |  RTP {packet.seqNum()}")
            except (OSError, ValueError):
                pass
        refresh = root.after(20, update)

    refresh = root.after(20, update)
    root.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Просмотр учебного MJPEG-потока")
    parser.add_argument("server")
    parser.add_argument("server_port", type=int)
    parser.add_argument("rtp_port", type=int)
    parser.add_argument("filename")
    parser.add_argument("--auto-setup", action="store_true", help="Play, Pause и Stop")
    parser.add_argument("--describe", action="store_true", help="Запросить описание потока")
    arguments = parser.parse_args()
    client = Client(arguments.server, arguments.server_port, arguments.rtp_port, arguments.filename)
    if arguments.describe:
        try:
            print(client.describe(), end="")
        finally:
            client.close()
    else:
        show_player(client, arguments.auto_setup)

