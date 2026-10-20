import sqlite3

from lrclib import LrcLibAPI

from src.nlp.sentiment import sentiment_analysis
from src.metadata.lyric_cleaning import clean_lyrics

def main():
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()

    api = LrcLibAPI(user_agent="music-analysis v1.0.0 (gillianthorne.com)")

    # query the database for all songs that the lyric_status is "not found" joined with the album and artist tables to get the album and artist names for the API call, plus the duration of the song to help with the API call.
    query = """
    SELECT track.id, track.title, album.title, artist.name, track.duration_s
    FROM track
    JOIN album ON track.album_id = album.id
    JOIN artist ON album.artist_id = artist.id
    WHERE track.lyrics_status = 'not found'
    """
    cursor.execute(query)
    results = cursor.fetchall()

    albums = set(row[2] for row in results)

    # for each song, run lrclib to fetch the lyrics and update the database
    for row in results:
        try:
            song = api.get_lyrics(
                track_name=row[1],
                artist_name=row[3],
                album_name=row[2],
                duration=row[4]
            )

            lyrics = song.plain_lyrics
        except Exception as e:
            print(f"Error fetching lyrics for {row[1]} by {row[3]}: {e}")
            lyrics = None

        if lyrics:
            # update the track table first with lyric_status = 'found'
            update_query = """
            UPDATE track
            SET lyrics_status = 'found'
            WHERE id = ?
            """
            cursor.execute(update_query, (row[0],))

            # clean the lyrics using the clean_lyrics function from lyric_cleaning.py
            cleaned_lyrics = clean_lyrics(lyrics)

            # update the track_lyrics table with the raw and cleaned lyrics
            update_query = """
            UPDATE track_lyrics
            SET lyrics_raw = ?, lyrics_clean = ?
            WHERE id = ?
            """
            cursor.execute(update_query, (lyrics, cleaned_lyrics, row[0]))

            print(f"Successfully updated lyrics for {row[1]} by {row[3]}")
            

    conn.commit()
    
if __name__ == "__main__":
    main()