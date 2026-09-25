import html
import re
import sqlite3

def clean_lyrics(raw_text):
    """Normalize raw lyrics into compact, readable plain text.

    Section labels in square brackets, musical-note markers, and HTML entities
    are removed or converted before blank lines and surrounding line
    whitespace are discarded.
    """
    # Remove bracketed annotations such as [Verse] or [Chorus]. The non-greedy
    # match keeps each bracketed section independent when several occur on a
    # line.
    cleaned_text = re.sub(r'\[.*?\]', '', raw_text)  # Remove text within brackets

    # Lyrics sources sometimes include musical-note symbols around lines that
    # are not part of the lyric text itself.
    cleaned_text = cleaned_text.replace("♪", "").replace("♫", "")  # Remove the music note character

    # Decode entities such as &amp; and &quot; into the characters readers expect
    # to see in the cleaned lyrics.
    cleaned_text = html.unescape(cleaned_text)  # Convert HTML entities to their corresponding characters

    # Strip each non-empty line, add one consistent newline between lines, and
    # omit blank lines entirely.
    stripped_text = "".join([line.strip() + "\n" for line in cleaned_text.splitlines() if line.strip()])  # Remove empty lines and strip whitespace

    # Remove the final newline introduced by the loop, along with any leading
    # or trailing whitespace remaining in the source text.
    return stripped_text.strip()  # Remove leading/trailing whitespace and return the cleaned lyrics


def clean_db_lyrics():
    """Update stored cleaned lyrics for every track that has raw lyrics."""
    # Open the project database and create a cursor for the read and update
    # statements used below.
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()

    # Read both source and cleaned lyric columns so each row can be compared
    # before issuing an update.
    cursor.execute("SELECT id, lyrics_raw, lyrics_clean FROM track_lyrics")
    rows = cursor.fetchall()

    for row in rows:
        track_id, lyrics_raw, lyrics_clean = row

        # A missing raw value cannot be cleaned, so leave that record as-is.
        if lyrics_raw is None:
            continue  # Skip if lyrics_raw is None

        # Apply the same normalization used for newly processed lyrics.
        cleaned_lyrics = clean_lyrics(lyrics_raw)

        # Avoid unnecessary writes when the database already contains the
        # current cleaned representation.
        if lyrics_clean != cleaned_lyrics:
            cursor.execute("UPDATE track_lyrics SET lyrics_clean = ? WHERE id = ?", (cleaned_lyrics, track_id))
            print(f"Updated cleaned lyrics for track ID {track_id}")

    # Persist all changed rows together, then release the database connection.
    conn.commit()
    conn.close()