# Sonic-Agent
An LLM-powered agent that orchestrates audio engineering tasks (vocals separation, lyric syncing, BPM analysis) using natural language.

## 🚀 How to Run Locally

### Prerequisites
* You need **Docker** and **Docker Compose** installed.
* You need a free API key from [Groq](https://console.groq.com/).

### Installation Steps

1. **Clone the repository:**
   ```bash
   git clone https://github.com/HazemJbehi/Sonic-Agent.git
   cd Sonic-Agent
   ```
2. **Set up your environment variables**
   Rename the provided .env.example file to .env (or create a new .env file).
   Open the .env file and paste your Groq API key:
   GROQ_API_KEY=gsk_your_actual_key_here
   
4. **Build and run the Docker container**
   # This will download the necessary Python environments and PyTorch dependencies
     ```bash
      docker-compose up --build
     ```
6. **Open the app**
   Go to your web browser and navigate to:
   http://localhost:8501

**🧠 How the Architecture Works**
SonicAgent operates on a "Brain, Manager, and Muscle" architecture:
The User types a prompt into the Streamlit Chat.
The Manager (LangChain) sends the prompt to The Brain (Groq LLM) along with a list of available tools.
The LLM determines the required sequence of actions (e.g., Download -> Trim -> Separate -> Transcribe).
LangChain triggers The Muscles (Python Tools) in the background, keeping the user updated via live streaming logs.
Processed files are neatly organized into a tracks/ volume directory and served to the user in the Karaoke Stage tab.

**⚠️ Notes on Performance**
Running AI models like Demucs and Whisper on a CPU is computationally heavy. Processing a 3-minute song may take 4-6 minutes on a standard CPU.
This repository includes Docker configurations optimized for NVIDIA GPU passthrough (CUDA 12.1), which reduces processing time to ~40 seconds.
