"""Loading, checking and saving preferences, plus the Settings screen."""

import json
import os
import tkinter as tk

FOLDER = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FILE = os.path.join(FOLDER, "config.json")     # shared defaults (in Git)
USER_FILE = os.path.join(FOLDER, "config.local.json")  # your choices (not in Git)

# Preset locations: name -> (latitude, longitude)
LOCATIONS = {
    "Pleasantville, NY": (41.1329, -73.7926),
    "New York, NY": (40.7128, -74.0060),
    "Chicago, IL": (41.8781, -87.6298),
    "Los Angeles, CA": (34.0522, -118.2437),
    "Miami, FL": (25.7617, -80.1918),
    "London, UK": (51.5072, -0.1276),
}

DEFAULTS = {
    "location_name": "Pleasantville, NY",
    "latitude": 41.1329,
    "longitude": -73.7926,
    "units": "fahrenheit",
    "time_format": "12h",
}


def parse_coordinate(text, limit, name):
    """Turn text into a number between -limit and limit, or explain why not."""
    try:
        number = float(text)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number.")

    if not -limit <= number <= limit:
        raise ValueError(f"{name} must be between -{limit} and {limit}.")
    return number


def validate_config(data):
    """Return a complete, safe settings dictionary. Bad values use defaults."""
    config = dict(DEFAULTS)

    try:
        name = str(data["location_name"]).strip()
        latitude = parse_coordinate(data["latitude"], 90, "Latitude")
        longitude = parse_coordinate(data["longitude"], 180, "Longitude")
        if name:
            config["location_name"] = name
            config["latitude"] = latitude
            config["longitude"] = longitude
    except (KeyError, ValueError):
        print("Invalid location in settings. Using the default location.")

    if data.get("units") in ("fahrenheit", "celsius"):
        config["units"] = data["units"]
    if data.get("time_format") in ("12h", "24h"):
        config["time_format"] = data["time_format"]

    return config


def load_config():
    """Read the defaults, then let the user's saved choices replace them."""
    data = dict(DEFAULTS)

    for path in (DEFAULT_FILE, USER_FILE):
        if not os.path.exists(path):
            continue
        try:
            with open(path, "r", encoding="utf-8-sig") as file:
                saved = json.load(file)
        except (OSError, ValueError) as error:
            print(f"Could not read {path}: {error}")
            continue
        if isinstance(saved, dict):
            data.update(saved)

    return validate_config(data)


def save_config(config):
    """Write the user's choices. Return False if the file cannot be written."""
    try:
        with open(USER_FILE, "w", encoding="utf-8") as file:
            json.dump(config, file, indent=4)
    except OSError as error:
        print(f"Could not save settings: {error}")
        return False
    return True


class SettingsPanel:
    """Touch screen for changing location, units and clock style."""

    def __init__(self, parent, config, on_change):
        self.config = config        # the same dictionary the whole app uses
        self.on_change = on_change  # function to call after a change
        self.frame = tk.Frame(parent, bg="black")

        self.make_label("Location", 22).pack(pady=(20, 5))

        grid = tk.Frame(self.frame, bg="black")
        grid.pack()
        self.location_buttons = {}
        for number, name in enumerate(LOCATIONS):
            button = self.make_button(grid, name, lambda n=name: self.choose_location(n))
            # number // 3 is the row, number % 3 is the column.
            button.grid(row=number // 3, column=number % 3, padx=5, pady=5, sticky="ew")
            self.location_buttons[name] = button

        toggles = tk.Frame(self.frame, bg="black")
        toggles.pack(pady=15)
        self.units_button = self.make_button(toggles, "", self.toggle_units)
        self.units_button.pack(side="left", padx=10)
        self.time_button = self.make_button(toggles, "", self.toggle_time_format)
        self.time_button.pack(side="left", padx=10)

        self.make_label("Or enter another location", 16).pack(pady=(5, 5))
        custom = tk.Frame(self.frame, bg="black")
        custom.pack()
        self.entries = {}
        for column, field in enumerate(("Name", "Latitude", "Longitude")):
            tk.Label(custom, text=field, font=("Arial", 14), fg="white", bg="black").grid(row=0, column=column)
            entry = tk.Entry(custom, font=("Arial", 16), width=16)
            entry.grid(row=1, column=column, padx=5)
            self.entries[field] = entry
        self.make_button(custom, "Use this location", self.use_custom_location).grid(row=1, column=3, padx=5)

        self.message = self.make_label("", 16)
        self.message.pack(pady=10)

        self.update_buttons()

    def make_label(self, text, size):
        return tk.Label(self.frame, text=text, font=("Arial", size), fg="white", bg="black")

    def make_button(self, parent, text, command):
        return tk.Button(parent, text=text, command=command, font=("Arial", 16),
                         bg="#222222", fg="white", padx=15, pady=8)

    def update_buttons(self):
        """Show which choices are active."""
        for name, button in self.location_buttons.items():
            selected = name == self.config["location_name"]
            button.config(bg="#1f5f99" if selected else "#222222")
        self.units_button.config(text=f"Units: {self.config['units'].title()}")
        self.time_button.config(text=f"Clock: {self.config['time_format']}")

    def apply(self, changes):
        self.config.update(changes)
        if save_config(self.config):
            self.message.config(text=f"Saved. Location: {self.config['location_name']}")
        else:
            self.message.config(text="Changed for now, but it could not be saved.")
        self.update_buttons()
        self.on_change()

    def choose_location(self, name):
        latitude, longitude = LOCATIONS[name]  # unpack the tuple
        self.apply({"location_name": name, "latitude": latitude, "longitude": longitude})

    def use_custom_location(self):
        name = self.entries["Name"].get().strip()
        try:
            if not name:
                raise ValueError("Please type a name for the location.")
            latitude = parse_coordinate(self.entries["Latitude"].get(), 90, "Latitude")
            longitude = parse_coordinate(self.entries["Longitude"].get(), 180, "Longitude")
        except ValueError as error:
            self.message.config(text=str(error))
            return
        self.apply({"location_name": name[:40], "latitude": latitude, "longitude": longitude})

    def toggle_units(self):
        units = "celsius" if self.config["units"] == "fahrenheit" else "fahrenheit"
        self.apply({"units": units})

    def toggle_time_format(self):
        time_format = "24h" if self.config["time_format"] == "12h" else "12h"
        self.apply({"time_format": time_format})
