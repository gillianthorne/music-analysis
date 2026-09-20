from essentia.standard import MonoLoader, RhythmExtractor2013, PercivalBpmEstimator, KeyExtractor, Energy, Loudness, Danceability, TempoCNN

def extract_track_metrics(file_path):
    song_metadata = {}

    # load the audio file
    audio = MonoLoader(filename=file_path)()

    audio2 = MonoLoader(filename=file_path, sampleRate=11025, resampleQuality=4)()
    model = TempoCNN(graphFilename="data/models/deepsquare-k16-3.pb")
    global_tempo, local_tempo, local_tempo_probabilities = model(audio2)

    print(f"Global tempo: {global_tempo}")
    # print(f"Local tempo: {local_tempo}")
    # compute the tempo
    # rhythm_extractor = RhythmExtractor2013(method="multifeature")
    # bpm, beats, beats_confidence, _, beats_interval = rhythm_extractor(audio)
    song_metadata["tempo"] = global_tempo

    # print(bpm)

    # rhythm_extractor = PercivalBpmEstimator()
    # bpm = rhythm_extractor(audio)
    # print(bpm)

    # extract the key
    key_extractor = KeyExtractor()
    key, scale, strength = key_extractor(audio)
    song_metadata["key"] = key

    # extract the energy
    energy_extractor = Energy()
    energy = energy_extractor(audio)
    song_metadata["energy"] = energy

    # extract the loudness
    loudness_extractor = Loudness()
    loudness = loudness_extractor(audio)
    song_metadata["loudness"] = loudness

    # print(f"Extracted metadata for {file_path}: {song_metadata}")

    return song_metadata


# extract_track_metrics("data/temp_audio/Olivia_Rodrigo/SOUR/11.hope_ur_ok.flac")