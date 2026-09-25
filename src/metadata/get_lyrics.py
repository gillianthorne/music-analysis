import json
from lrclib import LrcLibAPI
from dotenv import load_dotenv
from src.db.read_from_db import get_track_by_album_id, get_track_id_by_file
from src.db.write_to_db import get_or_write_lyrics
from src.metadata.lyric_cleaning import clean_lyrics
from src.utils import sanitize_filename, to_seconds
import os
import sqlite3

load_dotenv(".env")

# Album-specific values used for the API lookup and database query. Update
# these values before processing a different album.
artist = "Olivia Rodrigo"
album = "SOUR"
album_id = 18

# Keep filesystem-safe versions available for workflows that write lyric files.
artist_formatted = artist.lower().replace(" ", "_")
album_formatted = album.lower().replace(" ", "_")

# Ensure the error log directory exists before any API requests are made.
os.makedirs("logs", exist_ok=True)

# Use a stable user agent so the lyrics service can identify this application.
api = LrcLibAPI(user_agent="music-analysis")

# The database supplies the tracks for the selected album, including the
# duration used to disambiguate API search results.
conn = sqlite3.connect("data/music_analysis.db")

tracklist = get_track_by_album_id(conn, album_id)
print(tracklist)

# Process each database track independently so one failed API request does not
# prevent the remaining tracks from being attempted.
for track in tracklist:
    try:
        # Request lyrics using title, artist, album, and duration to improve
        # matching when multiple recordings share a title.
        song = api.get_lyrics(
            track_name=track["title"],
            artist_name=artist,
            album_name=album,
            duration=track["duration"]
        )

        # Preserve the raw API response and store a normalized version for
        # downstream analysis and consistent database comparisons.
        lyrics = song.plain_lyrics
        cleaned_lyrics = clean_lyrics(lyrics)
        track_id = track["id"]
        get_or_write_lyrics(conn, track_id, lyrics, cleaned_lyrics)

        print(f"Lyrics written to database for track: {track['title']}")
    except Exception as err:
        # Log the failed track and continue processing the rest of the album.
        with open("logs/lyrics.log", "a+") as f:
            f.write(f"Error writing {track["title"]}: {err}\n")


