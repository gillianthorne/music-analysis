import sqlite3
from src.audio.classification import classify_audio
from src.audio.classify_audio import classify_album
from src.db.write_to_db import write_or_update_track_classification, write_or_update_track_metrics
from pathlib import Path

from src.metadata.get_track_metadata import extract_track_metrics

if __name__ == "__main__":
    # get every file path in my data/temp_audio directory
    # file_paths = []
    # for file_path in Path("data/temp_audio").rglob("*.flac"):
    #     print(file_path)
    #     file_paths.append(str(file_path))

    # get file paths from a text file, one per line
    file_paths = []
    with open("src/audio/rerun_tracks.txt", "r") as f:
        for line in f:
            file_paths.append(line.strip())

    # open the database and rerun the mood_theme model on the tracks in the list
    conn = sqlite3.connect("data/music_analysis.db")
    cursor = conn.cursor()

    classify_album("data/temp_audio/Olivia_Rodrigo/SOUR")

    # for file_path in file_paths:
    #     # get the track_id from the file path
    #     cursor.execute("SELECT id FROM track WHERE file_name = ?", (file_path,))
    #     result = cursor.fetchone()
    #     if result is None:
    #         print(f"Track with file path {file_path} not found in database.")
    #         continue
    #     else:
    #         track_id = result[0]

    #         # metrics = extract_track_metrics(file_path)

    #         # write_or_update_track_metrics(conn, track_id, metrics)

            
    
    conn.commit()
    print(f"{cursor.rowcount} tracks processed and metrics updated in the database.")

            