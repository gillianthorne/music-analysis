"""Locked settings for topic modelling.

Change values here, not in notebooks or scripts, so everything stays in sync.
"""
from pathlib import Path

# src/topics/config.py -> parents[0] = topics, [1] = src, [2] = project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DB_PATH = PROJECT_ROOT / "data" / "music_analysis.db"

# currently lives next to the exploration notebook; update this if you move it
STOPWORDS_PATH = PROJECT_ROOT / "notebooks" / "custom_stopwords.txt"


# models
MODELS_PATH = PROJECT_ROOT / "models"
MODEL_VERSION = "v_1"  # used in filenames and DB tables; update this when you retrain a model

# TF-IDF
MIN_DF = 3
MAX_DF = 0.5
SUBLINEAR_TF = True

# NMF
N_TOPICS = 7
INIT = "nndsvda"
RANDOM_STATE = 42
MAX_ITER = 2000

# topic-count sweep
K_RANGE = range(5, 21)

# labels for the k=9 model, in topic order (topic 0 first)
TOPIC_LABELS = [
    "rebellion and resistance",
    "romance and longing",
    "regret and self-reckoning",
    "doubt and holding on",
    "impulse and aftermath",
    "late nights and going home",
    "finding your place and belonging",
    "growing up and looking back",
    "hope and moving forward",
]