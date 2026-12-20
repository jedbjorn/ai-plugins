---
name: audio
description: Scan raw footage for silent or duplicate tracks, normalize audio for YouTube, preview noise reduction, or review and soften breaths using transcript gaps. Use for soundtrack work on recordings, drafts and Shorts.
---

# Prepare speech and check the mix

Set `P` to the absolute path of `../../tools` relative to the resolved directory containing this SKILL.md. Read [runtime notes](../../runtime.md) first. Use local FFmpeg. For a project, run from
the video folder, use its masked working copy when present and keep previews in `work/`.
Standalone files need no setup. Choose fresh output names and keep the original.

## Inspect recordings locally

For intake, run one scan for the requested files or folder. Reuse its report for the same
collection. Add `--sources-only` at a workspace root to restrict discovery to `source/` folders.

```sh
python "$P"/audio_scan.py scan ../../source --report work/audio.json --json --limit 5
python "$P"/audio_scan.py show work/audio.json --status review --limit 3 --json
python "$P"/audio_scan.py show work/audio.json --id 3
```

If a channel scan already exists, use `audio_scan.py show REPORT --file "path/to/recording.mp4"`
to get one current record by path. For a new scan, read the summary first. Keep the report and FFmpeg logs out of the conversation.
Use `--limit 0` for counts alone or `--offset N` to page through one status. IDs refer to the
current scan. Repeating the scan reuses matching paths, sizes and modification times.
Use `--refresh` if footage was replaced with the same size and timestamp.

- `no_audio` and `silent` need no speech processing. `quiet` means all non-silent tracks peak
  below −50 dBFS. Check the source before boosting a quiet track. Exit 1 means some files
  failed. Inspect their IDs and retry after correcting the problem.
- `ready` means signal was found. Confirm the mic from the recording setup or a sample.
  `selected` counts audio tracks from zero and picks the first of any matching decoded copies.
  `duplicate_audio` does not require separate listening passes. With `choose_track`, compare
  the distinct tracks and pass `--audio-track N`. A joined file containing just the mic uses 0.
- `check_peaks` marks 100 ms blocks peaking near full scale. Check `peak_at` for distortion.
  Use `audio.py analyze FILE --audio-track N` for exact integrated loudness and true peak.

## Preview cleanup

Replace 3 with the current recording ID. Use a new folder. The tool chooses up to 15 seconds
with signal and quieter moments and creates `before.wav` and `after.wav` at the same target.
Override with `--start SECONDS` if a specific passage needs review. For a single unscanned
file, `audio.py process` also supports WAV excerpts with `--start` and `--duration`.

```sh
python "$P"/audio_scan.py preview work/audio.json 3 work/check-3 --cleanup voice
```

- `noise` reduces low rumble and steady noise with a 70 Hz high-pass filter and gentle FFT denoising.
- `breaths` lowers quiet sounds by up to 8 dB. It responds to level, including quiet syllables.
  If endings fade, try `--breath-threshold -42` (default −36 dBFS) or skip the gate.
- `voice` combines both. Keep cleanup off on music or mixed desktop audio unless requested.
- For a confirmed loud inhale, use e.g. `--breath 14.20 14.55` to lower that interval by 12 dB
  with short ramps. Repeat for separate intervals. Times are seconds in the input recording,
  even for excerpts or reordered cuts. Keep the boundaries clear of words.

Listen for lost consonants, fluctuating room tone or a metallic voice. Use the lightest setting
that helps. Report any listening checks you could not perform. Overlapping speakers, echo and
clipped speech may need a different take.

## Review breaths after transcription

For breath work, use the existing 16 kHz mono WAV and matching word timestamps.
Keep the original WAV for cut placement. No transcription rerun or transcript dump is needed.

```sh
python "$P"/audio_gaps.py work/transcript.json work/audio.wav work/breaths --limit 6
```

Listen to `review.wav` if intervals were found. `reel` is the excerpt start in the reel.
`start` and `end` are source seconds for `--breath`. These are sounds between timed words,
possibly clicks or missed speech. Only mark intervals confirmed by listening. If listening is
unavailable, offer the reel and leave these intervals alone.

## Deliver

For a standalone job, use `process` without excerpt flags. WAV gives 24-bit stereo audio.
MP4 copies the first video stream and includes **only the selected audio track** as 48 kHz stereo AAC.
For example, to apply both cleanup filters and the channel's normalization settings, run

```sh
python "$P"/audio.py process recording.mp4 cleaned.mp4 --cleanup voice
```

For a draft, pass the same cleanup flags directly to `cutlist.py check` or `render` and
`vertical.py`. Use the original working copy so cleanup runs once. Record overrides and marked
breaths in the project README. Keep episode timestamps out of the channel profile.

The nearest `channel.json` supplies `audio` defaults. With no settings, `youtube` targets
−14 integrated LUFS and −1.5 dBTP before encoding, with cleanup off. Override with `--loudness`,
`--true-peak` or `--preset off` for cleanup alone. Measure the final encoded mix with `analyze`.
Report the actual loudness and peak, the chosen track and any audible issues. If the peak
overshoots after encoding, lower the peak target and render again from the working source.
