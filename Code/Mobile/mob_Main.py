"""
If videos are recorded with a smartphone this can inshallah be used to modify the audio. tasks like:
1) removing noise
2) highpass 
3) compression
4) normalizaiton
5) limiter
"""

# only use cpu, cuda out of memory issue
import os
os.environ["CUDA_VISIBLE_DEVICES"] = ""

# ---------------------------------------------------------------------------- #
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
from Repos.DeepFilterNet.DeepFilterNet.df.enhance import init_df

# ---------------------------------------------------------------------------- #

from Code.Methods import meth
from Code.Helper import a_Stereo as h_a
from Code.Helper import c_Data as h_data

import Code.Methods.a_Audio_Filter as m_filters

# ---------------------------------------------------------------------------- #


# wheter the audio shall be denoised or not
b_denoise = True 


# experince has shown that the denoised audio is quite good - thus, we can inshallah remove the orginal audio track completely from the final video outcome
b_only_improved_audio = True


# if you want to extract the audio as seperate files
# can be left to False
b_extract_audio = False


# if you want to save in between the denoised verisona as a seperate file
b_save_after_denoise = False

# in case it is desired to see how the stereo recording behave. rode nt1-a is a mono recording device. however, the s24+ records in stereo. in order to see wheter the stereo can be turned into mono, this might be used 
b_compare_mono_stereo = False


# after having done the modifcaitosn the oringal audio files can be deleted
# to be defined thorugh the function call
b_delete_orig_vids = None


# remux to mkv to inshallah resolve issues caused by mp4 recordings (s10+, s24+)
# will be modified automatically depending on the received input video file extension
b_remux_2_mkv = None


def run_mob(vid_fold, 
            b_delete_orig_vids):
    
    vid_fold = Path(vid_fold)
    
    suc_info_coll = []
    
    if b_extract_audio:
        # check if the folder exists -> find a folder name that is free
        aud_mod_dir = meth.find_available_dir(vid_fold, "Aud_Mod")

        # create the folder
        aud_mod_dir.mkdir(parents=True, exist_ok=True)

    
    # get some data
    video_extensions = h_data.video_extensions
    
    # Iterate through all files in the directory and filter for video files
    # iterdir remains at the given level of the path -> not entering any subfolders, but if folders are in the current level, they are found
    for video_file in vid_fold.iterdir():
        
        # if current file is a video file with a supported video file extension
        if meth.is_video_file(video_file, video_extensions):
            
            # wheter multiframe, and video longer than 10 and 5 min
            multi_frame_Rate, b_long_vid_10, b_long_vid_5 = meth.is_variable_frame_rate(video_file)
            
            # when the framerate is variable - case for samsung smartphoen recording, use mkv container
            b_remux_2_mkv = True if multi_frame_Rate else False

            container = av.open(str(video_file))      
            
            # get the audio file
            audio_streams = container.streams.get(audio=0)[0]
            audio_format = audio_streams.codec_context.name
            
            # Bit depth refers to the number of bits used to represent each audio sample. Dynamic range
            bit_depth, format_name, orig_dtype = h_a.get_audio_bit_depth(audio_streams)
            
            if not audio_streams:
                raise ValueError("No audio streams found in the video file")
                
            # Convert PyAV frame to NumPy array
            # The array shape is (channels, samples), and data type is usually int16/ int32 or float32
            audio_frames = [frame.to_ndarray() for frame in container.decode(audio_streams)]
    
                    
            # Concatenate all frames to get a single NumPy array and adapt shape. 
            # now shape: (samples, channels)
            audio_data_av = np.concatenate(audio_frames, axis=1).T 
                
            # get sample ratio of video before using moviepy
            sample_rate = meth.get_audio_sample_rate(video_file)
            
            # Define the output file path --> keep the same file extension -> only modify the stem, that is the actual file name
            output_fold =vid_fold / "1_Edit"
            output_fold.mkdir(parents=True, exist_ok=True)
            
            mono_audio, was_stereo = h_a.ensure_mono(
                audio_data_av,
                b_compare_mono_stereo )
            # --------------------------- denoising -------------------------- #
            if b_denoise:
                
                # Load default audio denoising model (deepfilternet)
                model, df_state, _ = init_df()
                
                # removed noise audio in torch format
                # torch format: (channels, samples)
                noise_removed = meth.remove_noise(
                    mono_audio,
                    model,
                    df_state,
                    sample_rate)
                
                after_noise = noise_removed
            
                # ------------ if desired to save after denoising ------------ #
                if b_save_after_denoise:
                    
                    # Get appropriate file extension
                    audio_extension = h_a.get_audio_extension(audio_format)
                    
                    # scipy can only output to wav
                    output_file_after_denoi =output_fold /f"{video_file.stem}_After_Denoise.wav"
                    
                    # scipy format: (samples, channels)
                    # torch format: (channels, samples)
                    h_a.save_audio_scipy(output_file_after_denoi, sample_rate, noise_removed, orig_dtype)
            
            # --------------------- when noise is not removed -------------------- #
            else:
                after_noise = mono_audio
                
            
            # --------------------------- apply filters -------------------------- #
            # make sure scipy format data is given
            after_noise_scipy = h_a.get_data_scipy_format(after_noise)
            
            final_data = m_filters.apply_audio_filters(
                sample_rate, 
                after_noise_scipy,
                b_long_vid_10, 
                b_long_vid_5)
            # ----------------------
            
            # --------------------------- end filtering -------------------------- #
            
            if b_remux_2_mkv:
                output_file_path =output_fold /f"{video_file.stem}.mkv"
            else:
                output_file_path =output_fold /f"{video_file.name}"
            
            # --------------------- add post proc aud to vid --------------------- #
            suc_info = meth.add_enhanced_audio_to_video(
                original_video_path=video_file,
                enhanced_audio=final_data,
                output_video_path=output_file_path,
                orig_sample_rate=sample_rate,
                b_only_improved_audio = b_only_improved_audio,
                audio_format = audio_format,
                orig_dtype = orig_dtype,
                b_delete_orig_vids = b_delete_orig_vids
            )
            
            
            if b_denoise:
                # free space -> otherwise maybe out of cuda memory
                del noise_removed
            
            # just make sure the lock is opened again
            container.close()
            
            suc_info_coll.append(suc_info)
            
    # -------------------------------- return -------------------------------- #
    return suc_info_coll