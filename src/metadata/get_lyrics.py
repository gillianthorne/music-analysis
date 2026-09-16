import json
import os
import sys
import lyricsgenius
from dotenv import load_dotenv
import rapidfuzz
from bs4 import BeautifulSoup
import requests

load_dotenv(".env")
TOKEN = os.getenv("GENIUS_ACCESS_TOKEN")

# CHANGE BEFORE USE
tracklist_path = "data/tracklists/taylor_swift/reputation.json"
# tv = (taylor's version) - this is a flag specifically for taylor swift albums
tv = False
primary_artist = "Taylor Swift"


# --- PART ONE: GET THE TRACK URLS ---
# import tracklist
with open(tracklist_path, "r") as f:
    tracklist = json.load(f)

genius = lyricsgenius.Genius(TOKEN)

# this literally just normalizes the title
def normalize(song_title):
    return song_title.lower().replace("’", "'")

# returns an array of objects representing songs returned by genius
def search_genius(song_title):
    response = genius.search_songs(song_title)

    candidates = []

    for hit in response["hits"]:
        result = hit["result"]
        candidates.append({
            "title": normalize(result["title"]),
            "primary_artist_names": result["primary_artist_names"],
            "id": result["id"],
            "url": result["url"]
        })
    return candidates

# filters the candidates array on pre-set criteria to auto-exclude
def filter_candidates(candidates, primary_artist, tv):
    filtered = []
    for candidate in candidates:
        artist_ok = (primary_artist in candidate["primary_artist_names"])
        not_genius = ("genius" not in candidate["primary_artist_names"])
        has_tv = ("taylor's version" in candidate["title"])
        tv_ok = (has_tv == tv)

        if artist_ok and not_genius and tv_ok:
            filtered.append(candidate)

    return filtered

def score_candidates(filtered, normalized_title):
    max_score = 0
    top_scorers = []

    for candidate in filtered:
        score = rapidfuzz.fuzz.partial_ratio(normalized_title, candidate["title"])
        candidate["score"] = score

        if score > max_score:
            max_score = score
            top_scorers = [candidate]
        elif score == max_score:
            top_scorers.append(candidate)

    return top_scorers, max_score
    
def break_tie(top_scorers, normalized_title):
    max_score = 0
    top_scorer = None

    for candadite in top_scorers:
        score = rapidfuzz.fuzz.ratio(normalized_title, candadite["title"])
        if score > max_score:
            max_score = score
            top_scorer = candadite
            # if it's a second round tie, the first candadite just keeps the spot

    top_scorer["score"] = max_score
    top_scorer["score_type"] = "ratio"
    return top_scorer

def match_song(song_title, primary_artist, tv):
    normalized_title = normalize(song_title)
    candidates = search_genius(normalized_title)

    filtered = filter_candidates(candidates, primary_artist, tv)

    if len(filtered) == 0:
        print("No results were found that match your parameters. Please adjust your search and try again.")
        sys.exit()

    top_scorers, max_score = score_candidates(filtered, normalized_title)

    if len(top_scorers) > 1:
        winner = break_tie(top_scorers, normalized_title)
    else:
        winner = top_scorers[0]
        winner["score_type"] = "partial_ratio"

    return winner["url"]

if __name__ == "__main__":
    matches = {}
    for track in tracklist:
        url = match_song(track["title"], primary_artist, tv)
        matches[track["title"]] = url

    print(matches)
