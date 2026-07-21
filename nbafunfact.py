import requests
from datetime import date
from balldontlie import BalldontlieAPI
import time
# from google import genai
from groq import Groq
# tts
import torch
import soundfile as sf
from qwen_tts import Qwen3TTSModel
# for the video editing
from yt_dlp import YoutubeDL
# movie editing portion:
from moviepy import VideoFileClip, TextClip, CompositeVideoClip, AudioFileClip, vfx
from upload_video import upload_video
from dotenv import load_dotenv
import os
import yt_dlp

# balldont lie api and groq api's
load_dotenv()
key = os.getenv("BALLDONTLIE_KEY")
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

today = date.today()

# array of all dates from start year to now
all_dates = []

if today.month >= 10 or today.month < 6:
    for i in range(today.year - 1950 + 1):
        try:
            year = 1950 + i
            historical_date = (f"{year}-{today.month:02d}-{today.day:02d}")
            all_dates.append(historical_date)
        except ValueError:
            # will skip feb 29 for non leap years
            continue

# will get the wnba dates
else:
    for i in range(today.year - 1997 + 1):
        try:
            year = 1997 + i
            historical_date = (f"{year}-{today.month:02d}-{today.day:02d}")
            all_dates.append(historical_date)
        except ValueError:
            # will skip feb 29 for non leap years
            continue

# handle filtering logic to only retrieve games on today in any year, and then 
header = {
    "Authorization": key
}

# will story the ids of all the games played today
all_games_today = []
# nba data
if today.month >= 10 or today.month < 6:
    for day in all_dates:
        sleep_time = 1
        response = requests.get(f"https://api.balldontlie.io/v1/games?dates[]={day}", headers=header)
        while response.status_code == 429:
            time.sleep(sleep_time)
            response = requests.get(f"https://api.balldontlie.io/v1/games?dates[]={day}", headers=header)
        
        if response.status_code == 200:
            data = response.json().get('data')
            if(len(data) != 0):
                for i in data:
                    all_games_today.append(i['id'])

        else:
            # 429 is a rate limit issue, so we want to check for those. 
            print(f"{i} failed with status {response.status_code}")
            continue

# wnba games
else: 
    for day in all_dates:
        sleep_time = 1
        response = requests.get(f"https://api.balldontlie.io/wnba/v1/games?dates[]={day}", headers=header)
        while response.status_code == 429:
            time.sleep(sleep_time)
            response = requests.get(f"https://api.balldontlie.io/wnba/v1/games?dates[]={day}", headers=header)
        
        if response.status_code == 200:
            data = response.json().get('data')
            if(len(data) != 0):
                for i in data:
                   all_games_today.append({
                    'id': i['id'],
                    'date': i['date'],
                    'home_team_id': i['home_team']['id'],
                    'visitor_team_id': i['visitor_team']['id'],
                    'home_score': i['home_score'],
                    'away_score': i['away_score']
                })

        else:
            # 429 is a rate limit issue, so we want to check for those. 
            print(f"{i} failed with status {response.status_code}")
            continue


# all team id's
team_ids = {}
if today.month >= 10 or today.month < 6:
    visiting_team = requests.get(f"https://api.balldontlie.io/v1/teams", headers=header)
    opponents = visiting_team.json().get('data')  
    for i in opponents:
        team_ids[i['id']] = i['full_name']
else:
    visiting_team = requests.get(f"https://api.balldontlie.io/wnba/v1/teams", headers=header)
    opponents = visiting_team.json().get('data')  
    for i in opponents:
        team_ids[i['id']] = i['full_name']


# need to purchase this api for 10 a month
# data to retrieve from each So get player name, team name, pts, reb, ast
important_data = []
if today.month >= 10 or today.month < 6:
    for game_id in all_games_today:
        response = requests.get(f"https://api.balldontlie.io/v1/stats?game_ids[]={game_id}", headers=header)
        while response.status_code == 429:
            time.sleep(sleep_time)
            response = requests.get(f"https://api.balldontlie.io/v1/stats?game_ids[]={game_id}", headers=header)
        if response.status_code == 200:
            data = response.json().get('data')
            if(len(data) != 0):
                for player_stat in data:
                    player_data ={}
                    player_data['date'] = f"{player_stat['game']['date']}"
                    player_data['player'] = player_stat['player']['first_name'] + ' ' + player_stat['player']['last_name']
                    player_data['team'] = player_stat['team']['full_name']
                    player_data['game_score'] = f"{player_stat['game']['home_team_score']} to {player_stat['game']['visitor_team_score']}"
                    if(player_stat['game']['visitor_team_id'] != player_stat['team']['id']):
                        player_data['opposing team'] = team_ids[player_stat['game']['visitor_team_id']]
                    else:
                        player_data['opposing team'] = team_ids[player_stat['game']['home_team_id']]
                    if player_stat['pts'] == None:
                        player_data['pts'] = 0
                    else:
                        player_data['pts'] = player_stat['pts']
                    player_data['ast'] = player_stat['ast']
                    player_data['reb'] = player_stat['reb']
                    player_data['fg pct'] = player_stat['fg_pct']
                    important_data.append(player_data)
