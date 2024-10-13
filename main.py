"""
1) Denoise audio with DeepFilterNet
2) Apply some filters

2.1) Highpass filter: all freqs below 80HZ are supposed to be removed with the chebychev II filter
2.2) Compression: Get the deviation between higher and lower volume reduced, that is, try to get the volume be more constant across the speech
2.3) Limiter: if any recording signal meets a certrain threshold (-1db), it will be reduced (negative gain), such that it will effective have the amplitude of -1db
2.4) Peak Normalization: It adjusts the amplitude based on the highest peak in the audio. Scales the entire audio file so that the loudest point reaches the target level. It scales the entire audio file so that the loudest point reaches the target level

"""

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

from Code.Methods import meth
from Code.Methods import b_Postproc as m_Post
from Code.Helper import a_Stereo as h_a
from Code.Helper import b_plotter as h_plot


# after having done the modifcaitosn the oringal audio files can be deleted
b_delete_orig_vids = False

# experince has shown that the denoised audio is quite good - thus, we can inshallah remove the orginal audio track completely from the final video outcome
b_only_improved_audio = True


# if you want to extract the audio as seperate files
# can be left to False
b_extract_audio = False


# if you want to save in between the denoised verisona as a seperate file
b_save_after_denoise = False

# in case it is desired to see how the stereo recording behave. rode nt1-a is a mono recording device. however, the s24+ records in stereo. in order to see wheter the stereo can be turned into mono, this might be used 
b_compare_mono_stereo = False

# remux to mkv to inshallah resolve issues caused by mp4 recordings (s10+, s24+)
# will be modified automatically depending on the received input video file extension
b_remux_2_mkv = None



suc_info_coll = []

# vid_fold = "/home/jav/Videos/3_Ct_Video"
vid_fold = "/home/jav/Videos/3_Ct_Video/Testing"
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
        
        if video_file.suffix == ".mp4":
            b_remux_2_mkv = True
        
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
        
        mono_audio, was_stereo = h_a.ensure_mono(
            audio_data_av,
            b_compare_mono_stereo )
        
        # removed noise audio in torch format
        # torch format: (channels, samples)
        noise_removed = meth.remove_noise(
            mono_audio,
            model,
            df_state,
            sample_rate)
        
        
        # Define the output file path --> keep the same file extension -> only modify the stem, that is the actual file name
        output_fold =vid_fold / "1_Edit"
        output_fold.mkdir(parents=True, exist_ok=True)
        
        if b_save_after_denoise:
            
            # Get appropriate file extension
            audio_extension = h_a.get_audio_extension(audio_format)
            
            # scipy can only output to wav
            output_file_after_denoi =output_fold /f"{video_file.stem}_After_Denoise.wav"
            
            # scipy format: (samples, channels)
            # torch format: (channels, samples)
            h_a.save_audio_scipy(output_file_after_denoi, sample_rate, noise_removed, orig_dtype)
        
        # --------------------------- apply filters -------------------------- #
        # make sure scipy format data is given
        noise_removed_scipy = h_a.get_data_scipy_format(noise_removed)
        
        # 2.1) high pass filter
        chosen_order = 5
        cut_off_value = 80 #hz
        
        filtered_cheby = m_Post.high_pass_filter_cheby2(
            noise_removed_scipy, 
            cut_off_value, 
            sample_rate, 
            order = chosen_order)
        
        # h_plot.plot_filter_response(cut_off_value, sample_rate, order = chosen_order)
        
        # h_plot.plot_waveform(filtered_cheby, sample_rate, "Cheby")
        
        # 2.2) compression
        compressed_data_10 = m_Post.compress_audio(filtered_cheby, sample_rate=sample_rate, threshold_db = -10)
        
        # h_plot.plot_waveform(compressed_data_10, sample_rate, "compressed_data_10")

        
        # 2.3) Limitier
        limited_data = m_Post.apply_limiter(compressed_data_10,
                                         sample_rate = sample_rate, 
                                         threshold_db=-1.0, 
                                         lookahead_ms=5)

        # h_plot.plot_waveform(limited_data, sample_rate, "compressed_data_5")
        
        # 2.4) Normalizer
        normalized_data = m_Post.normalize_audio(limited_data, 
                                              target_dBFS=-1)


        # h_plot.plot_waveform(normalized_data, sample_rate, "normalized_data")
        
        final_data = normalized_data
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
        
        
        suc_info_coll.append(suc_info)
        
        # free space -> otherwise maybe out of cuda memory
        del noise_removed
        
        # just make sure the lock is opened again
        container.close()
        
# ---------------------------------------------------------------------------- #
if all(suc_info_coll):
    print("\n\n\nalhamdulillah, everything went fine")
    
else:
    print("\n\n\nastagfirullah, something went wrong")