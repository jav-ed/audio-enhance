import matplotlib.pyplot as plt
import numpy as np
from scipy.io import wavfile
import torch
import torchaudio as ta



# ============================================================================ #
# ========================= analyze_and_plot_channels ======================== #
# ============================================================================ #
def analyze_and_plot_channels(data):
    
    # Check if the data is stereo
    if len(data.shape) == 2 and data.shape[1] == 2:
        left_channel = data[:, 0]
        right_channel = data[:, 1]
        
        # Check if channels are identical
        if np.array_equal(left_channel, right_channel):
            print("The left and right channels are identical.")
            # Plot single channel
            plt.figure(figsize=(12, 4))
            plt.plot(left_channel, color='orange')
            plt.title("Audio Waveform (Mono)")
            plt.xlabel("Sample")
            plt.ylabel("Amplitude")
            plt.grid(True)
        else:
            # Calculate the difference between channels
            difference = left_channel - right_channel
            max_diff = np.max(np.abs(difference))
            print(f"Maximum difference between channels: {max_diff}")
            
            # Plot both channels and their difference
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
            ax1.plot(left_channel, color='orange', alpha=0.7, label='Left')
            ax1.plot(right_channel, color='blue', alpha=0.7, label='Right')
            ax1.set_title("Left and Right Channels")
            ax1.set_ylabel("Amplitude")
            ax1.legend()
            ax1.grid(True)
            
            ax2.plot(difference, color='green')
            ax2.set_title("Difference between Channels")
            ax2.set_xlabel("Sample")
            ax2.set_ylabel("Amplitude Difference")
            ax2.grid(True)
    else:
        print("The audio file is mono.")
        plt.figure(figsize=(12, 4))
        plt.plot(data, color='orange')
        plt.title("Audio Waveform (Mono)")
        plt.xlabel("Sample")
        plt.ylabel("Amplitude")
        plt.grid(True)
    
    plt.tight_layout()
    plt.show()
    
    
# ============================================================================ #
# ================================ ensure_mono =============================== #
# ============================================================================ #
def ensure_mono(audio_data,b_compare_mono_stereo= False):
    """
    Check if the audio data is mono or stereo, and convert to mono if it's stereo.
    
    Args:
    audio_data (np.ndarray): Input audio data. Expected shape is (samples, channels).
    
    Returns:
    tuple: (mono_audio, was_stereo)
        - mono_audio (np.ndarray): Mono audio data with shape (samples, 1)
        - was_stereo (bool): True if the original audio was stereo, False if it was already mono
    """
    
    if b_compare_mono_stereo:
        analyze_and_plot_channels(audio_data)
        
            
    # Check the shape of the audio data
    if audio_data.ndim == 1:
        # If the array is 1D, it's already mono
        return audio_data, False
    elif audio_data.ndim == 2:
        if audio_data.shape[1] == 1:
            # If it's 2D but with only one channel, it's mono
            return audio_data.squeeze(), False
        elif audio_data.shape[1] == 2:
            # If it's 2D with 2 channels, it's stereo. Convert to mono.
            mono_audio = audio_data.mean(axis=1, keepdims=True)
            return mono_audio, True
        else:
            raise ValueError(f"Unexpected number of channels: {audio_data.shape[1]}")
    else:
        raise ValueError(f"Unexpected dimensions in audio data: {audio_data.ndim}")



