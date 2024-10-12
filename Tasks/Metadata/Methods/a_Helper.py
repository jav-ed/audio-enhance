
import subprocess
import json


def get_ffprobe_fps(input_file):
    cmd = [
        'ffprobe',
        '-v', 'error',
        '-select_streams', 'v:0',
        '-count_packets',
        '-show_entries', 'stream=r_frame_rate,nb_read_packets',
        '-of', 'json',
        input_file
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(result.stdout)
    stream = data['streams'][0]
    r_frame_rate = stream['r_frame_rate']
    nb_frames = int(stream['nb_read_packets'])
    
    # Calculate average frame rate
    num, den = map(int, r_frame_rate.split('/'))
    avg_fps = num / den
    
    return f"{avg_fps:.3f} (from {nb_frames} frames)"

def remux_to_mkv(input_file, output_file):
    cmd = [
        'ffmpeg',
        '-i', input_file,
        '-c', 'copy',
        '-map', '0',
        output_file
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"Remuxing completed: {output_file}")
    except subprocess.CalledProcessError as e:
        print(f"An error occurred: {e.stderr}")

def get_mediainfo(file_path):
    cmd = ['mediainfo', file_path]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stdout
