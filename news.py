import json
import requests
from tkinter import *
from tkinter import ttk
from random import randrange
import webbrowser

url_list = ["https://rss.app/feeds/v1.1/jbMS2Bof2JITJhtV.json", "https://rss.app/feeds/v1.1/OodYYkk7GU50A1xH.json"]

def get_feed_headlines(feed):

    headlines = []
    for item in feed["items"]:
            headlines.append((str(item['title']).upper(), item['url']))

    return headlines

def get_feeds(url_list):

    feeds = []
    for url in url_list:
        feed = json.loads(requests.get(url).text)
        feeds.append(feed)

    return feeds

def get_all_headlines(feed_list):

    headlines = []
    for feed in feed_list:
        for headline in get_feed_headlines(feed):
            headlines.append(headline)

    return headlines

class NewsHeadline:
    
    def __init__(self, parent):
        
        self.headline_text = StringVar()
        self.frame = ttk.Frame(parent)
        self.label = ttk.Label(self.frame, textvariable=self.headline_text, font=("Arial", 20), background="black", foreground="white", wraplength=1000)
        self.label.pack()
        self.label.bind("<Button-1>", lambda e: webbrowser.open_new(self.headlines[self.rand_index][1]))

        self.update_headline()

    def update_headline(self):

        self.headlines = get_all_headlines(get_feeds(url_list))
        self.rand_index = randrange(0, len(self.headlines))
        self.headline_text.set(f"BREAKING NEWS: {self.headlines[self.rand_index][0]}")

        self.frame.after(5000, self.update_headline)