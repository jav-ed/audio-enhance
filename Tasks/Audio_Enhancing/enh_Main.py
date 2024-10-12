"""Denoise audio with DeepFilterNet"""

# only use cpu, cuda out of memory issue
import os
os.environ["CUDA_VISIBLE_DEVICES"] = ""


# pyav allows to make use of ffmpeg with python
import av
import numpy as np

# ---------------------------------------------------------------------------- #
from pathlib import Path
import sys
cwd = Path.cwd()
sys.path.append(str(cwd))

deep_Filter_Repo = cwd / "Repos/DeepFilterNet"
sys.path.append(str(deep_Filter_Repo))

# deep_Filter_Repo = cwd / "Repos/DeepFilterNet/DeepFilterNet/df"
# sys.path.append(str(deep_Filter_Repo))
# ---------------------------------------------------------------------------- #
from Repos.DeepFilterNet.DeepFilterNet.df.enhance import enhance, init_df, load_audio, save_audio
 
from Repos.DeepFilterNet.DeepFilterNet.df.utils import download_file
# ---------------------------------------------------------------------------- #

from Methods import meth

# if you want to extract the audio as seperate files
# can be left to False
b_extract_audio = False

# remux to mkv to inshallah resolve issues caused by mp4 recordings (s10+, s24+)
# leave it as true
b_remux_2_mkv = True

# experince has shown that the denoised audio is quite good - thus, we can inshallah remove the orginal audio track completely
b_only_improved_audio = True

suc_info_coll = []

# vid_fold = "/home/jav/Videos/3_Ct_Video"
vid_fold = "/home/jav/Videos/3_Ct_Video/Test"
vid_fold = Path(vid_fold)

if b_extract_audio:
    # check if the folder exists -> find a folder name that is free
    aud_mod_dir = meth.find_available_dir(vid_fold, "Aud_Mod")

    # create the folder
    aud_mod_dir.mkdir(parents=True, exist_ok=True)

    
# List of common video file extensions
video_extensions = ['.mp4', '.mkv', '.avi', '.mov', '.flv', '.wmv']

# Load default audio denoising model (deepfilternet)
model, df_state, _ = init_df()
    
# Iterate through all files in the directory and filter for video files
# iterdir remains at the given level of the path -> not entering any subfolders, but if folders are in the current level, they are found
for video_file in vid_fold.iterdir():
    
    # if current file is a video file with a supported video file extension
    if meth.is_video_file(video_file, video_extensions):
        
        container = av.open(str(video_file))
        
        # get the audio file
        audio_streams = container.streams.get(audio=0)[0]
        audio_format = audio_streams.codec_context.name
        
        if not audio_streams:
            raise ValueError("No audio streams found in the video file")
        
            
        # Convert PyAV frame to NumPy array
        # The array shape is (channels, samples), and data type is usually int16 or float32
        audio_frames = [frame.to_ndarray() for frame in container.decode(audio_streams)]
                
        # Concatenate all frames to get a single NumPy array
        audio_data_av = np.concatenate(audio_frames, axis=1).T 

        # get sample ratio of video before using moviepy
        sample_rate = meth.get_audio_sample_rate(video_file)
        
        # Enhance audio in torch format
        enhanced_audio = meth.enhance_audio(
            audio_data_av,
            model,
            df_state,
            sample_rate)
        
        # Define the output file path --> keep the same file extension -> only modify the stem, that is the actual file name
        output_fold =vid_fold / "1_Edit"
        output_fold.mkdir(parents=True, exist_ok=True)
        
        
        if b_remux_2_mkv:
            output_file_path =output_fold /f"{video_file.stem}.mkv"
        else:
            output_file_path =output_fold /f"{video_file.name}"
        
        suc_info = meth.add_enhanced_audio_to_video(
            original_video_path=video_file,
            enhanced_audio=enhanced_audio,
            output_video_path=output_file_path,
            orig_sample_rate=sample_rate,
            b_only_improved_audio = b_only_improved_audio,
            audio_format = audio_format
        )
        
        
        suc_info_coll.append(suc_info)
        
        # free space -> otherwise maybe out of cuda memory
        del enhanced_audio
        
        # just make sure the lock is opened again
        container.close()
        
# ---------------------------------------------------------------------------- #
if all(suc_info_coll):
    print("\n\n\nalhamdulillah, everything went fine")
    
else:
    print("\n\n\nastagfirullah, something went wrong")