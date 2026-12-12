import tkinter as tk
from clock import Clock
from news import NewsHeadline


class SmartMirror:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Smart Mirror")
        self.root.configure(bg="black")
        self.root.attributes("-fullscreen", True)

        self.root.bind("<Escape>", self.close)
        self.root.bind("<F11>", self.toggle_fullscreen)

        self.clock = Clock(self.root)
        self.clock.frame.pack(
            anchor="nw",
            padx=40,
            pady=40
        )

        self.headline = NewsHeadline(self.root)
        self.headline.frame.pack(
            anchor="s",
            expand=True,
        )

        self.exit_button = tk.Button(
            self.root,
            text="Exit",
            font=("Arial", 16),
            bg="#222222",
            fg="white",
            command=self.root.destroy
        )

        self.exit_button.pack(
            side="bottom",
            pady=20
        )

    def close(self, event=None):
        self.root.destroy()

    def toggle_fullscreen(self, event=None):
        fullscreen = self.root.attributes("-fullscreen")
        self.root.attributes("-fullscreen", not fullscreen)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    mirror = SmartMirror()
    mirror.run()
