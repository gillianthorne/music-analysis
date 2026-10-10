from dbm import sqlite3
from src.audio.classification import classify_audio
from src.db.write_to_db import write_or_update_track_classification

if __name__ == "__main__":
    with open("src/audio/rerun_tracks.txt", "r") as f:
        file_paths = f.read()

    # format the file paths into a list of strings
    file_paths = [line.strip() for line in file_paths.splitlines() if line.strip()]

    # open the database and rerun the mood_theme model on the tracks in the list
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()

    for file_path in file_paths:
        # get the track_id from the file path
        cursor.execute("SELECT id FROM track WHERE file_name = ?", (file_path,))
        result = cursor.fetchone()
        if result is None:
            print(f"Track with file path {file_path} not found in database.")
            continue
        else:
            track_id = result[0]
            print(f"Rerunning mood_theme model on track {track_id} with file path {file_path}.")

            # run the mood_theme model on the track
            mood_theme_predictions = classify_audio(file_path, type="mood_theme")

            [write_or_update_track_classification(conn, track_id, result) for result in mood_theme_predictions]

            conn.commit()

            