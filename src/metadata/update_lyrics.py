from src.metadata.lyric_cleaning import clean_lyrics
import sqlite3
import os

def main():
    # open the project database and create a cursor for the read and update statements used below.
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()

    # import all lyrics from data/lyrics/ folder
    for file in os.listdir("data/lyrics"):
        if file.endswith(".txt"):
            track_id = int(file.split(".")[0])  
            with open(os.path.join("data/lyrics", file), "r", encoding="utf-8") as f:
                lyrics_raw = f.read()
                cleaned_lyrics = clean_lyrics(lyrics_raw)
                cursor.execute("INSERT OR REPLACE INTO track_lyrics (track_id, lyrics_raw, lyrics_clean) VALUES (?, ?, ?)", (track_id, lyrics_raw, cleaned_lyrics))
                print(f"Inserted/Updated lyrics for track ID {track_id}")

            # update track table with lyrics_status = "found"
            cursor.execute("UPDATE track SET lyrics_status = 'found' WHERE id = ?", (track_id,))

    # commit the changes and close the connection
    conn.commit()
    conn.close()

if __name__ == "__main__":
    main()