import subprocess
import av

import numpy as np
from io import BytesIO
from scipy.io import wavfile

import torch
import torchaudio as ta

import io
import soundfile as sf
from pathlib import Path

# ---------------------------------------------------------------------------- #
from Repos.DeepFilterNet.DeepFilterNet.df.enhance import enhance, init_df, load_audio, save_audio, resample
 
from Repos.DeepFilterNet.DeepFilterNet.df.utils import download_file


def enhance_audio(audio_clip,
                  model,
                  df_state,
                  sample_rate):
    
    
    # convert to torch tensor
    audio = torch.from_numpy(audio_clip.T)
    
    if sample_rate != df_state.sr(): # 48_000
        audio = resample(audio, sample_rate, df_state.sr(),)
    
    # Denoise the audio
    enhanced = enhance(model, df_state, audio)
    
    # Save for listening
    # save_audio("init.wav", audio, df_state.sr())
    # save_audio("enhanced.wav", enhanced, df_state.sr())
    
    return enhanced

def find_available_dir(base_path, dir_name):
    i = 0
    while True:
        if i == 0:
            new_dir = base_path / dir_name
        else:
            new_dir = base_path / f"{dir_name}_{i}"
        if not new_dir.exists():
            return new_dir
        i += 1
        
    


# Function to check if a file has a video extension
def is_video_file(file, video_extensions):
    return any(file.suffix.lower() == ext for ext in video_extensions)

    
    
    
# ============================================================================ #
# =========================== get_audio_sample_rate ========================== #
# ============================================================================ #
def get_audio_sample_rate(video_path):
    container = av.open(str(video_path))
    audio_streams = [s for s in container.streams if s.type == 'audio']
    if audio_streams:
        # Assuming you want the sample rate of the first audio stream
        sample_rate = audio_streams[0].sample_rate
        return sample_rate
    else:
        return "No audio stream found"
    
    
# ============================================================================ #
# ======================= ffmpeg_extract_audio_to_numpy ====================== #
# ============================================================================ #
def ffmpeg_extract_audio_to_numpy(video_path, sample_rate):
    # Construct the FFmpeg command to extract audio in WAV format and pipe to stdout
    command = ['ffmpeg', '-i', str(video_path), '-f', 'wav', '-ar', str(sample_rate) , '-ac', '2', '-']

    # Run the FFmpeg process and capture the stdout (the WAV audio data)
    process = subprocess.Popen(command, 
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    stdout, stderr = process.communicate()

    if process.returncode != 0:
        raise Exception(f"FFmpeg failed with error: {stderr.decode()}")

    # Use a BytesIO buffer as an in-memory file
    audio_buffer = BytesIO(stdout)

    # Read the WAV file from the BytesIO buffer
    sample_rate, audio_data = wavfile.read(audio_buffer)

    return sample_rate, audio_data


# ============================================================================ #
# ======================== add_enhanced_audio_to_video ======================= #
# ============================================================================ #
def add_enhanced_audio_to_video(
    original_video_path, 
    enhanced_audio, 
    output_video_path,
    orig_sample_rate,
    b_only_improved_audio,
    audio_format,

    ):
    
    
        # Ensure tensor is on CPU and convert it to a NumPy array
    if enhanced_audio.is_cuda:
        enhanced_audio = enhanced_audio.cpu()
        
    # sound file expects: n_samples, n_channels --> transpose it
    enhanced_audio_np = enhanced_audio.numpy().T
    
    enhanced_audio_path = Path(f"{original_video_path.parent}/{original_video_path.stem}.{audio_format}")
    
    # Save the enhanced audio
    ta.save(enhanced_audio_path,
            enhanced_audio, 
            orig_sample_rate, 
            )

    command = [
    'ffmpeg',
    
    # this param does not work
    '-y',  # Overwrite output files without asking 
    
    '-i', str(original_video_path),  # Input video file
    '-i', str(enhanced_audio_path),  # Input enhanced audio file
    
    # TODO - might need to be removed - added newly
    # '-thread_queue_size', '8192',  # Add this line with the new value
    
    '-map', '0:v',  # Map video from the first input (original video)
    '-map', '1:a',  # Map audio from the second input (enhanced audio)

    ] 
    
    if not b_only_improved_audio:
        command.extend ([
            '-map', '0:a'   # Also map original audio if keeping both
            ] )


    command.extend([
        '-c:v', 'copy',  # Copy the video stream as is
        '-c:a', 'copy',  # Copy the audio stream as is
        str(output_video_path)  # Output video file
    ])   
    
    suc_info = False
    
    try:
        # Execute the FFmpeg command
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stdout, stderr = process.communicate()

        # Check for errors
        if process.returncode == 0:
            print("Video and audio have been successfully merged into:", output_video_path)
            
            original_video_path.unlink()  # Remove the original video file
            enhanced_audio_path.unlink()  # Remove the enhanced audio file from harddisk
            
            suc_info = True
            
            return suc_info
        else:
            print("Failed to merge video and audio. FFmpeg error:", stderr.decode())
            
            return suc_info

    except Exception as e:
        print("An error occurred:", e)
        return suc_info

    finally:
        # Ensure temporary audio file is removed even if an exception occurs
        if enhanced_audio_path.exists():
            enhanced_audio_path.unlink()