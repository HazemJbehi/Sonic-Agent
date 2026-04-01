import subprocess
import os
import shutil

def separate_audio(file_path):
    """
    Takes a music file path, separates it using Demucs, 
    and returns the paths to the new files.
    """
    print(f"🎧 Agent is analyzing: {file_path}")
    print("⏳ Separation in progress... (This uses your CPU/GPU, please wait)")

    # The Demucs Command
    # -n htdemucs: The high quality model
    # --two-stems=vocals: Splits into 2 files (Vocals vs Everything Else)
    # -o ./output: Save results in an 'output' folder
    command = [
        "demucs", 
        "-n", "htdemucs", 
        "--two-stems=vocals", 
        "-o", "./output",
        file_path
    ]

    try:
        # Run the command
        subprocess.run(command, check=True)
        
        # Demucs saves files in a nested structure: output/htdemucs/song_name/vocals.wav
        # Let's find the song name (filename without extension)
        song_name = os.path.splitext(os.path.basename(file_path))[0]
        
        target_folder = os.path.join("output", "htdemucs", song_name)
        
        return f"✅ Done! Files are located in: {target_folder}"

    except subprocess.CalledProcessError as e:
        return f"❌ Error occurred: {str(e)}"

# --- Simple Test Block ---
if __name__ == "__main__":
    # Check if our test file exists
    if os.path.exists("test_song.mp3"):
        result = separate_audio("test_song.mp3")
        print(result)
    else:
        print("⚠️ Please put a file named 'test_song.mp3' in this folder to test.")