else:
    for game in all_games_today:
        game_data = {}
        game_data['date'] = game['date']
        game_data['home_team'] = team_ids[game['home_team_id']]
        game_data['visiting_team'] = team_ids[game['visitor_team_id']]
        game_data['home_score'] = game['home_score']
        game_data['away_score'] = game['away_score']
        if game['home_score'] > game['away_score']:
            game_data['winners'] = team_ids[game['home_team_id']]
        else:
            game_data['winners'] = team_ids[game['visitor_team_id']]
        important_data.append(game_data)

# sorts data by points usually most interesting stat
if today.month >= 10 or today.month < 6:
    sort_data = sorted(important_data, key=lambda x: x['pts'] if x['pts'] else 0, reverse=True)
else:
    sort_data = sorted(important_data, key=lambda x: x['home_score'] + x['away_score'], reverse=True)

# now retrieve the four most interesting forms of data
interesting_data = []
for i in range(min(4, len(sort_data))):
    interesting_data.append(sort_data[i])

print(f"Total dates checked: {len(all_dates)}")
print(f"Total games found: {len(all_games_today)}")
print(f"Total player stats: {len(important_data)}")
# now make it so it works with the ai wrapper to present it in a fun way
if today.month >= 10 or today.month < 6:
    ai_response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
        {
            "role": "user",
            "content":f"You are a sports content creator going viral on TikTok for NBA content. Pick only ONE player from the data, the one with the most impressive stat line, and write a single script about that player only. Do not write multiple scripts. Using ONLY the data provided, write a script spoken in 20-30 seconds. Do not add any facts, statistics, or context not found in the data. Never use these phrases or similar clichés: 'lightning strike', 'eyes burning', 'you won't believe', 'legendary', 'boom', 'electric', 'chills'. Study these examples of the tone and structure to match: Example 1: 'January 14th, 2026. Devin Booker and the Suns take on the Kings. Thirty-eight points. Fifty-two percent from the field. Eight assists on top of it. Suns walk away with it, 121 to 108. That is not a hot night, that is a takeover.' Example 2: 'March 2nd, 2026. Nikola Jokic and the Nuggets face the Timberwolves. Fourteen points. Fifteen assists. Eleven rebounds. A triple-double, and he barely needed to score. Nuggets get it, 112 to 101. Some players fill the box score. He rewrites it.' Example 3: 'November 20th, 2025. Steph Curry and the Warriors matchup with the Clippers. Twenty-nine points on just fourteen shots. Seventy-one percent from the field. Warriors take it, 115 to 106. He barely had to try, and it still was not close.' Notice how each script picks ONE angle that fits the data and builds around that instead of forcing the same structure every time. Hook with the date first, then build to the standout stat like a reveal, then end with a one-liner that fits that specific story. Deliver it with genuine passion. You are not reading stats, you are telling a story that made you stop scrolling. Let the emotion come through naturally in the words, not through exclamation marks or clichés. Data: {interesting_data}. At the end on a new line return: PLAYER: [name] DATE: [date]"
        }]
    )
