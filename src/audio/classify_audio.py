import argparse
import os
import sqlite3

from src.audio.classification import classify_audio
from src.db.read_from_db import get_track_id_by_file
from src.db.write_to_db import write_or_update_track_classification

def parse_args():
    parser = argparse.ArgumentParser(description="Classify aspects of an audio file.")
    parser.add_argument("--folder", type=str, help="Path to the album folder to classify.")
    return parser.parse_args()

def classify_album(folder_path):
    if not os.path.exists(folder_path):
        raise FileNotFoundError(f"Folder {folder_path} does not exist.")

    conn = sqlite3.connect("data/music_analysis.db")

    for file in os.listdir(folder_path):
        if file.endswith(".flac"):
            audio_file = os.path.join(folder_path, file)
            track_id = get_track_id_by_file(conn, audio_file)  # Implement this function to extract track ID from filename

            print(f"Classifying audio file {audio_file} with track ID {track_id}...")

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
    conn.close()
    print(f"Finished classifying all audio files in folder {os.path.basename(folder_path)}.")
    

if __name__ == "__main__":
    args = parse_args()
    folder_path = args.folder

    if not os.path.exists(folder_path):
        raise FileNotFoundError(f"Folder {folder_path} does not exist.")

    conn = sqlite3.connect("data/music_analysis.db")

    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith(".flac"):
                audio_file = os.path.join(root, file)
                track_id = get_track_id_by_file(conn, audio_file)  # Implement this function to extract track ID from filename

                print(f"Classifying audio file {audio_file} with track ID {track_id}...")

                mood_theme_predictions = classify_audio(audio_file, type="mood_theme")
                # print(f"Mood/theme predictions for {audio_file}: {mood_theme_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in mood_theme_predictions]
                
                sad_predictions = classify_audio(audio_file, type="sad")
                # print(f"Sad predictions for {audio_file}: {sad_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in sad_predictions]

                relaxed_predictions = classify_audio(audio_file, type="relaxed")
                # print(f"Relaxed predictions for {audio_file}: {relaxed_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in relaxed_predictions]

                party_predictions = classify_audio(audio_file, type="party")
                # print(f"Party predictions for {audio_file}: {party_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in party_predictions]

                aggressive_predictions = classify_audio(audio_file, type="aggressive")
                # print(f"Aggressive predictions for {audio_file}: {aggressive_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in aggressive_predictions]

                genre_predictions = classify_audio(audio_file, type="genre")
                # print(f"Genre predictions for {audio_file}: {genre_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in genre_predictions]

                danceability_predictions = classify_audio(audio_file, type="danceability")
                # print(f"Danceability predictions for {audio_file}: {danceability_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in danceability_predictions]

                mood_theme_predictions = classify_audio(audio_file, type="mood_theme")
                # print(f"Mood/theme predictions for {audio_file}: {mood_theme_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in mood_theme_predictions]

                instruments_predictions = classify_audio(audio_file, type="instruments")
                # print(f"Instruments predictions for {audio_file}: {instruments_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in instruments_predictions]

                acoustic_predictions = classify_audio(audio_file, type="acoustic")
                # print(f"Acoustic predictions for {audio_file}: {acoustic_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in acoustic_predictions]

                electronic_predictions = classify_audio(audio_file, type="electronic")
                # print(f"Electronic predictions for {audio_file}: {electronic_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in electronic_predictions]

                vocal_predictions = classify_audio(audio_file, type="vocal")
                # print(f"Vocal predictions for {audio_file}: {vocal_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in vocal_predictions]

                gender_predictions = classify_audio(audio_file, type="gender")
                # print(f"Gender predictions for {audio_file}: {gender_predictions}")
                [write_or_update_track_classification(conn, track_id, result) for result in gender_predictions]

                print(f"Finished classifying audio file {audio_file}.")
            # print(f"Finished classifying all audio files in folder {os.path.basename(folder_path)}.")
