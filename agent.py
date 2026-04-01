import os
from langchain.agents import initialize_agent, Tool, AgentType
from langchain_groq import ChatGroq
# Import all our custom tools
from my_tools import separate_audio, download_youtube, get_lyrics

# --- PART 1: THE BRAIN (Groq Cloud) ---
api_key = os.environ.get("GROQ_API_KEY")
if not api_key:
    raise ValueError("❌ Error: GROQ_API_KEY is missing.")

print("☁️  Connecting to Groq (Llama 3.3)...")
llm = ChatGroq(
    temperature=0, 
    model_name="llama-3.3-70b-versatile", 
    api_key=api_key
)

# --- PART 2: THE TOOLS ---

# Tool 1: YouTube
youtube_tool = Tool(
    name="YouTube Downloader",
    func=download_youtube,
    description="Use this tool when the user provides a link. It returns the filename 'downloaded_song.mp3'."
)

# Tool 2: Demucs Separator
separator_tool = Tool(
    name="Music Separator",
    func=separate_audio,
    description="Use this when you have an MP3 file. It splits it. IMPORTANT: The vocals will be saved to 'output/htdemucs/SONG_NAME/vocals.wav'."
)

# Tool 3: Whisper Transcriber
lyrics_tool = Tool(
    name="Lyrics Transcriber",
    func=get_lyrics,
    description="Use this tool to extract text/lyrics. You must provide the path to the VOCAL file (e.g., 'output/htdemucs/downloaded_song/vocals.wav'), not the full song."
)

# Combine them all
tools = [youtube_tool, separator_tool, lyrics_tool]

# --- PART 3: THE AGENT ---
print("🤖 Initializing Agent with Multi-Step Reasoning...")
agent = initialize_agent(
    tools, 
    llm, 
    agent=AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION, 
    verbose=True, 
    handle_parsing_errors=True
)

# --- PART 4: THE INTERFACE (Updated!) ---
print("\n" + "="*50)
print("🤖  MUSIC AGENT v1.0")
print("="*50)
print("I can help you with:")
print("  1. ⬇️  Downloading music from YouTube")
print("  2. ✂️  Separating Vocals & Instrumentals")
print("  3. 📝  Transcribing Lyrics from audio")
print("Type 'exit' to quit.")
print("="*50)

while True:
    user_input = input("\n🗣️  You: ")
    
    if user_input.lower() == "exit":
        print("👋 Goodbye!")
        break
        
    try:
        agent.run(user_input)
    except Exception as e:
        print(f"❌ Error: {e}")
