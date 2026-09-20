import html
import re
import sqlite3

def clean_lyrics(raw_text):
    cleaned_text = re.sub(r'\[.*?\]', '', raw_text)  # Remove text within brackets
    cleaned_text = cleaned_text.replace("♪", "").replace("♫", "")  # Remove the music note character
    cleaned_text = html.unescape(cleaned_text)  # Convert HTML entities to their corresponding characters
    stripped_text = "".join([line.strip() + "\n" for line in cleaned_text.splitlines() if line.strip()])  # Remove empty lines and strip whitespace
    return stripped_text.strip()  # Remove leading/trailing whitespace and return the cleaned lyrics


def clean_db_lyrics():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()

    # Fetch all lyrics from the database
    cursor.execute("SELECT id, lyrics_raw, lyrics_clean FROM track_lyrics")
    rows = cursor.fetchall()

    for row in rows:
        track_id, lyrics_raw, lyrics_clean = row
        if lyrics_raw is None:
            continue  # Skip if lyrics_raw is None
        cleaned_lyrics = clean_lyrics(lyrics_raw)

        if lyrics_clean != cleaned_lyrics:
            cursor.execute("UPDATE track_lyrics SET lyrics_clean = ? WHERE id = ?", (cleaned_lyrics, track_id))
            print(f"Updated cleaned lyrics for track ID {track_id}")

    conn.commit()
    conn.close()