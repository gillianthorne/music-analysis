import sqlite3

from src.utils import to_seconds

def get_or_create_artist(conn, artist_name):
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM artist WHERE name = ?", (artist_name,))
    result = cursor.fetchone()
    
    if result:
        return result[0]  # Return the existing artist's ID
    else:
        cursor.execute("INSERT INTO artist (name) VALUES (?)", (artist_name,))
        conn.commit()
        return cursor.lastrowid  # Return the new artist's ID

def get_or_create_album(conn, album_name, artist_id):
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM album WHERE title = ? AND artist_id = ?", (album_name, artist_id))
    result = cursor.fetchone()
    
    if result:
        return result[0]  # Return the existing album's ID
    else:
        cursor.execute("INSERT INTO album (title, artist_id) VALUES (?, ?)", (album_name, artist_id))
        conn.commit()
        return cursor.lastrowid  # Return the new album's ID

def get_or_create_track(conn, track, album_id):
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM track WHERE title = ? AND album_id = ?", (track["title"], album_id))
    result = cursor.fetchone()
    
    if result:
        return result[0]  # Return the existing track's ID
    else:
        cursor.execute(
            "INSERT INTO track (album_id, title, track_number, duration_s) VALUES (?, ?, ?, ?)",
            (album_id, track["title"], track["position"], to_seconds(str(track["duration"]))) # we're forcing to seconds because sometimes it glitches
        )
        conn.commit()
        return cursor.lastrowid  # Return the new track's ID

def get_or_write_lyrics(conn, track_id, lyrics, cleaned_lyrics):
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM track_lyrics WHERE track_id = ?", (track_id,))
    result = cursor.fetchone()
    
    if result:
        return result[0]  # Return the existing lyrics' ID
    else:
        cursor.execute("INSERT INTO track_lyrics (track_id, lyrics_raw, lyrics_clean) VALUES (?, ?, ?)", (track_id, lyrics, cleaned_lyrics))
        conn.commit()
        return cursor.lastrowid  # Return the new lyrics' ID

def write_file_path(conn, track_id, file_path):
    cursor = conn.cursor()

    cursor.execute("UPDATE track SET file_name = ? WHERE id = ?", (file_path, track_id))

    conn.commit()

    return True  # Indicate that the operation was successful