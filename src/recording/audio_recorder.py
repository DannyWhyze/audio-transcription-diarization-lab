"""
System audio and microphone recorder module.
"""

import threading
import time

import numpy as np
import soundcard as sc
import soundfile as sf


def get_available_audio_devices() -> dict:
    """Returns lists of available microphone and loopback audio devices."""
    mics = ["Standard-Mikrofon"]
    loopback = ["Standard System-Audio (WASAPI)"]
    try:
        all_mics = sc.all_microphones(include_loopback=False)
        mics_names = [m.name for m in all_mics] if all_mics else []
        all_speakers = sc.all_microphones(include_loopback=True)
        loopback_mics = [m.name for m in all_speakers if m.isloopback]

        mics = ["Standard-Mikrofon"] + mics_names
        loopback = ["Standard System-Audio (WASAPI)"] + loopback_mics
    except Exception:  # noqa: BLE001, S110 - fall back to default device lists if enumeration fails
        pass
    return {"mics": mics, "loopback": loopback}


def _record_device_worker(
    device,
    samplerate,
    chunk_size,
    stop_event,
    output_list,
    is_paused_func=None,
    peak_queue=None,
):
    try:
        with device.recorder(samplerate=samplerate) as mic:
            while not stop_event.is_set():
                data = mic.record(numframes=chunk_size)
                paused = is_paused_func() if is_paused_func else False
                if not paused:
                    output_list.append(data)
                    if peak_queue is not None:
                        peak_queue.append(float(np.max(np.abs(data))))
                else:
                    if peak_queue is not None:
                        peak_queue.append(0.0)
    except Exception as e:  # noqa: BLE001 - a worker thread must not crash the recording
        print(f"Error recording from {device.name}: {e}")


class AudioRecorder:
    def __init__(self, samplerate: int = 48000):
        self.samplerate = samplerate

    def record_system_and_mic(
        self,
        output_path: str,
        mode: str = "both",
        stop_event: threading.Event | None = None,
        is_paused_func=None,
        peak_callback=None,
        mic_name: str | None = None,
        system_name: str | None = None,
    ) -> str:
        """
        Records audio based on mode ("both", "system_only", "mic_only") and saves to output_path.
        Supports external stop_event, pause check callback, and real-time peak_callback (VU meter).
        """
        speaker_frames = []
        mic_frames = []
        chunk_size = self.samplerate // 10
        active_stop_event = stop_event or threading.Event()
        threads = []

        try:
            # Resolve system loopback device
            if mode in ("both", "system_only"):
                if system_name and system_name != "Standard System-Audio (WASAPI)":
                    speakers = sc.all_microphones(include_loopback=True)
                    loopback_mic = next(
                        (s for s in speakers if s.isloopback and s.name == system_name),
                        None,
                    )
                    if not loopback_mic:
                        speaker = sc.default_speaker()
                        loopback_mic = sc.get_microphone(
                            id=speaker.id, include_loopback=True
                        )
                else:
                    speaker = sc.default_speaker()
                    loopback_mic = sc.get_microphone(
                        id=speaker.id, include_loopback=True
                    )
            else:
                loopback_mic = None

            # Resolve microphone device
            if mode in ("both", "mic_only"):
                if mic_name and mic_name != "Standard-Mikrofon":
                    mics = sc.all_microphones(include_loopback=False)
                    default_mic = next((m for m in mics if m.name == mic_name), None)
                    if not default_mic:
                        default_mic = sc.default_microphone()
                else:
                    default_mic = sc.default_microphone()
            else:
                default_mic = None
        except Exception as e:  # noqa: BLE001 - surface any device-resolution error as RuntimeError
            raise RuntimeError(f"Error finding audio devices: {e}")

        spk_peaks, mic_peaks = [], []

        if loopback_mic and mode in ("both", "system_only"):
            print(f"[INFO] System Audio: {loopback_mic.name}")
            t_spk = threading.Thread(
                target=_record_device_worker,
                args=(
                    loopback_mic,
                    self.samplerate,
                    chunk_size,
                    active_stop_event,
                    speaker_frames,
                    is_paused_func,
                    spk_peaks if peak_callback else None,
                ),
            )
            threads.append(t_spk)

        if default_mic and mode in ("both", "mic_only"):
            print(f"[INFO] Microphone:   {default_mic.name}")
            t_mic = threading.Thread(
                target=_record_device_worker,
                args=(
                    default_mic,
                    self.samplerate,
                    chunk_size,
                    active_stop_event,
                    mic_frames,
                    is_paused_func,
                    mic_peaks if peak_callback else None,
                ),
            )
            threads.append(t_mic)

        print(f"[INFO] Recording mode '{mode}'. Saving to: {output_path}")

        for t in threads:
            t.start()

        try:
            while not active_stop_event.is_set():
                time.sleep(0.1)
                if peak_callback:
                    p_spk = spk_peaks.pop(0) if spk_peaks else 0.0
                    p_mic = mic_peaks.pop(0) if mic_peaks else 0.0
                    peak_callback(max(p_spk, p_mic))
        except KeyboardInterrupt:
            print("\n[INFO] Recording stopped by user.")
            active_stop_event.set()

        for t in threads:
            t.join()

        if mode == "both":
            if not speaker_frames or not mic_frames:
                raise RuntimeError("No audio recorded.")
            spk_data = np.concatenate(speaker_frames, axis=0)
            mic_data = np.concatenate(mic_frames, axis=0)
            min_len = min(len(spk_data), len(mic_data))
            spk_data = spk_data[:min_len]
            mic_data = mic_data[:min_len]

            spk_mono = (
                np.mean(spk_data, axis=1, keepdims=True)
                if len(spk_data.shape) > 1
                else spk_data.reshape(-1, 1)
            )
            mic_mono = (
                np.mean(mic_data, axis=1, keepdims=True)
                if len(mic_data.shape) > 1
                else mic_data.reshape(-1, 1)
            )

            mixed = spk_mono + mic_mono
        elif mode == "system_only":
            if not speaker_frames:
                raise RuntimeError("No system audio recorded.")
            spk_data = np.concatenate(speaker_frames, axis=0)
            mixed = (
                np.mean(spk_data, axis=1, keepdims=True)
                if len(spk_data.shape) > 1
                else spk_data.reshape(-1, 1)
            )
        else:  # mic_only
            if not mic_frames:
                raise RuntimeError("No microphone audio recorded.")
            mic_data = np.concatenate(mic_frames, axis=0)
            mixed = (
                np.mean(mic_data, axis=1, keepdims=True)
                if len(mic_data.shape) > 1
                else mic_data.reshape(-1, 1)
            )

        max_val = np.max(np.abs(mixed))
        if max_val > 1.0:
            mixed = mixed / max_val

        sf.write(output_path, mixed, self.samplerate)
        duration_s = len(mixed) / self.samplerate
        print(f"[INFO] Successfully saved {duration_s:.2f}s to: {output_path}")
        return output_path
