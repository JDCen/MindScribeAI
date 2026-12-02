"""Audio device discovery helpers (WASAPI via soundcard)."""

from __future__ import annotations

from typing import Any, Optional


def list_speakers() -> list[Any]:
    import soundcard as sc

    return sc.all_speakers()


def get_default_speaker() -> Any:
    import soundcard as sc

    return sc.default_speaker()


def resolve_speaker(device_name_or_id: Optional[str] = None) -> Any:
    """Resolve output device by id, name substring, or Windows default."""
    import soundcard as sc

    if not device_name_or_id:
        return sc.default_speaker()

    try:
        return sc.get_speaker(device_name_or_id)
    except Exception:
        needle = device_name_or_id.lower()
        for speaker in sc.all_speakers():
            if str(speaker.id) == device_name_or_id:
                return speaker
            if needle in speaker.name.lower():
                return speaker
        raise ValueError(
            f"No se encontró dispositivo de salida '{device_name_or_id}'. "
            "Use un nombre parcial o id válido."
        ) from None


def list_loopback_microphones() -> list[Any]:
    import soundcard as sc

    return [
        mic
        for mic in sc.all_microphones(include_loopback=True)
        if getattr(mic, "isloopback", False)
    ]


def get_loopback_microphone(speaker: Any | None = None) -> Any:
    """Return the WASAPI loopback microphone for the given output device."""
    import soundcard as sc

    speaker = speaker or sc.default_speaker()
    speaker_id = str(speaker.id)
    speaker_name = speaker.name.lower()

    try:
        return sc.get_microphone(id=speaker_id, include_loopback=True)
    except Exception:
        pass

    for mic in sc.all_microphones(include_loopback=True):
        if not getattr(mic, "isloopback", False):
            continue
        mic_name = mic.name.lower()
        if str(mic.id) == speaker_id or speaker_name in mic_name:
            return mic

    loopbacks = list_loopback_microphones()
    if loopbacks:
        return loopbacks[0]

    raise RuntimeError(
        f"No se encontró dispositivo loopback WASAPI para la salida '{speaker.name}'. "
        "Compruebe el dispositivo de salida predeterminado en Windows."
    )
