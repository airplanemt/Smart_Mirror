"""Rotating news headlines for the Smart Mirror."""

import queue
import random
import threading
import time
import tkinter as tk
import webbrowser

import requests

FEED_URLS = [
    "https://rss.app/feeds/v1.1/jbMS2Bof2JITJhtV.json",
    "https://rss.app/feeds/v1.1/OodYYkk7GU50A1xH.json",
]

# Tkinter measures time in milliseconds (1000 = 1 second).
ROTATE_MS = 10 * 1000          # show the next headline
REFRESH_MS = 30 * 60 * 1000    # download again after a success
RETRY_MS = 60 * 1000           # download again after a failure
CHECK_MS = 200                 # look for a finished download

TIMEOUT_SECONDS = 10
MAX_ATTEMPTS = 3


def download_feed(url):
    """Return one feed as a dictionary, or None if every attempt fails."""
    attempt = 1
    while attempt <= MAX_ATTEMPTS:
        try:
            response = requests.get(url, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()  # treat errors such as 404 as failures
            return response.json()
        except (requests.exceptions.RequestException, ValueError) as error:
            print(f"News download failed (attempt {attempt} of {MAX_ATTEMPTS}): {error}")
            attempt += 1
            time.sleep(2)
    return None


def get_feed_headlines(feed):
    """Return (title, link) tuples from one feed, skipping bad entries."""
    headlines = []
    if not isinstance(feed, dict) or not isinstance(feed.get("items"), list):
        return headlines

    for item in feed["items"]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        link = str(item.get("url") or "")
        if title and link.startswith(("http://", "https://")):
            headlines.append((title.upper(), link))

    return headlines


def get_all_headlines(urls):
    """Download every feed and combine the headlines into one list."""
    headlines = []
    for url in urls:
        headlines.extend(get_feed_headlines(download_feed(url)))
    return headlines


class NewsHeadline:
    def __init__(self, parent):
        self.headlines = []
        self.index = 0
        # The background thread puts its result here for the main thread.
        self.results = queue.Queue()

        self.frame = tk.Frame(parent, bg="black")
        self.label = tk.Label(
            self.frame,
            text="Loading news...",
            font=("Arial", 20),
            bg="black",
            fg="white",
            wraplength=1000,
        )
        self.label.pack()
        self.label.bind("<Button-1>", self.open_story)

        self.start_download()
        self.frame.after(ROTATE_MS, self.rotate)

    def start_download(self):
        """Download in the background so the clock keeps running."""
        worker = threading.Thread(target=self.download_worker, daemon=True)
        worker.start()
        self.frame.after(CHECK_MS, self.check_download)

    def download_worker(self):
        # Runs in the background thread, so it must not touch any widgets.
        self.results.put(get_all_headlines(FEED_URLS))

    def check_download(self):
        try:
            new_headlines = self.results.get_nowait()
        except queue.Empty:
            self.frame.after(CHECK_MS, self.check_download)
            return

        if new_headlines:
            random.shuffle(new_headlines)
            self.headlines = new_headlines
            self.index = 0
            self.show_headline()
            delay = REFRESH_MS
        else:
            # Keep the old headlines on screen if there are any.
            if not self.headlines:
                self.label.config(text="News unavailable. Trying again in 1 minute.")
            delay = RETRY_MS

        # Only one download is ever scheduled, so they cannot overlap.
        self.frame.after(delay, self.start_download)

    def show_headline(self):
        title = self.headlines[self.index][0]
        self.label.config(text=f"BREAKING NEWS: {title}")

    def next_headline(self):
        if self.headlines:
            # % wraps the position back to 0 after the last headline.
            self.index = (self.index + 1) % len(self.headlines)
            self.show_headline()

    def rotate(self):
        self.next_headline()
        self.frame.after(ROTATE_MS, self.rotate)

    def open_story(self, event=None):
        if self.headlines:
            # Leave fullscreen so the browser is not hidden behind the mirror.
            self.frame.winfo_toplevel().attributes("-fullscreen", False)
            webbrowser.open_new(self.headlines[self.index][1])
