import os
import sqlite3
from essentia.standard import MonoLoader, TensorflowPredictEffnetDiscogs, TensorflowPredict2D
import json

from src.db.read_from_db import get_track_id_by_file
from src.db.write_to_db import write_or_update_track_classification

def get_classification_type(type):
    if type == "sad":
        return {
            "classification": "sad_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/moods_and_context/mood_sad-discogs-effnet-1.pb",
            "labels": "data/models/moods_and_context/mood_sad-discogs-effnet-1.json",
            "output": "model/Softmax"
        }
    elif type == "genre":
        return {
            "classification": "genre_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/moods_and_context/mtg_jamendo_genre-discogs-effnet-1.pb",
            "labels": "data/models/moods_and_context/mtg_jamendo_genre-discogs-effnet-1.json",
            "output": None
        }
    elif type == "relaxed":
        return {
            "classification": "relaxed_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/moods_and_context/mood_relaxed-discogs-effnet-1.pb",
            "labels": "data/models/moods_and_context/mood_relaxed-discogs-effnet-1.json",
            "output": "model/Softmax"
        }
    elif type == "party":
        return {
            "classification": "party_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/moods_and_context/mood_party-discogs-effnet-1.pb",
            "labels": "data/models/moods_and_context/mood_party-discogs-effnet-1.json",
            "output": "model/Softmax"
        }
    elif type == "aggressive":
        return {
            "classification": "aggressive_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/moods_and_context/mood_aggressive-discogs-effnet-1.pb",
            "labels": "data/models/moods_and_context/mood_aggressive-discogs-effnet-1.json",
            "output": "model/Softmax"
        }
    elif type == "danceability":
        return {
            "classification": "danceability_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/moods_and_context/danceability-discogs-effnet-1.pb",
            "labels": "data/models/moods_and_context/danceability-discogs-effnet-1.json",
            "output": "model/Softmax"
        }
    elif type == "mood_theme":
        return {
            "classification": "mood_theme_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/moods_and_context/mtg_jamendo_moodtheme-discogs-effnet-1.pb",
            "labels": "data/models/moods_and_context/mtg_jamendo_moodtheme-discogs-effnet-1.json",
            "output": None
        }
    elif type == "instruments":
        return {
            "classification": "instruments_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/instrumentation/mtg_jamendo_instrument-discogs-effnet-1.pb",
            "labels": "data/models/instrumentation/mtg_jamendo_instrument-discogs-effnet-1.json",
            "output": None
        }
    elif type == "acoustic":
        return {
            "classification": "acoustic_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/instrumentation/mood_acoustic-discogs-effnet-1.pb",
            "labels": "data/models/instrumentation/mood_acoustic-discogs-effnet-1.json",
            "output": "model/Softmax"
        }
    elif type == "electronic":
        return {
            "classification": "electronic_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/instrumentation/mood_electronic-discogs-effnet-1.pb",
            "labels": "data/models/instrumentation/mood_electronic-discogs-effnet-1.json",
            "output": "model/Softmax"
        }
    elif type == "vocal":
        return {
            "classification": "voice_instrumental_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/instrumentation/voice_instrumental-discogs-effnet-1.pb",
            "labels": "data/models/instrumentation/voice_instrumental-discogs-effnet-1.json",
            "output": "model/Softmax"
        }
    elif type == "gender":
        return {
            "classification": "gender_classification",
            "embedding_model": "data/models/discogs-effnet-bs64-1.pb",
            "model": "data/models/instrumentation/gender-discogs-effnet-1.pb",
            "labels": "data/models/instrumentation/gender-discogs-effnet-1.json",
            "output": "model/Softmax"
        }
    else:
        raise ValueError(f"Invalid classification type: {type}")

def get_classes_list(file):
    with open(file) as f:
        labels = json.load(f)
    return labels["classes"]

def get_predictions(audio_file, type_info):
    if not os.path.exists(audio_file):
        raise FileNotFoundError(f"Audio file {audio_file} does not exist.")

    audio = MonoLoader(filename=audio_file, sampleRate=16000, resampleQuality=4)()
    embedding_model = TensorflowPredictEffnetDiscogs(graphFilename=type_info["embedding_model"], output="PartitionedCall:1")
    embeddings = embedding_model(audio)

    if type_info["output"] is None:
        model = TensorflowPredict2D(graphFilename=type_info["model"])
    else:
        model = TensorflowPredict2D(graphFilename=type_info["model"], output=type_info["output"])
    predictions = model(embeddings)

    # collapse predictions to a single vector
    predictions = predictions.mean(axis=0)

    return predictions

def transform_predictions(predictions, classification):
    return [{
        "task": classification,
        "label": k,
        "score": v
    } for k, v in predictions.items()]

def classify_audio(audio_file, type):
    type_info = get_classification_type(type)
    predictions = get_predictions(audio_file, type_info)

    # zip the averaged vector with the label list
    labels = get_classes_list(type_info["labels"])

    predictions = dict(zip(labels, predictions.tolist()))

    # get top genres per track
    predictions = dict(sorted(predictions.items(), key=lambda item: item[1], reverse=True))

    predictions = transform_predictions(predictions, type_info["classification"])

    return predictions

