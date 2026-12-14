import tkinter as tk
from datetime import datetime


class Clock:
    def __init__(self, parent, config):
        self.config = config
        self.frame = tk.Frame(parent, bg="black")

        self.time_label = tk.Label(
            self.frame,
            font=("Arial", 64),
            fg="white",
            bg="black"
        )
        self.time_label.pack(anchor="w")

        self.date_label = tk.Label(
            self.frame,
            font=("Arial", 22),
            fg="lightgray",
            bg="black"
        )
        self.date_label.pack(anchor="w")

        self.update_clock()

    def update_clock(self):
        now = datetime.now()

        if self.config["time_format"] == "24h":
            current_time = now.strftime("%H:%M:%S")
        else:
            current_time = now.strftime("%I:%M:%S %p")
        current_date = now.strftime("%A, %B %d, %Y")

        self.time_label.config(text=current_time)
        self.date_label.config(text=current_date)

        self.frame.after(1000, self.update_clock)
