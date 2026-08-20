"""
Thread-safe in-app audio playback engine based on sounddevice & soundfile.

Plays audio files through a PortAudio output stream while a streaming
callback reads sample frames from a SoundFile. Unsupported or corrupt
files are rejected by load(), so callers can fall back to the system
media player instead of failing silently.
"""

import threading

import sounddevice as sd
import soundfile as sf

STATE_STOPPED = "stopped"
STATE_PLAYING = "playing"
STATE_PAUSED = "paused"


class AudioPlayerEngine:
    """
    Background playback engine with position tracking, seeking and volume control.

    Thread-safety: the PortAudio callback thread and the calling thread only touch
    shared state (SoundFile, stream, counters) while holding `_lock`. Streams are
    detached from `_stream` under the lock and disposed *after* the lock is
    released, so abort()/close() never wait on a callback that is blocked on the
    lock (which would deadlock).

    Note: the optional `finished_callback` fires from the audio callback thread;
    GUI code should use a poll loop (e.g. `after(100, ...)`) instead.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._sf: sf.SoundFile | None = None
        self._stream: sd.OutputStream | None = None
        self._frames_read = 0
        self._frames_total = 0
        self._volume = 1.0
        self._state = STATE_STOPPED
        self._finished_callback = None

    # -- public API ---------------------------------------------------------

    def load(self, filepath: str) -> bool:
        """Opens an audio file for playback. Returns False for unsupported/corrupt formats."""
        self.close()
        try:
            new_file = sf.SoundFile(filepath)
        except Exception:  # noqa: BLE001 - any open failure means "fall back to the system player"
            return False
        with self._lock:
            self._sf = new_file
            self._frames_total = new_file.frames
            self._frames_read = 0
            self._state = STATE_STOPPED
        return True

    def play(self) -> bool:
        """Starts or resumes playback. Returns True if the stream is now running."""
        stream = None
        with self._lock:
            if self._sf is None:
                return False
            if self._state == STATE_PLAYING:
                return True
            if self._stream is not None:
                # A stream that stopped itself at EOF; dispose it before starting a new one.
                self._dispose_stream(self._stream)
                self._stream = None
            if self._frames_read >= self._frames_total:
                self._frames_read = 0  # replay from the start after EOF
            self._sf.seek(self._frames_read)
            stream = sd.OutputStream(  # may raise PortAudioError (e.g. no audio device)
                samplerate=self._sf.samplerate,
                channels=self._sf.channels,
                dtype="float32",
                callback=self._callback,
            )
            self._stream = stream
            self._state = STATE_PLAYING
        try:
            stream.start()
        except Exception:
            with self._lock:
                if self._stream is stream:
                    self._stream = None
                    self._state = STATE_STOPPED
            self._dispose_stream(stream)
            raise
        return True

    def pause(self) -> None:
        """Pauses playback, keeping the current position."""
        stream = None
        with self._lock:
            if self._state != STATE_PLAYING:
                return
            self._state = STATE_PAUSED
            stream, self._stream = self._stream, None
        self._dispose_stream(stream)

    def stop(self) -> None:
        """Stops playback and rewinds to the start of the file."""
        stream = None
        with self._lock:
            self._state = STATE_STOPPED
            stream, self._stream = self._stream, None
            self._frames_read = 0
        self._dispose_stream(stream)

    def seek(self, position_s: float) -> None:
        """Jumps to the given position in seconds, clamped to the file duration."""
        stream = None
        with self._lock:
            if self._sf is None:
                return
            max_position = self._frames_total / self._sf.samplerate
            position = max(0.0, min(position_s, max_position))
            frame = round(position * self._sf.samplerate)
            self._frames_read = frame
            if self._state == STATE_PLAYING:
                # Restart the stream so it continues from the new position.
                self._state = STATE_STOPPED
                stream, self._stream = self._stream, None
            self._sf.seek(frame)
        self._dispose_stream(stream)
        if stream is not None:
            self.play()

    def set_volume(self, volume: float) -> None:
        """Sets the output volume multiplier, clamped to the range 0.0 - 1.0."""
        with self._lock:
            self._volume = max(0.0, min(1.0, float(volume)))

    def get_position_s(self) -> float:
        """Returns the current playback position in seconds (0.0 when unloaded)."""
        with self._lock:
            if self._sf is None:
                return 0.0
            return self._frames_read / self._sf.samplerate

    def get_duration_s(self) -> float:
        """Returns the loaded file duration in seconds (0.0 when unloaded)."""
        with self._lock:
            if self._sf is None:
                return 0.0
            return self._frames_total / self._sf.samplerate

    def is_playing(self) -> bool:
        """Returns True while audio is streaming."""
        with self._lock:
            return self._state == STATE_PLAYING

    def is_loaded(self) -> bool:
        """Returns True when an audio file is currently open."""
        with self._lock:
            return self._sf is not None

    def close(self) -> None:
        """Stops playback and closes the file handle (releases Windows file locks)."""
        stream, file = None, None
        with self._lock:
            self._state = STATE_STOPPED
            stream, self._stream = self._stream, None
            file, self._sf = self._sf, None
            self._frames_read = 0
            self._frames_total = 0
        self._dispose_stream(stream)
        if file is not None:
            file.close()

    # -- configuration ------------------------------------------------------

    @property
    def finished_callback(self):
        """Optional callable invoked once when playback reaches EOF (audio thread)."""
        with self._lock:
            return self._finished_callback

    @finished_callback.setter
    def finished_callback(self, callback):
        with self._lock:
            self._finished_callback = callback

    # -- internals ----------------------------------------------------------

    def _callback(self, outdata, frames, time_info, status):
        """PortAudio callback: fills the output buffer from the file, applies volume."""
        finished = None
        eof = False
        with self._lock:
            if self._state != STATE_PLAYING or self._sf is None:
                outdata.fill(0)
                return
            data = self._sf.read(frames, dtype="float32", always_2d=True)
            n = data.shape[0]
            outdata[:n] = data * self._volume
            if n < frames:
                outdata[n:].fill(0)
                self._frames_read += n
                self._state = STATE_STOPPED
                finished = self._finished_callback
                eof = True
            else:
                self._frames_read += frames
        if finished is not None:
            finished()
        if eof:
            raise sd.CallbackStop

    @staticmethod
    def _dispose_stream(stream) -> None:
        """Aborts and closes a detached stream; must never run while its callback runs."""
        if stream is None:
            return
        try:
            stream.abort()
        except Exception:  # noqa: BLE001, S110 - disposal must never raise
            pass
        try:
            stream.close()
        except Exception:  # noqa: BLE001, S110 - disposal must never raise
            pass