# ============================================================================ #
# ============================ get_audio_bit_depth =========================== #
# ============================================================================ #
def get_audio_bit_depth(audio_stream):
    """
    Extract detailed audio information from a PyAV audio stream.
    
    This function provides a comprehensive view of the audio data characteristics,
    including its bit depth, format name, and the appropriate numpy dtype for processing.
    
    Args:
    audio_stream: A PyAV audio stream object.
    
    Returns:
    tuple: (bit_depth, format_name, numpy_dtype)
    """
    
    # Access the codec context, which contains detailed information about the audio encoding
    codec_context = audio_stream.codec_context
    
    # Get the bit depth of the audio
    # This represents the number of bits used to represent each sample
    bit_depth = codec_context.format.bits
    
    # Get the sample format name
    # This provides additional context about how the audio is encoded (e.g., 's16' for signed 16-bit)
    format_name = codec_context.format.name
    
    # Determine the appropriate numpy dtype based on the audio format
    # This is crucial for correctly interpreting the audio data in numpy operations
    if 'float' in format_name.lower():
        # For floating-point audio formats
        # Use float32 for up to 32-bit float, and float64 for higher bit depths
        dtype = np.float32 if bit_depth <= 32 else np.float64
    else:
        # For integer audio formats
        # Match the numpy integer type to the bit depth of the audio
        # This ensures we use the most appropriate data type without unnecessary precision
        if bit_depth <= 8:
            dtype = np.int8
        elif bit_depth <= 16:
            dtype = np.int16
        elif bit_depth <= 32:
            dtype = np.int32
        else:
            dtype = np.int64
    
    # Return all gathered information
    # This allows the caller to have a complete picture of the audio characteristics
    return bit_depth, format_name, dtype
    


# ============================================================================ #
# =========================== normalize_audio_data =========================== #
# ============================================================================ #
def normalize_audio_data(data):
    """
    Normalize audio data to float64 in range [-1, 1] regardless of input type.
    """
    data_type = data.dtype
    
    if np.issubdtype(data_type, np.integer):
        info = np.iinfo(data_type)
        abs_max = max(abs(info.min), abs(info.max))
        return data.astype(np.float64) / abs_max
    elif np.issubdtype(data_type, np.floating):
        return data.astype(np.float64)
    else:
        raise ValueError(f"Unsupported data type: {data_type}")
    

# ============================================================================ #
# ========================== denormalize_audio_data ========================== #
# ============================================================================ #
def denormalize_audio_data(data, dtype):
    """
    Convert normalized float (float32, float64) data back to original int data type.
    """
    if np.issubdtype(dtype, np.integer):
        info = np.iinfo(dtype)
        abs_max = max(abs(info.min), abs(info.max))
        return (data * abs_max).clip(info.min, info.max).astype(dtype)
    elif np.issubdtype(dtype, np.floating):
        return data.astype(dtype)
    else:
        raise ValueError(f"Unsupported data type: {dtype}")
    
# ============================================================================ #
# ============================ get_audio_extension =========================== #
# ============================================================================ #
def get_audio_extension(audio_format):
    """
    Map audio codec to appropriate file extension.
    """
    format_to_extension = {
        'aac': 'aac',
        'mp3': 'mp3',
        'opus': 'opus',
        'vorbis': 'ogg',
        'pcm_s16le': 'wav',
        'pcm_f32le': 'wav',
        'flac': 'flac'
    }
    
    found_format = format_to_extension.get(audio_format, 'wav')  # Default to 'wav' if unknown
    
    return found_format


# ============================================================================ #
# =========================== get_data_scipy_format ========================== #
# ============================================================================ #
def get_data_scipy_format(data):
    # Check if data is a torch tensor and convert to numpy if necessary
    if isinstance(data, torch.Tensor):
        data = data.detach().cpu().numpy()
    
    # Ensure data is numpy array
    if not isinstance(data, np.ndarray):
        raise TypeError("Data must be either a numpy array or a torch tensor")
    
    # Ensure the data is in (n_samples, n_channels) format
    # torch format: (channels, samples)
    # scipy format: (samples, channels)
    if data.shape[0] < data.shape[1]:
        data = data.T
        
    return data


# ============================================================================ #
# ============================= save_audio_scipy ============================= #
# ============================================================================ #
def save_audio_scipy(filename, sample_rate, data, orig_dtype):
    
    # get the data in the scipy format
    # torch and shape check
    data = get_data_scipy_format(data) 
    
    # Check data type and convert if necessary
    data = denormalize_audio_data(data, orig_dtype)
    
    # Write the .wav file
    wavfile.write(filename, sample_rate, data)
    
