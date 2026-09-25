import argparse
import os
import sqlite3

from src.audio.classification import classify_audio
from src.db.read_from_db import get_track_id_by_file
from src.db.write_to_db import write_or_update_track_classification

def parse_args():
    """Parse the album folder supplied to the command-line runner."""
    parser = argparse.ArgumentParser(description="Classify aspects of an audio file.")
    parser.add_argument("--folder", type=str, help="Path to the album folder to classify.")
    return parser.parse_args()

def classify_album(folder_path):
    """Classify every FLAC file directly inside an album folder.

    Each supported task is run against every track, and each returned label
    score is written to the database under the track's database ID.
    """
    if not os.path.exists(folder_path):
        raise FileNotFoundError(f"Folder {folder_path} does not exist.")

    # Keep one database connection open for the complete album run so all
    # classification results use the same database session.
    conn = sqlite3.connect("data/music_analysis.db")

    # This helper handles files in the album's immediate directory. The
    # command-line block below uses os.walk for nested folder structures.
    for file in os.listdir(folder_path):
        if file.endswith(".flac"):
            audio_file = os.path.join(folder_path, file)
            # format to start at data/temp_audio:
            relative_path = os.path.relpath(audio_file, start="/home/gillian/coding-projects/music-analysis")
            # Resolve the audio path to the track row that will own the model
            # predictions. The lookup helper uses the stored file association.
            track_id = get_track_id_by_file(conn, relative_path)  # Implement this function to extract track ID from filename

            print(f"Classifying audio file {relative_path} with track ID {track_id}...")

            # Run each classifier independently. A classifier returns one
            # result per label, and every result is persisted for this track.
            mood_theme_predictions = classify_audio(audio_file, type="mood_theme")
            [write_or_update_track_classification(conn, track_id, result) for result in mood_theme_predictions]

            sad_predictions = classify_audio(audio_file, type="sad")
            [write_or_update_track_classification(conn, track_id, result) for result in sad_predictions]

            relaxed_predictions = classify_audio(audio_file, type="relaxed")
            [write_or_update_track_classification(conn, track_id, result) for result in relaxed_predictions]

            party_predictions = classify_audio(audio_file, type="party")
            [write_or_update_track_classification(conn, track_id, result) for result in party_predictions]

            aggressive_predictions = classify_audio(audio_file, type="aggressive")
            [write_or_update_track_classification(conn, track_id, result) for result in aggressive_predictions]

            genre_predictions = classify_audio(audio_file, type="genre")
            [write_or_update_track_classification(conn, track_id, result) for result in genre_predictions]

            danceability_predictions = classify_audio(audio_file, type="danceability")
            [write_or_update_track_classification(conn, track_id, result) for result in danceability_predictions]

            instruments_predictions = classify_audio(audio_file, type="instruments")
            [write_or_update_track_classification(conn, track_id, result) for result in instruments_predictions]

            acoustic_predictions = classify_audio(audio_file, type="acoustic")
            [write_or_update_track_classification(conn, track_id, result) for result in acoustic_predictions]

            electronic_predictions = classify_audio(audio_file, type="electronic")
            [write_or_update_track_classification(conn, track_id, result) for result in electronic_predictions]

            vocal_predictions = classify_audio(audio_file, type="vocal")
            [write_or_update_track_classification(conn, track_id, result) for result in vocal_predictions]

            gender_predictions = classify_audio(audio_file, type="gender")
            [write_or_update_track_classification(conn, track_id, result) for result in gender_predictions]

            print(f"Finished classifying audio file {audio_file}.")

            # Close the connection after all tracks and classification types are saved.
    conn.close()
    print(f"Finished classifying all audio files in folder {os.path.basename(folder_path)}.")
    

if __name__ == "__main__":
    # The script entry point supports recursive traversal, which allows the
    # supplied folder to contain nested artist, album, or disc directories.
    args = parse_args()
    folder_path = args.folder

    if not os.path.exists(folder_path):
        raise FileNotFoundError(f"Folder {folder_path} does not exist.")

    conn = sqlite3.connect("data/music_analysis.db")

    # Process every FLAC file beneath the requested folder and associate its
    # predictions with the corresponding database track.
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith(".flac"):
                audio_file = os.path.join(root, file)
                # format to start at data/temp_audio:
                relative_path = os.path.relpath(audio_file, start="/home/gillian/coding-projects/music-analysis")
                # Resolve the audio path to the track row that will own the model
                # predictions. The lookup helper uses the stored file association.
                track_id = get_track_id_by_file(conn, relative_path)  # Implement this function to extract track ID from filename

                print(f"Classifying audio file {relative_path} with track ID {track_id}...")

                # Execute each available classifier and persist its complete
                # set of label scores before moving to the next task.
                mood_theme_predictions = classify_audio(audio_file, type="mood_theme")
                [write_or_update_track_classification(conn, track_id, result) for result in mood_theme_predictions]
                
                sad_predictions = classify_audio(audio_file, type="sad")
                [write_or_update_track_classification(conn, track_id, result) for result in sad_predictions]

                relaxed_predictions = classify_audio(audio_file, type="relaxed")
                [write_or_update_track_classification(conn, track_id, result) for result in relaxed_predictions]

                party_predictions = classify_audio(audio_file, type="party")
                [write_or_update_track_classification(conn, track_id, result) for result in party_predictions]

                aggressive_predictions = classify_audio(audio_file, type="aggressive")
                [write_or_update_track_classification(conn, track_id, result) for result in aggressive_predictions]

                genre_predictions = classify_audio(audio_file, type="genre")
                [write_or_update_track_classification(conn, track_id, result) for result in genre_predictions]

                danceability_predictions = classify_audio(audio_file, type="danceability")
                [write_or_update_track_classification(conn, track_id, result) for result in danceability_predictions]

                mood_theme_predictions = classify_audio(audio_file, type="mood_theme")
                [write_or_update_track_classification(conn, track_id, result) for result in mood_theme_predictions]

                instruments_predictions = classify_audio(audio_file, type="instruments")
                [write_or_update_track_classification(conn, track_id, result) for result in instruments_predictions]

                acoustic_predictions = classify_audio(audio_file, type="acoustic")
                [write_or_update_track_classification(conn, track_id, result) for result in acoustic_predictions]

                electronic_predictions = classify_audio(audio_file, type="electronic")
                [write_or_update_track_classification(conn, track_id, result) for result in electronic_predictions]

                vocal_predictions = classify_audio(audio_file, type="vocal")
                [write_or_update_track_classification(conn, track_id, result) for result in vocal_predictions]

                gender_predictions = classify_audio(audio_file, type="gender")
                [write_or_update_track_classification(conn, track_id, result) for result in gender_predictions]

                print(f"Finished classifying audio file {audio_file}.")
