import os
import sqlite3
from essentia.standard import MonoLoader, TensorflowPredictEffnetDiscogs, TensorflowPredict2D
import json

from src.db.read_from_db import get_track_id_by_file
from src.db.write_to_db import write_or_update_track_classification

def get_classification_type(type):
    """Return model paths and output metadata for a classification task.

    Each supported task uses the shared Discogs embedding model followed by a
    task-specific TensorFlow model and label file. Some models expose their
    final output under ``model/Softmax`` while multi-label models use the
    model's default output, represented here by ``None``.
    """
    # Keep all task-specific paths in one place so the inference functions can
    # remain independent of the selected mood, genre, or instrument task.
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
    """Load the ordered class labels from a model's JSON label file."""
    # The order of this list must match the prediction vector returned by the
    # corresponding TensorFlow model.
    with open(file) as f:
        labels = json.load(f)
    return labels["classes"]

def get_predictions(audio_file, type_info):
    """Run one audio file through the embedding and task models.

    The audio is converted to mono at 16 kHz, transformed into Discogs
    embeddings, and then passed to the selected task model. Frame-level
    predictions are averaged so the caller receives one score per class for
    the complete track.
    """
    if not os.path.exists(audio_file):
        raise FileNotFoundError(f"Audio file {audio_file} does not exist.")

    # All supported models use the same mono, 16 kHz input format. Resampling
    # quality 4 keeps conversion artifacts low enough for model inference.
    audio = MonoLoader(filename=audio_file, sampleRate=16000, resampleQuality=4)()

    # Convert the waveform into the shared Discogs embedding space before
    # applying the task-specific classifier.
    embedding_model = TensorflowPredictEffnetDiscogs(graphFilename=type_info["embedding_model"], output="PartitionedCall:1")
    embeddings = embedding_model(audio)

    # Models with an explicit softmax output need that output node selected;
    # multi-label models use the default output exposed by their graph.
    if type_info["output"] is None:
        model = TensorflowPredict2D(graphFilename=type_info["model"])
    else:
        model = TensorflowPredict2D(graphFilename=type_info["model"], output=type_info["output"])
    predictions = model(embeddings)

    # Collapse frame-level predictions to one score vector for the whole track.
    predictions = predictions.mean(axis=0)

    return predictions

def transform_predictions(predictions, classification):
    """Convert a label-to-score mapping into database-ready dictionaries."""
    # Preserve the classification name on every result so records from
    # different model families can be distinguished after persistence.
    return [{
        "task": classification,
        "label": k,
        "score": v
    } for k, v in predictions.items()]

def classify_audio(audio_file, type):
    """Classify one audio file and return its ranked label predictions."""
    # Resolve the selected task into its model paths, labels, and output node.
    type_info = get_classification_type(type)
    predictions = get_predictions(audio_file, type_info)

    # Pair each averaged score with the class at the same position in the
    # model's label list.
    labels = get_classes_list(type_info["labels"])

    predictions = dict(zip(labels, predictions.tolist()))

    # Rank the most likely labels first so callers can consume the results in
    # descending confidence order.
    predictions = dict(sorted(predictions.items(), key=lambda item: item[1], reverse=True))

    # Attach the task identifier and convert the mapping to the project's
    # standard list-of-records representation.
    predictions = transform_predictions(predictions, type_info["classification"])

    return predictions

