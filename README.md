# NBA/WNBA History Bot
This is an automated pipeline that generates and uploads daily NBA/WNBA history videos to YouTube.

## What it does
- Pulls historical NBA/WNBA games from Ball Don't Lie API for today's date across all years
- Uses Groq AI to generate a hype TikTok-style script about the most interesting game
- Converts the script to speech using Qwen3 TTS
- Downloads a relevant highlight clip from YouTube
- Edits the video with subtitles and audio using moviepy
- Auto uploads to YouTube

## Tech Stack
- Python
- Ball Don't Lie API (NBA/WNBA data)
- Groq API (script generation)
- Qwen3 TTS (text to speech)
- yt-dlp (highlight download)
- moviepy (video editing)
- YouTube Data API v3 (upload)

## Setup
1. Clone the repo
2. Run `pip install -r requirements.txt`
3. Create a `.env` file with your API keys
4. Add your `client_secrets.json` from Google Cloud Console
5. Run `python3 nbafunfact.py`

## Environment Variables
```
BALLDONTLIE_KEY=your_key
GROQ_API_KEY=your_key
```
