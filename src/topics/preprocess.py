"""Lyric preprocessing: normalization and stopword removal."""
import re

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from .config import STOPWORDS_PATH


def normalize(text):
    """Lowercase, strip punctuation, and collapse whitespace."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def load_stopwords(path=STOPWORDS_PATH):
    """sklearn's English stopwords plus the custom list, all normalized."""
    with open(path, "r", encoding="utf-8") as f:
        custom_stopwords = {normalize(w) for w in f.read().splitlines() if w.strip()}
        print(custom_stopwords)
    return {normalize(w) for w in ENGLISH_STOP_WORDS} | custom_stopwords

def preprocess_lyric(lyric, dedup=False):
    """Normalize a lyric, optionally dedupe repeated lines, and remove stopwords."""
    stopwords = load_stopwords()
    if not isinstance(lyric, str):
        return ""
    lines = [normalize(line) for line in lyric.split("\n")]
    lines = [line for line in lines if line]
    if dedup:
        lines = list(dict.fromkeys(lines))  # unique lines, original order kept
    words = " ".join(lines).split()
    return " ".join(w for w in words if w not in stopwords)