"""Loading tracks from the database."""
import sqlite3
from contextlib import closing

import pandas as pd

from .config import DB_PATH

# tracks with found lyrics, excluding alternate versions (demos, remixes, etc.)
TRACKS_QUERY = """
SELECT track.id AS track_id,
       artist.name AS artist,
       album.title AS album,
       track.title AS title,
       track_lyrics.lyrics_clean AS lyrics
FROM track
JOIN album ON track.album_id = album.id
JOIN artist ON album.artist_id = artist.id
JOIN track_lyrics ON track.id = track_lyrics.track_id
WHERE track.lyrics_status = 'found'
  AND track.original_track_id IS NULL
"""

REMIX_TRACKS_QUERY = """
SELECT track.id AS track_id,
        artist.name AS artist,
        album.title AS album,
        track.title AS title,
        track_lyrics.lyrics_clean AS lyrics,
        track.original_track_id AS original_track_id
FROM track
JOIN album ON track.album_id = album.id
JOIN artist ON album.artist_id = artist.id
JOIN track_lyrics ON track.id = track_lyrics.track_id
WHERE track.lyrics_status = 'found'
  AND track.original_track_id IS NOT NULL
"""

LOAD_TRACK_FOR_EMBEDDINGS_QUERY = """
SELECT track.id AS track_id,
        artist.id AS artist_id,
        album.id AS album_id,
        track_lyrics.lyrics_clean AS lyrics
FROM track
JOIN album ON track.album_id = album.id
JOIN artist ON album.artist_id = artist.id
JOIN track_lyrics ON track.id = track_lyrics.track_id
WHERE track.lyrics_status = 'found'
"""

def load_tracks(db_path=DB_PATH):
    """Load tracks with found lyrics into a DataFrame."""
    with closing(sqlite3.connect(db_path)) as conn:
        return pd.read_sql_query(TRACKS_QUERY, conn)

def load_remix_tracks(db_path=DB_PATH):
    """Load remix tracks with found lyrics into a DataFrame."""
    with closing(sqlite3.connect(db_path)) as conn:
        return pd.read_sql_query(REMIX_TRACKS_QUERY, conn)

def load_tracks_for_embeddings(db_path=DB_PATH):
    """Load tracks with found lyrics into a DataFrame for embeddings."""
    with closing(sqlite3.connect(db_path)) as conn:
        return pd.read_sql_query(LOAD_TRACK_FOR_EMBEDDINGS_QUERY, conn)