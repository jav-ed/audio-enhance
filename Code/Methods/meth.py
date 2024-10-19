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

from pymediainfo import MediaInfo

# ---------------------------------------------------------------------------- #
from Repos.DeepFilterNet.DeepFilterNet.df.enhance import enhance, init_df, load_audio, save_audio, resample
 
from Repos.DeepFilterNet.DeepFilterNet.df.utils import download_file

# ---------------------------------------------------------------------------- #
from Code.Helper import a_Stereo as h_a
# ---------------------------------------------------------------------------- #

def remove_noise(audio_clip,
                  model,
                  df_state,
                  sample_rate):
    
    
    # convert to torch tensor
    # audio clip: (samples, channels)
    # torch audio: (channels, samples)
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
    orig_dtype,
    b_delete_orig_vids

    ):
    
    """
    note that vlc media player is not able to detect the metadata properly. however, other player are capable of doing that. you can also use mediainfo filename.mkv to check that
    
    kdenlive is also abel to detect the proper metadata
    """
    
    # works fine, vlc media detecs mono
    # h_a.save_audio_scipy("test.wav", orig_sample_rate, enhanced_audio, orig_dtype)
    
    # audio data in int format
    mod_aud_int_format = h_a.denormalize_audio_data(enhanced_audio, orig_dtype)

    # Determine the FFmpeg format string based on the data type
    if orig_dtype == np.int32:
        fmt = 's32le'
    elif orig_dtype == np.int16:
        fmt = 's16le'
    elif orig_dtype == np.float32:
        fmt = 'f32le'
    else:
        raise ValueError(f"Unsupported data type for FFmpeg: {orig_dtype}")
        
    command = [
    'ffmpeg',
    
    # this param does not work
    '-y',  # Overwrite output files without asking 
    
    # first input, defines the orignal video and audio
    # 0:v, 0:a
    '-i', str(original_video_path),  # Input video file
    
    # Prepare FFmpeg for incoming audio - These lines are for the stdin (modified audio), not the original audio
    '-f', fmt,  # Set input format based on original dtype
    '-ar', str(orig_sample_rate),  # Set the audio sample rate
    
    # becomes the second input 1:a - only audio
    # note input order are used for mapping for the output
    '-i', '-',  # Read audio from stdin
    
    '-map', '0:v',  # Map video from the first input (original video)
    # '-map', '1:a',  # Map audio from the second input (enhanced audio)
    ] 
        
    # keep only the modifed version
    if b_only_improved_audio:
        command.extend([
            '-map', '1:a',  # Map only the enhanced audio
            '-c:a', audio_format,  # Use the specified audio codec for the enhanced audio
            '-ac', str(mod_aud_int_format.shape[1]),  # Set number of audio channels
            
            '-channel_layout', 'mono' if mod_aud_int_format.shape[1] == 1 else 'stereo',  # Explicitly set channel layout
            '-metadata:s:a:0', f'title=Enhanced Audio',  # Add metadata to identify the audio stream
        ])
        
    # keep both versions
    else:
        command.extend([
            '-map', '1:a',  # Map the enhanced audio in the first track
            '-map', '0:a',  # Map the original audio in the second track
            
            # the order above decides which index to chose 0 = the version that was defined above as first
            '-c:a:0', audio_format,  # Codec for the enhanced version
            '-c:a:1', 'copy',  # Codec for the original version
            
            '-ac:a:0', str(mod_aud_int_format.shape[1]),  # Set number of channels for enhanced audio
            '-channel_layout:a:0', 'mono' if mod_aud_int_format.shape[1] == 1 else 'stereo',  # Explicitly set channel layout for enhanced audio
            
            '-metadata:s:a:0', f'title=Enhanced Audio',  # Add metadata to identify the enhanced audio stream
            
            '-metadata:s:a:1', f'title=Original Audio',  # Add metadata to identify the original audio stream
        
        ])

        
    command.extend([
        '-c:v', 'copy',  # Copy the video stream as is
        str(output_video_path)  # Output video file
    ])   
    
    suc_info = False
    
   # Convert audio data to bytes
    audio_bytes = mod_aud_int_format.tobytes()

    try:
        # Use context manager to ensure proper resource handling
        with subprocess.Popen(
            command, 
            stdin=subprocess.PIPE, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE) as process:
            
            # Write audio data to FFmpeg's stdin
            stdout, stderr = process.communicate(input=audio_bytes)

            # Check for errors
            if process.returncode == 0:
                print("\nVideo and audio have been successfully merged into:", output_video_path)
                return True
            else:
                print("Failed to merge video and audio. FFmpeg error:", stderr.decode())
                return False

    except Exception as e:
        print("An error occurred:", e)
        return False

    finally:
        # Optionally, remove the original video file if the operation was successful
        if 'process' in locals() and process.returncode == 0 and Path(original_video_path).exists():
            if b_delete_orig_vids:
                Path(original_video_path).unlink()
                
            # print("done")
                
                
                
                
# ============================================================================ #
# ========================== is_variable_frame_rate ========================== #
# ============================================================================ #
def is_variable_frame_rate(file_path: Path) -> bool:

    media_info = MediaInfo.parse(file_path)

    # Find the video track
    video_track = next((track for track in media_info.tracks if track.track_type == 'Video'), None)

    if not video_track:
        raise ValueError("No video track found in the file")

    # Check for VFR indicators
    frame_rate_mode = video_track.frame_rate_mode
    frame_rate = video_track.frame_rate
    frame_rate_original = video_track.original_frame_rate

    # Get duration (in milliseconds)
    duration_ms = video_track.duration
    duration_s = int(duration_ms / 1000)
    
    long_duration = 10 # min
    long_duration_s = long_duration * 60
    
    dur_5_min = 5 *60
    
    b_long_vid_10 = False
    b_long_vid_5 = False
    
    def format_duration(seconds):
        minutes, seconds = divmod(seconds, 60)
        return f"{minutes} minutes and {seconds} seconds"

    if duration_s >= long_duration_s:
        print(f"\nThe video: {file_path.name} is quite long: {format_duration(duration_s)}")
        
        b_long_vid_10 = True
        
    elif duration_s >= dur_5_min:
        print(f"\nThe video: {file_path.name} is longer than 5 min: {format_duration(duration_s)}")
        
        b_long_vid_5 = True

    
    if frame_rate_mode == 'VFR':
        return True, b_long_vid_10, b_long_vid_5
    elif frame_rate_mode == "CFR":
        return False, b_long_vid_10, b_long_vid_5