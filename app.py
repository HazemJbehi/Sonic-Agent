import streamlit as st
import os
import shutil
import glob
import json
import base64
import requests
import threading
import time
from streamlit_lottie import st_lottie
from streamlit_option_menu import option_menu
from langchain.agents import initialize_agent, Tool, AgentType
from langchain_groq import ChatGroq
from langchain_core.callbacks import BaseCallbackHandler
from streamlit.runtime.scriptrunner import add_script_run_ctx 
from my_tools import separate_audio, download_youtube, get_lyrics, trim_audio, analyze_track

# --- PAGE CONFIG ---
st.set_page_config(page_title="SonicAgent Pro", page_icon="🎵", layout="wide")

# --- CUSTOM CALLBACK ---
class MemoryCallbackHandler(BaseCallbackHandler):
    def __init__(self):
        self.logs = []
    def on_tool_start(self, serialized, input_str, **kwargs):
        self.logs.append(f"🛠️ **{serialized['name']}** started...")
        st.session_state.agent_logs = self.logs
    def on_tool_end(self, output, **kwargs):
        self.logs.append(f"✅ Done.") 
        st.session_state.agent_logs = self.logs
    def on_agent_finish(self, finish, **kwargs):
        self.logs.append(f"🤖 **Task Complete!**")
        st.session_state.agent_logs = self.logs
        st.session_state.is_working = False

# --- BACKGROUND WORKER ---
def run_agent_background(prompt, api_key):
    try:
        llm = ChatGroq(temperature=0, model_name="llama-3.3-70b-versatile", api_key=api_key)
        tools = [
            Tool(name="YouTube Downloader", func=download_youtube, description="Downloads audio/cover."),
            Tool(name="Music Separator", func=separate_audio, description="Splits vocals."),
            Tool(name="Lyrics Transcriber", func=get_lyrics, description="Extracts timestamped lyrics."),
            Tool(name="Audio Trimmer", func=trim_audio, description="Cuts audio. Input: 'FILENAME START END' NO COMMAS."),
            Tool(name="Music Analyst", func=analyze_track, description="Finds BPM.")
        ]
        agent = initialize_agent(tools, llm, agent=AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION, handle_parsing_errors=True)
        handler = MemoryCallbackHandler()
        agent.run(prompt, callbacks=[handler])
    except Exception as e:
        st.session_state.agent_logs.append(f"❌ Error: {str(e)}")
        st.session_state.is_working = False

# --- SESSION STATE ---
if "agent_logs" not in st.session_state: st.session_state.agent_logs = []
if "is_working" not in st.session_state: st.session_state.is_working = False
if "messages" not in st.session_state: st.session_state.messages = [{"role": "assistant", "content": "Ready to mix! Drop a YouTube link."}]

# --- HELPER FUNCTIONS ---
def safe_reset_workspace():
    """Deletes generated files but PROTECTS system files."""
    # 1. Clean Root Files (Old Mess)
    protected_files = ["requirements.txt", "Dockerfile", "docker-compose.yml", ".env", "app.py", "agent.py", "my_tools.py", "separator.py"]
    for f in glob.glob("*.*"):
        if f.endswith(('.mp3', '.jpg', '.jpeg', '.webp', '.png', '.txt', '.json')):
            if f in protected_files: continue
            try: os.remove(f)
            except: pass
    
    # 2. Clean Tracks Folder
    if os.path.exists("tracks"):
        shutil.rmtree("tracks", ignore_errors=True)
        os.makedirs("tracks") # Recreate empty folder
    
    # 3. Clean Output Folder
    if os.path.exists("output"): 
        shutil.rmtree("output", ignore_errors=True)
        
    st.toast("Library Cleared! System files safe.")
    time.sleep(1)
    st.rerun()

def load_lottiefile(filepath: str):
    try:
        with open(filepath, "r") as f: return json.load(f)
    except: return None

lottie_music = load_lottiefile("music_anim.json")
lottie_robot = load_lottiefile("robot_anim.json")

def get_audio_base64(file_path):
    with open(file_path, "rb") as f: data = f.read()
    return base64.b64encode(data).decode()

