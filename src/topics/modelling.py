"""Topic model helpers: top words, coherence scoring, and weight normalization."""
from pathlib import Path

from gensim.models.coherencemodel import CoherenceModel
# renamed so it doesn't clash with the text normalize() in preprocessing.py
import json
from sklearn.preprocessing import normalize as sk_normalize
import joblib
from . import config
import pandas as pd



def get_top_words(model, feature_names, n_words=10):
    """Top n words for each topic, as a list of word lists."""
    topics = []
    for topic_weights in model.components_:
        top_indices = topic_weights.argsort()[::-1][:n_words]
        topics.append([feature_names[i] for i in top_indices])
    return topics


def score_coherence(topics, texts, dictionary, measure="c_v"):
    """Overall and per-topic coherence for a list of topics."""
    missing = {w for topic in topics for w in topic if w not in dictionary.token2id}
    assert not missing, f"Top words missing from dictionary: {missing}"

    cm = CoherenceModel(topics=topics, texts=texts,
                        dictionary=dictionary, coherence=measure, processes=1)
    return cm.get_coherence(), cm.get_coherence_per_topic()


def normalize_weights(W):
    """Rescale each track's topic weights to sum to 1 (all-zero rows stay zero)."""
    return sk_normalize(W, norm="l1", axis=1)


def save_model(vectorizer, nmf, settings, model_version):
    """Save a fitted vectorizer and NMF model to disk."""
    path = config.MODELS_PATH / model_version
    # refuse to do this if the directory already exists, to avoid overwriting a previous model
    path.mkdir(parents=True, exist_ok=False)
    joblib.dump(vectorizer, path / "vectorizer.joblib")
    joblib.dump(nmf, path / "nmf.joblib")
    text = json.dumps(settings, indent=4)
    with open(path / "settings.json", "w") as f:
        f.write(text)

def load_model(model_version):
    """Load a fitted vectorizer and NMF model from disk."""
    path = config.MODELS_PATH / model_version
    vectorizer = joblib.load(path / "vectorizer.joblib")
    nmf = joblib.load(path / "nmf.joblib")
    settings = json.loads(open(path / "settings.json").read())
    return vectorizer, nmf, settings

def weights_to_long(W_normalized, track_ids, model_version):
    """Convert a normalized weight matrix to a long DataFrame for database insertion."""
    # data frame with columns range(n_topics), track_id, melt with var_name='topic', value_name='weight', and add model_version column
    df = pd.DataFrame(W_normalized, columns=range(W_normalized.shape[1]))
    df["track_id"] = track_ids
    df_long = df.melt(id_vars="track_id", var_name="topic", value_name="weight")
    df_long["model_version"] = model_version
    return df_long