else:
    ai_response = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[
    {
        "role": "user",
        "content": f"You are a sports content creator going viral on TikTok for WNBA content. Pick only ONE game from the data, the most interesting one, and write a single script about that game only. Do not write multiple scripts. Using ONLY the data provided, write a script spoken in 20-30 seconds. Do not add any facts, statistics, or context not found in the data. Always mention the winning team by name. Never use these phrases or similar clichés: 'lightning strike', 'eyes burning', 'you won't believe', 'legendary', 'boom', 'electric', 'chills'. Calibrate the tension to the actual margin between home_score and away_score: a large margin should read as a mismatch or takeover, a small margin should read as a nailbiter decided late. Never invent suspense that does not match the score. Study these examples of the tone and structure to match: Example 1 (blowout): 'June 27th, 2026. Indiana Fever host the Los Angeles Sparks. Final: 111 to 87. Twenty-four points. Not a game, a mismatch from tip to buzzer.' Example 2 (close finish): 'June 8th, 2026. Washington Mystics take on the Indiana Fever. Final: 78 to 76. Two points. A game decided in the final possession, and either team could have walked away with it.' Example 3 (large margin, other team framing): 'July 12th, 2026. Las Vegas Aces host the Indiana Fever. Final: 75 to 109. Thirty-four points. Whatever Las Vegas planned for that night, Indiana had other ideas.' Hook with the date first, build tension appropriate to the margin, then drop the final score like a punchline, always name the winning team, then end with a one-liner that fits that specific story. Deliver it with genuine passion. You are not reading stats, you are telling a story that made you stop scrolling. Let the emotion come through naturally in the words, not through exclamation marks or clichés. Data: {interesting_data}. At the end on a new line return: TEAMS: [home_team] vs [visiting_team] DATE: [date]"
    }]
)


print(ai_response.choices[0].message.content)
text = ai_response.choices[0].message.content
final_text = text.replace('‑', ' ').replace('—', ', ').replace('*', '')
lines = final_text.splitlines()
# print(all_dates)

# will be the text to speech portion:
# this will be replaced by eleven lab ai model most likley
model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
    device_map="cpu",
    dtype=torch.float32,
)

script = ' '.join(lines[:-1]).strip()
print(script)
wavs, sr = model.generate_custom_voice(
    text=f"{script}",
    language="English", # Pass `Auto` (or omit) for auto language adaptive; if the target language is known, set it explicitly.
    speaker="aiden",
    instruct="energetic, loud, sports commentator, excited", # Omit if not needed.
)
sf.write("output_custom_voice.wav", wavs[0], sr)
search_query = ''

if today.month >= 10 or today.month < 6:
    for i in interesting_data:
        if i['player'] in lines[-1]:
            search_query = f"NBA {i['player']} {i['team']} vs {i['opposing team']} top moments highlights"
else:
    for game in interesting_data:
        if game['home_team'] in lines[-1] or game['visiting_team'] in lines[-1]:
            search_query = f"WNBA {game['home_team']} vs {game['visiting_team']} {game['date'][:4]} top moments highlights"
            break

ydl_opts = {
    'format': 'mp4',
    'outtmpl': 'highlight.mp4',
    'overwrites': True,
}
# grab small clips from youtue:
URLS = [f"ytsearch1:{search_query}"]
with YoutubeDL(ydl_opts) as ydl:
    ydl.download(URLS)

# edit the video clip to work together
audio = (
    AudioFileClip("output_custom_voice.wav")
)

video = VideoFileClip("highlight.mp4")
target_width = video.h * 9/16

clip = (
    video
    .subclipped(0, audio.duration + 1)
    .with_volume_scaled(0.0)
    .cropped(x_center=video.w/2, width=target_width)
    .resized((1080, 1920))
    .with_effects([vfx.MirrorX()])  # horizontal flip
)

words = script.split(' ')
chunks = [words[i:i+4] for i in range(0, len(words), 4)]
chunk_duration = audio.duration / len(chunks)

# Generate a text clip. You can customize the font, color, etc.
text_clips = []
for i, chunk in enumerate(chunks):
    txt = ' '.join(chunk)
    txt_clip = TextClip(
        font="Arial.ttf",
        text=txt,
        font_size=60,
        color='white',
        stroke_color='black',
        stroke_width=2
    ).with_duration(chunk_duration).with_start(i * chunk_duration).with_position(('center', 1450))
    text_clips.append(txt_clip)

# Overlay the text clip on the first video clip
final_video = CompositeVideoClip([clip] + text_clips).with_audio(audio)
final_video.write_videofile("result.mp4")


# now time to upload the video to youtube. 
if today.month >= 10 or today.month < 6:
    title = f"On This Day in NBA History {today.month}/{today.day} #Shorts"
    tags = ["NBA", "basketball", "history", "shorts", "nbahistory", "nba history"]
else:
    title = f"On This Day in WNBA History {today.month}/{today.day} #Shorts"
    tags = ["WNBA", "basketball", "history", "shorts", "wnbahistory", "wnba history"]

upload_video(
    file_path="result.mp4",
    title=title,
    description=f"{script}\n\n#Shorts #NBA #Basketball #NBAHistory",
    tags=tags,
)
