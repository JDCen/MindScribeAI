"""Audio device discovery helpers (WASAPI via soundcard)."""


def list_speakers():
    import soundcard as sc

    return sc.all_speakers()


def get_default_speaker():
    import soundcard as sc

    return sc.default_speaker()
