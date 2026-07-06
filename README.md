# YouTube Downloader

Paste a YouTube link and download the video in the highest available quality.

## Setup

1. **Python 3.8+** required.

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **FFmpeg (optional but recommended)**  
   For best quality, yt-dlp merges the best video and audio streams. That requires FFmpeg:
   - Windows: [ffmpeg.org](https://ffmpeg.org/download.html) or `winget install ffmpeg`
   - Mac: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg` (or your package manager)

   Without FFmpeg, the app still works and downloads the best single-file format.

## Run

```bash
python app.py
```

1. Paste a YouTube URL (e.g. `https://www.youtube.com/watch?v=...` or `https://youtu.be/...`).
2. Choose a folder to save to (default: your Downloads folder).
3. Click **Download (highest quality)**.

Videos are saved as **H.264 video + AAC audio** in an MP4 container so they import correctly in Camtasia and other video editors (many players can play VP9/Opus, but editors often need H.264/AAC). Quality is best available up to 1080p in that format. The log area shows progress and any errors.
