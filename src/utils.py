def to_seconds(duration):
    return int(duration.split(":")[0]) * 60 + int(duration.split(":")[1])

def sanitize_filename(filename):
    indv_words = filename.split()
    sanitized_words = []
    for word in indv_words:
        sanitized_words.append("".join([char for char in word if char.isalnum()]))
    return " ".join(sanitized_words).strip()

    # also works as:
    # " ".join(["".join([char for char in word if char.isalnum()]) for word in track["title"].split()]).strip()

