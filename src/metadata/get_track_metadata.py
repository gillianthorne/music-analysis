from essentia.standard import MonoLoader, RhythmExtractor2013, PercivalBpmEstimator, KeyExtractor, Energy, Loudness, Danceability, TempoCNN

def extract_track_metrics(file_path):
    """Extract the audio metrics currently stored for one track.

    The track is loaded once at its default sample rate for key, energy, and
    loudness analysis. It is loaded a second time at the sample rate expected
    by the TempoCNN model so tempo estimation uses the model's intended input.
    """
    song_metadata = {}

    # Load a mono version of the source audio using Essentia's default sample
    # rate. Mono input gives the feature extractors one consistent channel to
    # analyze regardless of the source file's channel layout.
    audio = MonoLoader(filename=file_path)()

    # TempoCNN expects audio at 11,025 Hz. The higher resample quality keeps
    # the model input consistent while reducing artifacts introduced during
    # conversion from the source file's original sample rate.
    audio2 = MonoLoader(filename=file_path, sampleRate=11025, resampleQuality=4)()

    # Load the pre-trained neural-network graph used for global and local tempo
    # estimation, then run it on the model-specific audio input.
    model = TempoCNN(graphFilename="data/models/deepsquare-k16-3.pb")
    global_tempo, local_tempo, local_tempo_probabilities = model(audio2)

    # Store only the global tempo for now. The local tempo sequence and its
    # probabilities are calculated by the model but are not persisted here.
    song_metadata["tempo"] = global_tempo

    # Estimate the musical key, scale, and confidence strength. Only the key
    # name is currently part of the returned metadata.
    key_extractor = KeyExtractor()
    key, scale, strength = key_extractor(audio)
    song_metadata["key"] = key

    # Measure the overall energy of the audio signal.
    energy_extractor = Energy()
    energy = energy_extractor(audio)
    song_metadata["energy"] = energy

    # Measure perceived loudness using Essentia's loudness extractor.
    loudness_extractor = Loudness()
    loudness = loudness_extractor(audio)
    song_metadata["loudness"] = loudness

    # Return a dictionary whose keys match the metric fields expected by the
    # database-writing layer.
    return song_metadata
