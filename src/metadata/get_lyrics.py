import json
from lrclib import LrcLibAPI
from dotenv import load_dotenv
from src.utils import sanitize_filename, to_seconds
import os

load_dotenv(".env")

# CHANGE BEFORE USE
artist = "Taylor Swift"
album = "evermore"

# format the artist and album names to match the tracklist path so the only two variables that need to be changed are the artist and album names
artist_formatted = artist.lower().replace(" ", "_")
album_formatted = album.lower().replace(" ", "_")
tracklist_path = f"data/tracklists/{artist_formatted}/{album_formatted}.json"
output_path = f"data/lyrics/{artist_formatted}/{album_formatted}"

# tracklist path exists check
os.makedirs(tracklist_path, exist_ok=True)

# output path exists check
os.makedirs(output_path, exist_ok=True)

# log path exists check
os.makedirs("logs", exist_ok=True)

# import tracklist
with open(tracklist_path, "r") as f:
    tracklist = json.load(f)

# set up the api
api = LrcLibAPI(user_agent="music-analysis")

# for every track in the tracklist, get the lyrics and write them to a file
for track in tracklist:
    try:
        # get the lyrics
        song = api.get_lyrics(
            track_name=track["title"],
            artist_name=artist,
            album_name=album,
            duration=to_seconds(track["duration"])
        )

        # set up a standardized filename and write the lyrics to a file
        filename = f"{int(track["position"]):02} - {sanitize_filename(track["title"])}"

        # the w+ mode will create the file if it doesn't exist, and overwrite it if it does
        with open(f"{output_path}/{filename}.txt", "w+") as f:
            f.write(song.plain_lyrics)
        
    # catch any errors and log them to a file
    except Exception as err:
        with open("logs/lyrics.log", "a+") as f:
            f.write(f"Error writing {track["title"]}: {err}\n")


