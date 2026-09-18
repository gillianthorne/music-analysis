import json
import sys
from lrclib import LrcLibAPI
from dotenv import load_dotenv
import os
import requests
import pyinputplus as pyip

import sqlite3
from src.db.write_to_db import get_or_create_album, get_or_create_artist, get_or_create_track, get_or_write_lyrics
from src.utils import sanitize_filename, to_seconds

load_dotenv(".env")
KEY = os.getenv("DISCOG_KEY")
SECRET = os.getenv("DISCOG_SECRET")
api = LrcLibAPI(user_agent="music-analysis")

# change this before you select an album, this is just a placeholder for the path to write the tracklist to
def ask_for_artist():
    artist = input("What artist are you looking for? ")
    return artist

# step 1: get the album id
def ask_for_album():
    album = input("What album are you looking for? ")
    return album

def get_album_choices(album):
    url = f"https://api.discogs.com/database/search?query={album}&type=release&format=cd&key={KEY}&secret={SECRET}&per_page=10"
    result = requests.get(url)
    data = result.json()

    # if nothing is found, we end early.
    if len(data) == 0:
        print("No matches found.")
        sys.exit()

    records = {}

    for record in data["results"][0:10]:
        title = record["title"]
        year = record.get("year", "Unknown Year")
        country = record.get("country", "Unknown Country")
        catno = record.get("catno", "Unknown CatNo")
        records[f"{title} ({year}, {country}) - CATNO {catno}"] = record["id"]

    return records

def choose_record(records):
    record_list = list(records.keys())
    record_list.append("None of these.")

    # prompt the user to select the 
    selected_record = pyip.inputMenu(choices=record_list, prompt="Which album would you like to select? Use number input. \n", numbered=True)

    if selected_record == "None of these.":
        print("No records selected. Try again with a different query.")
        sys.exit()

    title = selected_record.split(" - ")[0]
    artist = selected_record.split(" - ")[1].split("(")[0].strip()
    return [records[selected_record], title, artist]  # return the release id and the title of the selected record


# step 2: get the track listings

def get_tracklist(release_id):
    url = f"https://api.discogs.com/releases/{release_id}"
    result = requests.get(url)
    data = result.json()
    # something goes wrong, throw a warning, quit
    if len(data) == 0:
        print("Something went wrong, no data for that record exists.")
        sys.exit()

    return data["tracklist"]

def transform_tracklist(tracklist):
    # transform the tracklist into a list of dicts with the position, title, and duration
    transformed_tracklist = []
    for track in tracklist:
        transformed_tracklist.append({
            "position": track["position"],
            "title": track["title"],
            "duration": track["duration"]
        })
    return transformed_tracklist
    
def write_tracklist_to_file(tracklist, artist, album):
    # format the artist and album names to match the tracklist path so the only two variables that need to be changed are the artist and album names
    artist_formatted = artist.lower().replace(" ", "_")
    album_formatted = album.lower().replace(" ", "_")
    tracklist_path = f"data/tracklists/{artist_formatted}/{album_formatted}.json"

    # make sure the directory exists
    os.makedirs(os.path.dirname(tracklist_path), exist_ok=True)

    # write the tracklist to a file
    with open(tracklist_path, "w") as f:
        json.dump(tracklist, f)

# step 3: get the lyrics for each track in the tracklist
def check_paths(artist, album):
    # format the artist and album names to match the tracklist path so the only two variables that need to be changed are the artist and album names
    artist_formatted = artist.lower().replace(" ", "_")
    album_formatted = album.lower().replace(" ", "_")
    tracklist_path = f"data/tracklists/{artist_formatted}/{album_formatted}.json"
    lyrics_path = f"data/lyrics/{artist_formatted}/{album_formatted}"

    if os.path.exists(tracklist_path):
        print(f"Tracklist path exists: {tracklist_path}")
    else:
        os.makedirs(os.path.dirname(tracklist_path), exist_ok=True)

    if os.path.exists(lyrics_path):
        print(f"Lyrics path exists: {lyrics_path}")
    else:
        os.makedirs(lyrics_path, exist_ok=True)

def get_lyrics(track_name, artist, album, duration):
    try:
        song = api.get_lyrics(
            track_name=track_name,
            artist_name=artist,
            album_name=album,
            duration=to_seconds(duration)
        )
        return song.plain_lyrics
    except Exception as e:
        print(f"Error getting lyrics for {track_name}: {e}")
        with open("logs/lyrics.log", "a+") as f:
            f.write(f"Error writing {track["title"]}: {e}\n")
        return None

def write_lyrics_to_file(lyrics, position, track_name, artist, album):
    # format the artist and album names to match the tracklist path so the only two variables that need to be changed are the artist and album names
    artist_formatted = artist.lower().replace(" ", "_")
    album_formatted = album.lower().replace(" ", "_")
    lyrics_path = f"data/lyrics/{artist_formatted}/{album_formatted}"

    # write the lyrics to a file
    filename = f"{int(position):02d} - {sanitize_filename(track_name)}.txt"
    with open(f"{lyrics_path}/{filename}", "w") as f:
        f.write(lyrics)

if __name__ == "__main__":
    # step 1
    artist = ask_for_artist()
    album = ask_for_album()
    check_paths(artist, album)
    records = get_album_choices(album)

    # overwriting album and artist with standardized forms removes typo and capitalization issues
    release_id, artist, album = choose_record(records)
    # step 2
    tracklist = get_tracklist(release_id)
    transformed_tracklist = transform_tracklist(tracklist)
    write_tracklist_to_file(transformed_tracklist, artist, album)
    # step 3
    
    # write to database
    conn = sqlite3.connect("data/music_analysis.db")
    try:
        artist_id = get_or_create_artist(conn, artist)
        album_id = get_or_create_album(conn, album, artist_id)
        for track in transformed_tracklist:
            # skip any song where the title is "Bonus Tracks"
            if track["title"] == "Bonus Tracks":
                continue
            track_id = get_or_create_track(conn, track, album_id, artist_id)
            lyrics = get_lyrics(track["title"], artist, album, track["duration"])
            if lyrics:
                write_lyrics_to_file(lyrics, track["position"], track["title"], artist, album)
                get_or_write_lyrics(conn, track_id, lyrics)
    except sqlite3.Error as e:
        print(f"An error occurred while writing to the database: {e}")
    finally:   
        conn.close()