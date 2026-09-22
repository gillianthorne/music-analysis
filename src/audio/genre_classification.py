import os
import sqlite3
from essentia.standard import MonoLoader, TensorflowPredictEffnetDiscogs, TensorflowPredict2D
import json

from src.db.read_from_db import get_track_id_by_file
from src.db.write_to_db import write_or_update_track_classification

def get_genre_list(file):
    with open(file) as f:
        labels = json.load(f)
    return labels["classes"]

def get_predictions(audio_file):
    if not os.path.exists(audio_file):
        raise FileNotFoundError(f"Audio file {audio_file} does not exist.")

    audio = MonoLoader(filename=audio_file, sampleRate=16000, resampleQuality=4)()
    embedding_model = TensorflowPredictEffnetDiscogs(graphFilename="data/models/discogs_track_embeddings-effnet-bs64-1.pb", output="PartitionedCall:1")
    embeddings = embedding_model(audio)

    model = TensorflowPredict2D(graphFilename="data/models/mtg_jamendo_genre-discogs_track_embeddings-effnet-1.pb")
    predictions = model(embeddings)

    # collapse predictions to a single vector
    predictions = predictions.mean(axis=0)

    return predictions

def classify_genre(audio_file):
    predictions = get_predictions(audio_file)

    # zip the averaged vector with the label list
    labels = get_genre_list("data/models/mtg_jamendo_genre-discogs_track_embeddings-effnet-1.json")

    predictions = dict(zip(labels, predictions.tolist()))

    # get top genres per track
    predictions = dict(sorted(predictions.items(), key=lambda item: item[1], reverse=True))

    return predictions

def parse_arguments():
    import argparse

    parser = argparse.ArgumentParser(description="Classify the genre of an audio file.")
    parser.add_argument("--folder", type=str, help="Path to the album folder to classify.")
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_arguments()
    folder_path = args.folder

    conn = sqlite3.connect("data/music_analysis.db")

    if not os.path.exists(folder_path):
        raise FileNotFoundError(f"Folder {folder_path} does not exist.")

    for root, dirs, files in os.walk(folder_path):
        for file in files:
            if file.endswith(".flac"):
                audio_file = os.path.join(root, file)
                predictions = classify_genre(audio_file)

                track_id = get_track_id_by_file(conn, audio_file)
                if track_id is not None:
                    for classification in predictions.items():
                        write_or_update_track_classification(conn, track_id, {
                            "task": "genre_classification",
                            "label": classification[0],
                            "score": classification[1]
                        })
                    print(f"Track classifications written for Track ID {track_id}.")
                else:
                    print(f"Track ID not found for file: {audio_file}")
            

    print("Genre classification completed for all tracks in the folder.")
    