def create_karaoke_player(audio_path, json_path):
    with open(json_path, "r") as f: segments = json.load(f)
    b64_audio = get_audio_base64(audio_path)
    html = f"""
    <!DOCTYPE html><html><head><style>
        body {{ background: #0e1117; margin: 0; padding: 0; font-family: sans-serif; overflow: hidden; display: flex; flex-direction: column; height: 450px; }}
        #player-container {{ background: #1E1E1E; padding: 15px; border-bottom: 2px solid #333; z-index: 10; box-shadow: 0 4px 6px rgba(0,0,0,0.3); }}
        audio {{ width: 100%; outline: none; height: 40px; }}
        #lyrics-container {{ background: #000; padding: 30px 20px; overflow-y: auto; flex-grow: 1; text-align: center; scroll-behavior: smooth; }}
        .lyric-line {{ padding: 12px; margin: 8px 0; color: #555; transition: all 0.3s ease; font-size: 18px; border-radius: 8px; cursor: pointer; }}
        .active-line {{ color: #00FFCC; background: rgba(0, 255, 204, 0.1); font-size: 26px; font-weight: bold; transform: scale(1.05); text-shadow: 0 0 15px rgba(0,255,204,0.6); }}
        #lyrics-container::-webkit-scrollbar {{ width: 8px; }}
        #lyrics-container::-webkit-scrollbar-thumb {{ background: #333; border-radius: 4px; }}
    </style></head><body>
    <div id="player-container"><audio id="player" controls controlsList="nodownload"><source src="data:audio/mp3;base64,{b64_audio}" type="audio/mp3"></audio></div>
    <div id="lyrics-container">{''.join([f'<div class="lyric-line" id="line-{i}" data-start="{s["start"]}" data-end="{s["end"]}">{s["text"]}</div>' for i, s in enumerate(segments)])}</div>
    <script>
        const player = document.getElementById('player'); const container = document.getElementById('lyrics-container'); const lines = document.querySelectorAll('.lyric-line'); let activeLine = null;
        lines.forEach(line => {{ line.addEventListener('click', () => {{ player.currentTime = parseFloat(line.getAttribute('data-start')); player.play(); }}); }});
        player.ontimeupdate = function() {{
            const time = player.currentTime; let currentLine = null;
            for (let i = 0; i < lines.length; i++) {{ const start = parseFloat(lines[i].getAttribute('data-start')); const end = parseFloat(lines[i].getAttribute('data-end')); if (time >= start && time <= end) {{ currentLine = lines[i]; break; }} }}
            if (currentLine && currentLine !== activeLine) {{ if (activeLine) activeLine.classList.remove('active-line'); currentLine.classList.add('active-line'); activeLine = currentLine; const containerHeight = container.clientHeight; const lineTop = currentLine.offsetTop; const lineHeight = currentLine.clientHeight; const scrollPos = lineTop - (containerHeight / 2) + (lineHeight / 2); container.scrollTo({{ top: scrollPos, behavior: 'smooth' }}); }}
        }};
    </script></body></html>"""
    return html

def scan_library():
    songs = {}
    
    # 1. Look in the 'tracks' folder (The new clean way)
    if os.path.exists("tracks"):
        # Iterate over each song folder inside tracks/
        song_folders = [f.path for f in os.scandir("tracks") if f.is_dir()]
        
        for folder in song_folders:
            base_name = os.path.basename(folder) # "Song_Name"
            
            # Init empty
            songs[base_name] = {"original": None, "cover": None, "vocals": None, "instrumental": None, "json_lyrics": None}
            
            # Find Main MP3
            mp3_path = os.path.join(folder, f"{base_name}.mp3")
            if os.path.exists(mp3_path):
                songs[base_name]["original"] = mp3_path
            else:
                continue # Skip invalid folders
                
            # Find Cover
            for ext in ["jpg", "jpeg", "webp", "png"]:
                cover_path = os.path.join(folder, f"{base_name}.{ext}")
                if os.path.exists(cover_path):
                    songs[base_name]["cover"] = cover_path
                    break
            
            # Find Vocals/Instrumental (Inside htdemucs subdir)
            demucs_path = os.path.join(folder, "htdemucs", base_name)
            if os.path.exists(demucs_path):
                if os.path.exists(f"{demucs_path}/vocals.wav"): songs[base_name]["vocals"] = f"{demucs_path}/vocals.wav"
                if os.path.exists(f"{demucs_path}/no_vocals.wav"): songs[base_name]["instrumental"] = f"{demucs_path}/no_vocals.wav"
            
            # Find Lyrics (Check root of song folder, then htdemucs)
            possible_jsons = [
                os.path.join(folder, f"{base_name}.mp3_segments.json"),
                os.path.join(demucs_path, "vocals.wav_segments.json")
            ]
            for j_path in possible_jsons:
                if os.path.exists(j_path): songs[base_name]["json_lyrics"] = j_path; break

    return songs

