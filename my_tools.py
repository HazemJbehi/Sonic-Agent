import os
import subprocess
import yt_dlp
import shutil
import whisper
import json
import librosa
import numpy as np

# --- HELPER: ENSURE TRACKS FOLDER EXISTS ---
TRACKS_DIR = "tracks"
if not os.path.exists(TRACKS_DIR):
    os.makedirs(TRACKS_DIR)

# --- TOOL 1: THE SEPARATOR (Organized) ---
def separate_audio(file_path):
    print(f"\n🎧 ACTION: Separating vocals for: {file_path}")
    
    if not os.path.exists(file_path):
        return f"Error: File '{file_path}' not found."

    # Determine the folder of the song (e.g., tracks/Song_Name/)
    song_folder = os.path.dirname(file_path)
    
    # Force GPU usage ("cuda")
    command = [
        "demucs", 
        "-n", "htdemucs", 
        "--two-stems=vocals", 
        "-d", "cuda",
        "-o", song_folder, # Save output INSIDE the song's folder
        file_path
    ]

    try:
        # Capture the error output so we can see it
        result = subprocess.run(command, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"DEMUCS CRASH LOG: {result.stderr}") 
            return f"❌ Demucs Crash: {result.stderr[:200]}"

        # Demucs creates a subfolder 'htdemucs/song_name'
        # Let's find where it actually put it
        song_name_only = os.path.splitext(os.path.basename(file_path))[0]
        result_path = os.path.join(song_folder, "htdemucs", song_name_only)
        
        return f"✅ SUCCESS! Files saved in: {result_path}"
        
    except Exception as e:
        return f"❌ Error separating audio: {str(e)}"

# --- TOOL 2: THE YOUTUBE DOWNLOADER (Organized) ---
def download_youtube(link):
    print(f"\n⬇️ ACTION: Downloading from YouTube: {link}")
    
    if "&list=" in link:
        link = link.split("&list=")[0]
    
    # Save to: tracks/Song_Title/Song_Title.mp3
    output_template = f'{TRACKS_DIR}/%(title)s/%(title)s.%(ext)s'
    
    options = {
        'format': 'bestaudio[ext=m4a]/bestaudio', 
        'noplaylist': True,
        'outtmpl': output_template, # <--- THIS CREATES THE SUBFOLDER
        'restrictfilenames': True,  # Removes spaces/weird chars
        'writethumbnail': True, 
        'postprocessors': [
            {'key': 'FFmpegExtractAudio','preferredcodec': 'mp3','preferredquality': '192'},
            {'key': 'FFmpegThumbnailsConvertor','format': 'jpg'}
        ],
        'quiet': True,
        'overwrites': False,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(link, download=True)
            # Calculate the filename exactly as yt-dlp did
            filename = ydl.prepare_filename(info)
            # Change extension to mp3
            final_filename = filename.rsplit(".", 1)[0] + ".mp3"
            return final_filename
    except Exception as e:
        return f"❌ Error downloading: {str(e)}"

# --- TOOL 3: THE LYRICIST (Organized) ---
def get_lyrics(file_path):
    print(f"\n📝 ACTION: Transcribing lyrics from: {file_path}")
    
    if not os.path.exists(file_path):
        return f"❌ Error: File '{file_path}' not found."

    try:
        model = whisper.load_model("base")
        result = model.transcribe(file_path)
        
        # Save JSON in the same folder as the audio
        json_filename = file_path + "_segments.json"
        with open(json_filename, "w", encoding="utf-8") as f:
            json.dump(result["segments"], f)
            
        return f"✅ LYRICS FOUND:\n{result['text'][:100]}...\n(Saved to {json_filename})"
    except Exception as e:
        return f"❌ Error processing lyrics: {str(e)}"

# --- TOOL 4: THE EDITOR (Organized) ---
def trim_audio(query):
    try:
        clean_query = query.replace(",", " ").replace("'", "").replace('"', "")
        parts = clean_query.split()
        
        if len(parts) < 2:
            return "❌ Error: Input must be 'FILENAME START_TIME [END_TIME]'"

        file_path = parts[0]
        start_time = parts[1]
        end_time = parts[2] if len(parts) > 2 else None
        
        print(f"\n✂️ ACTION: Trimming {file_path} starting at {start_time}...")
        
        if not os.path.exists(file_path):
             return f"❌ Error: File '{file_path}' not found."

        # Create a temp file in the same folder
        dir_name = os.path.dirname(file_path)
        base_name = os.path.basename(file_path)
        output_path = os.path.join(dir_name, "trimmed_" + base_name)
        
        command = ["ffmpeg", "-i", file_path, "-ss", start_time]
        if end_time:
            command.extend(["-to", end_time])
        
        command.extend(["-acodec", "libmp3lame", "-q:a", "2", output_path, "-y"])
        
        subprocess.run(command, check=True, stderr=subprocess.DEVNULL)
        shutil.move(output_path, file_path)
        
        return f"✅ Success! Audio cut starting at {start_time}."
    except Exception as e:
        return f"❌ Error trimming: {str(e)}"

# --- TOOL 5: THE ANALYST (BPM) ---
def analyze_track(file_path):
    print(f"\n📊 ACTION: Analyzing rhythm for: {file_path}")
    
    if not os.path.exists(file_path):
        return f"❌ Error: File '{file_path}' not found."

    try:
        y, sr = librosa.load(file_path, duration=60)
        onset_env = librosa.onset.onset_strength(y=y, sr=sr)
        tempo, _ = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr)
        full_duration = librosa.get_duration(path=file_path)
        
        bpm = round(float(tempo))
        minutes = int(full_duration // 60)
        seconds = int(full_duration % 60)
        
        return f"✅ ANALYSIS COMPLETE:\n- BPM (Tempo): {bpm}\n- Duration: {minutes}m {seconds}s"
        
    except Exception as e:
        return f"❌ Error analyzing: {str(e)}"
