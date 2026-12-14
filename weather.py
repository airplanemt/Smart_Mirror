"""Current weather and 7-day forecast from the free Open-Meteo API.

The request is based on the team's first script, weekly_forecast.py.
"""

import queue
import threading
import time
import tkinter as tk
from datetime import datetime

import requests

URL = "https://api.open-meteo.com/v1/forecast"

REFRESH_MS = 15 * 60 * 1000  # update again after a success
RETRY_MS = 60 * 1000         # update again after a failure
CHECK_MS = 200               # look for a finished download

TIMEOUT_SECONDS = 10
MAX_ATTEMPTS = 3

# Open-Meteo describes the sky with a number (a WMO weather code).
WEATHER_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Freezing fog",
    51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
    56: "Freezing drizzle", 57: "Freezing drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain",
    66: "Freezing rain", 67: "Freezing rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Light showers", 81: "Showers", 82: "Heavy showers",
    85: "Snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with hail",
}


def describe(code):
    return WEATHER_CODES.get(code, "Unknown")


def parse_weather(data):
    """Pick the values we need out of the JSON dictionary."""
    current = data["current"]
    daily = data["daily"]

    days = []
    rows = zip(daily["time"], daily["weather_code"],
               daily["temperature_2m_max"], daily["temperature_2m_min"])
    for date_text, code, high, low in rows:
        date = datetime.strptime(date_text, "%Y-%m-%d")
        days.append({
            "name": date.strftime("%a %b %d"),
            "condition": describe(code),
            "high": round(high),
            "low": round(low),
        })

    if not days:
        raise ValueError("The forecast is empty.")

    return {
        "temperature": round(current["temperature_2m"]),
        "condition": describe(current["weather_code"]),
        "days": days,
    }


def averages(days):
    """Return the average high and average low for the week."""
    total_high = 0
    total_low = 0
    for day in days:
        total_high += day["high"]
        total_low += day["low"]
    return total_high / len(days), total_low / len(days)


def fetch_weather(config):
    """Return weather for the chosen location, or None if it cannot be loaded."""
    params = {
        "latitude": config["latitude"],
        "longitude": config["longitude"],
        "current": "temperature_2m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min",
        "temperature_unit": config["units"],
        "timezone": "auto",
        "forecast_days": 7,
    }

    attempt = 1
    while attempt <= MAX_ATTEMPTS:
        try:
            response = requests.get(URL, params=params, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            return parse_weather(response.json())
        except (requests.exceptions.RequestException, ValueError, KeyError, TypeError) as error:
            print(f"Weather download failed (attempt {attempt} of {MAX_ATTEMPTS}): {error}")
            attempt += 1
            time.sleep(2)
    return None


class WeatherPanel:
    """Shows current weather on the home page and a table on the forecast page."""

    def __init__(self, home_parent, forecast_parent, config):
        self.config = config
        self.results = queue.Queue()
        self.downloading = False
        self.refresh_again = False
        self.next_refresh = None
        self.updated_at = None  # None means we have no data to show yet

        # Home page: current weather
        self.frame = tk.Frame(home_parent, bg="black")
        self.location_label = self.make_label(self.frame, 22)
        self.temperature_label = self.make_label(self.frame, 56)
        self.condition_label = self.make_label(self.frame, 22)
        self.status_label = self.make_label(self.frame, 12)
        for label in (self.location_label, self.temperature_label,
                      self.condition_label, self.status_label):
            label.pack(anchor="e")

        # Forecast page: title, one row per day, weekly average
        self.forecast_frame = tk.Frame(forecast_parent, bg="black")
        self.forecast_title = self.make_label(self.forecast_frame, 26)
        self.forecast_title.pack(pady=15)
        table = tk.Frame(self.forecast_frame, bg="black")
        table.pack()
        self.rows = []
        for row in range(7):
            cells = []
            for column in range(4):
                cell = self.make_label(table, 18)
                cell.grid(row=row, column=column, padx=20, pady=3, sticky="w")
                cells.append(cell)
            self.rows.append(cells)
        self.average_label = self.make_label(self.forecast_frame, 16)
        self.average_label.pack(pady=15)

        self.clear()
        self.refresh()

    def make_label(self, parent, size):
        return tk.Label(parent, font=("Arial", size), fg="white", bg="black")

    def clear(self):
        """Remove old numbers, for example after the location changes."""
        self.updated_at = None
        self.location_label.config(text=self.config["location_name"])
        self.temperature_label.config(text="--")
        self.condition_label.config(text="Loading weather...")
        self.status_label.config(text="")
        self.forecast_title.config(text=f"7-day forecast: {self.config['location_name']}")
        for cells in self.rows:
            for cell in cells:
                cell.config(text="")
        self.average_label.config(text="Loading weather...")

    def settings_changed(self):
        self.clear()
        self.refresh()

    def refresh(self):
        """Start a download in the background, unless one is already running."""
        if self.next_refresh is not None:
            self.frame.after_cancel(self.next_refresh)
            self.next_refresh = None

        if self.downloading:
            self.refresh_again = True  # settings changed during a download
            return

        self.downloading = True
        settings_copy = dict(self.config)  # the thread gets its own copy
        worker = threading.Thread(target=self.download_worker,
                                  args=(settings_copy,), daemon=True)
        worker.start()
        self.frame.after(CHECK_MS, self.check_download)

    def download_worker(self, settings_copy):
        # Runs in the background thread, so it must not touch any widgets.
        self.results.put(fetch_weather(settings_copy))

    def check_download(self):
        try:
            data = self.results.get_nowait()
        except queue.Empty:
            self.frame.after(CHECK_MS, self.check_download)
            return

        self.downloading = False
        if self.refresh_again:
            # This result is for the old settings, so throw it away.
            self.refresh_again = False
            self.refresh()
            return

        if data is None:
            self.show_error()
            delay = RETRY_MS
        else:
            self.show_weather(data)
            delay = REFRESH_MS
        self.next_refresh = self.frame.after(delay, self.refresh)

    def show_weather(self, data):
        symbol = "°F" if self.config["units"] == "fahrenheit" else "°C"
        clock_style = "%H:%M" if self.config["time_format"] == "24h" else "%I:%M %p"
        self.updated_at = datetime.now().strftime(clock_style)

        self.temperature_label.config(text=f"{data['temperature']}{symbol}")
        self.condition_label.config(text=data["condition"])
        self.status_label.config(text=f"Updated {self.updated_at}")

        for cells, day in zip(self.rows, data["days"]):
            values = (day["name"], day["condition"],
                      f"High {day['high']}{symbol}", f"Low {day['low']}{symbol}")
            for cell, value in zip(cells, values):
                cell.config(text=value)

        high, low = averages(data["days"])
        self.average_label.config(
            text=f"Weekly average: high {high:.1f}{symbol}, low {low:.1f}{symbol}")

    def show_error(self):
        if self.updated_at is None:
            self.condition_label.config(text="Weather unavailable")
            self.status_label.config(text="Trying again in 1 minute.")
            self.average_label.config(text="Weather unavailable. Trying again in 1 minute.")
        else:
            self.status_label.config(text=f"Offline. Showing weather from {self.updated_at}.")
