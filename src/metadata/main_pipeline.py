import json
import sys
from lrclib import LrcLibAPI
from dotenv import load_dotenv
import os
import requests
import pyinputplus as pyip
import argparse
import sqlite3
from src.audio.classify_audio import classify_album
from src.db.write_to_db import get_or_create_album, get_or_create_artist, get_or_create_track, get_or_write_lyrics, set_lyric_status, write_file_path, write_or_update_track_metrics
from src.metadata.get_track_metadata import extract_track_metrics
from src.utils import from_seconds, sanitize_filename, to_seconds
from pymediainfo import MediaInfo
from src.metadata.lyric_cleaning import clean_lyrics
from src.nlp.sentiment import sentiment_analysis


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
            f.write(f"Error writing {track_name}: {e}\n")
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

def parse_args():
    parser = argparse.ArgumentParser(description="Get tracklist and lyrics for an album.")
    parser.add_argument("--artist", required=False, help="The artist of the album.")
    parser.add_argument("--album", required=False, help="The name of the album.")
    parser.add_argument("--folder", required=False, help="The folder where the ripped album is stored.")
    args = parser.parse_args()
    if args.folder and (not args.artist or not args.album):
        parser.error("If --folder is provided, --artist and --album must also be provided.")
    if (args.artist or args.album) and not args.folder:
        print("--artist or --album provided without folder will be ignored.", file=sys.stderr)
    return parser.parse_args()

def get_tracklist_from_folder(folder):
    tracklist = []

    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith(".flac"):
                file_path = os.path.join(root, file)
                mediainfo = MediaInfo.parse(file_path)
                metadata = mediainfo.tracks[0].to_data()
                tracklist.append({
                    "position": metadata["track_name_position"],
                    "title": metadata["title"],
                    # duration is in the format of "00:00:00.000", we want to get the mm:ss part and remove the milliseconds
                    "duration": metadata["other_duration"][-1][3:8],
                    "file_path": file_path.replace("/home/gillian/coding-projects/music-analysis/", "")  # remove the absolute path to make it relative to the project root
                })
    return sorted(tracklist, key=lambda x: x["position"])  # sort by track

def main():
    args = parse_args()
    artist = args.artist
    album = args.album
    folder = args.folder

    if folder:
        tracklist = get_tracklist_from_folder(folder)
        print("Tracklist extracted from folder")
        check_paths(artist, album)
    else:
        if not artist:
            artist = ask_for_artist()
        if not album:
            album = ask_for_album()

        records = get_album_choices(album)
        # overwriting album and artist with standardized forms removes typo and capitalization issues
        release_id, artist, album = choose_record(records)

        check_paths(artist, album)

        # step 2
        tracklist = get_tracklist(release_id)
        tracklist = transform_tracklist(tracklist)

    # we're combining both conditions here, so we can write the tracklist to a file and to the database
    # write_tracklist_to_file(tracklist, artist, album)

    # write to database
    conn = sqlite3.connect("data/music_analysis.db")
    try:
        artist_id = get_or_create_artist(conn, artist.replace("_", " "))
        print(f"Artist ID: {artist_id}")
        album_id = get_or_create_album(conn, album.replace("_", " "), artist_id)
        print(f"Album ID: {album_id}")
        for track in tracklist:
            # skip any song where the title is "Bonus Tracks" - this is more of a problem with the discogs API which isn't really used anymore but I keep it anyways
            if track["title"] == "Bonus Tracks":
                continue
            track_id = get_or_create_track(conn, track, album_id)
            print(f"Track ID: {track_id}")
            # basically "if this is writing out of a folder that has actual songs"
            if folder:
                write_file_path(conn, track_id, track["file_path"])
                print(f"File path written to database for track: {track['title']}")
                # basically this is making sure that something like a corrupted file doesn't break the whole process, and if it does, it will just skip that track and continue with the rest of the album
                try:
                    metrics = extract_track_metrics(track["file_path"])
                    write_or_update_track_metrics(conn, track_id, metrics)
                except Exception as e:
                    print(f"An error occurred while extracting and writing track metrics for {track['title']}: {e}")
            else:
                print(f"File path not found for track {track['title']}. File path and track metadata will need to be handled separately.")
            lyrics = get_lyrics(track["title"], artist, album, track["duration"])
            if lyrics:
                # write_lyrics_to_file(lyrics, track["position"], track["title"], artist, album)
                lyric = get_or_write_lyrics(conn, track_id, lyrics, clean_lyrics(lyrics))
                print(f"Lyrics written to database for track: {track['title']}")
                if lyric:
                    set_lyric_status(conn, track_id, "found")
                else:
                    set_lyric_status(conn, track_id, "not found")
        # sentiment analysis for the album
        print(f"Performing sentiment analysis for album ID {album_id}...")
        try:
            sentiment_analysis(album_id)
        except Exception as e:
            print(f"An error occurred while performing sentiment analysis for the album. It will have to be handled separately. Error: {e}")

        try:
            classify_album(folder)
        except Exception as e:
            print(f"An error occurred while classifying the album. It will have to be handled separately. Error: {e}")
    except sqlite3.Error as e:
        print(f"An error occurred while writing to the database: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:   
        conn.close()

if __name__ == "__main__":
    main()
