"""Smart Mirror: clock, weather, forecast, news and settings."""

import tkinter as tk

from clock import Clock
from news import NewsHeadline
from settings import SettingsPanel, load_config
from weather import WeatherPanel


class SmartMirror:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Smart Mirror")
        self.root.configure(bg="black")
        self.root.attributes("-fullscreen", True)

        self.root.bind("<Escape>", self.close)
        self.root.bind("<F11>", self.toggle_fullscreen)

        self.config = load_config()

        # The button bar is packed first so it always stays on screen.
        navigation = tk.Frame(self.root, bg="black")
        navigation.pack(side="bottom", pady=20)

        # The three pages sit on top of each other; show_page raises one.
        container = tk.Frame(self.root, bg="black")
        container.pack(fill="both", expand=True)
        self.pages = {}
        for name in ("home", "forecast", "settings"):
            page = tk.Frame(container, bg="black")
            page.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.pages[name] = page

        home = self.pages["home"]
        top = tk.Frame(home, bg="black")
        top.pack(side="top", fill="x", padx=40, pady=40)

        self.clock = Clock(top, self.config)
        self.clock.frame.pack(side="left", anchor="n")

        self.weather = WeatherPanel(top, self.pages["forecast"], self.config)
        self.weather.frame.pack(side="right", anchor="n")
        self.weather.forecast_frame.pack(fill="both", expand=True)

        self.news = NewsHeadline(home)
        self.news.frame.pack(side="bottom", pady=10)

        self.settings = SettingsPanel(self.pages["settings"], self.config,
                                      self.weather.settings_changed)
        self.settings.frame.pack(fill="both", expand=True)

        buttons = (
            ("Home", lambda: self.show_page("home")),
            ("Forecast", lambda: self.show_page("forecast")),
            ("Next story", self.show_next_story),
            ("Settings", lambda: self.show_page("settings")),
            ("Exit", self.close),
        )
        for text, command in buttons:
            button = tk.Button(navigation, text=text, command=command,
                               font=("Arial", 18), bg="#222222", fg="white",
                               padx=20, pady=10)
            button.pack(side="left", padx=8)

        self.show_page("home")

    def show_page(self, name):
        self.pages[name].tkraise()

    def show_next_story(self):
        self.show_page("home")
        self.news.next_headline()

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