# --- SIDEBAR NAV ---
with st.sidebar:
    if lottie_robot: st_lottie(lottie_robot, height=150, key="robot")
    else: st.markdown("# 🤖 SonicAgent")
    
    selected_tab = option_menu("Menu", ["Studio Chat", "Karaoke Stage", "Settings"], icons=['chat-text-fill', 'mic-fill', 'gear-fill'], menu_icon="cast", default_index=0)
    
    st.divider()
    if st.session_state.is_working:
        st.info("⚙️ **Agent Working...**")
        with st.expander("📝 Live Logs", expanded=True):
            for log in st.session_state.agent_logs[-5:]:
                st.caption(log)
    elif st.session_state.agent_logs:
        with st.expander("✅ Last Task Logs"):
            for log in st.session_state.agent_logs:
                st.caption(log)

# --- MAIN CONTENT ---
if selected_tab == "Settings":
    st.header("⚙️ Configuration")
    api_key = st.text_input("Groq API Key", value=os.environ.get("GROQ_API_KEY", ""), type="password")
    
    if st.button("🗑️ Reset Workspace", use_container_width=True, type="primary"):
        safe_reset_workspace()

elif selected_tab == "Studio Chat":
    col1, col2 = st.columns([1, 4])
    with col1: 
        if lottie_music: st_lottie(lottie_music, height=100)
    with col2: 
        st.title("SonicAgent Studio")
        st.caption("Your Autonomous AI Audio Engineer")

    for msg in st.session_state.messages:
        avatar = "🤖" if msg["role"] == "assistant" else "👤"
        st.chat_message(msg["role"], avatar=avatar).write(msg["content"])
        
    if prompt := st.chat_input("Ex: Download this link...", disabled=st.session_state.is_working):
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.chat_message("user", avatar="👤").write(prompt)
        
        api_key = os.environ.get("GROQ_API_KEY", "")
        if api_key:
            st.session_state.is_working = True
            st.session_state.agent_logs = ["🚀 **Starting...**"]
            
            thread = threading.Thread(target=run_agent_background, args=(prompt, api_key))
            add_script_run_ctx(thread)
            thread.start()
            st.rerun()
        else:
            st.error("⚠️ API Key Missing!")

elif selected_tab == "Karaoke Stage":
    st.title("🎤 Karaoke Stage")
    library = scan_library()
    
    if not library:
        st.info("Library empty. Download a song in the Studio Chat!")
    else:
        song_names = list(library.keys())
        selected_song = st.selectbox("💿 Select Track", song_names)
        data = library[selected_song]
        
        with st.container():
            col_art, col_stage = st.columns([1, 2], gap="large")
            with col_art:
                if data["cover"]: st.image(data["cover"], use_container_width=True)
                else: st.markdown('<div style="background:#222;height:300px;display:flex;align-items:center;justify-content:center;border-radius:10px;"><h1>💿</h1></div>', unsafe_allow_html=True)
                st.markdown(f"### {selected_song.replace('_', ' ')}")
            with col_stage:
                mode = st.radio("Output", ["Instrumental (Karaoke)", "Original", "Vocals"], horizontal=True)
                audio_file = None
                if mode == "Original": audio_file = data["original"]
                elif mode == "Instrumental (Karaoke)": audio_file = data["instrumental"]
                elif mode == "Vocals": audio_file = data["vocals"]
                
                if audio_file and os.path.exists(audio_file):
                    if data["json_lyrics"]:
                        st.success("✨ Synced Lyrics Connected")
                        html_code = create_karaoke_player(audio_file, data["json_lyrics"])
                        st.components.v1.html(html_code, height=450)
                    else:
                        st.warning("No Lyrics. Playback Only.")
                        st.audio(audio_file)
                else:
                    st.error(f"⚠️ {mode} track missing.")

# --- GLOBAL REFRESHER ---
if st.session_state.is_working:
    time.sleep(5)
    st.rerun()
