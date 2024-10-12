import numpy as np
from scipy.io import wavfile
from scipy.signal import cheby2, sosfilt, butter, freqs 
from pydub import AudioSegment
import matplotlib.pyplot as plt

from IPython.display import Audio
from pathlib import Path

cwd = Path.cwd()
print(f"current working directory: {cwd}")

    
# -------------------------------- save_audio -------------------------------- #
def save_audio(data, filename, sample_rate):
    # Write the .wav file
    wavfile.write(filename, sample_rate, data)
    
    # -------------------------- adjust_filter_order ------------------------- #
def adjust_filter_order(data, order):
    """
    Adjust the filter order based on data length.
    """
    while order > 0 and len(data) < 10 * order:
        order -= 1
    if order == 0:
        print("Warning: Input data too short for filtering. Returning original data.")
    return order

# -------------------------- high_pass_filter_cheby2 ------------------------- #
def high_pass_filter_cheby2(data, cutoff, sample_rate, order=5, ripple=60):
    """
    Apply a high-pass Chebyshev Type II filter to the input audio data.

    Parameters:
    - data: numpy array of float
        The input audio time series.
    - cutoff: float
        The cutoff frequency of the filter in Hz.
    - sample_rate: float
        The sampling rate of the audio in Hz.
    - order: int, optional (default=5)
        The order of the filter.
    - ripple: float, optional (default=60)
        The minimum attenuation required in the stop band. Higher values give a sharper cutoff.

    Returns:
    - numpy array of float
        The filtered audio data.
    """
    nyquist_freq = 0.5 * sample_rate
    normalized_cutoff = cutoff / nyquist_freq
    
    if normalized_cutoff >= 1:
        raise ValueError("Cutoff frequency must be less than half the sample rate.")

    
    order = adjust_filter_order(data, order)
    if order == 0:
        return data
    
    print(f"Using filter order: {order}")
    
    
    sos = cheby2(order, ripple, normalized_cutoff, btype='high', analog=False, output='sos')
    
    return sosfilt(sos, data)

# --------------------------- normalize_audio_data --------------------------- #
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

def denormalize_audio_data(data, dtype):
    """
    Convert normalized float64 data back to original data type.
    """
    if np.issubdtype(dtype, np.integer):
        info = np.iinfo(dtype)
        abs_max = max(abs(info.min), abs(info.max))
        return (data * abs_max).clip(info.min, info.max).astype(dtype)
    elif np.issubdtype(dtype, np.floating):
        return data.astype(dtype)
    else:
        raise ValueError(f"Unsupported data type: {dtype}")


# ------------------------------ compress_audio ------------------------------ #
def compress_audio(data, sample_rate, threshold_db=-10, ratio=4, knee_width_db=18, attack_ms=5, release_ms=50):
    """
    Apply compression to the audio data with soft knee. Works with both mono and stereo audio.
    
    Parameters:
    - data: numpy array of float
        The input audio data (assumed to be in the range [-1, 1]).
    - sample_rate: int
        The sample rate of the audio data.
    - threshold_db: float
        The threshold in decibels above which compression is applied.
    - ratio: float
        The compression ratio (e.g., 4 means 4:1 compression).
    - knee_width_db: float
        The width of the knee in dB.
    - attack_ms: float
        Attack time in milliseconds.
    - release_ms: float
        Release time in milliseconds.
    
    Returns:
    - numpy array of float
        The compressed audio data.
    """
    # Check if the audio is stereo
    is_stereo = (len(data.shape) > 1 and data.shape[1] == 2)
    
    # Convert to dB
    db = 20 * np.log10(np.abs(data) + 1e-10)
    
    # Calculate the amount of gain reduction with soft knee
    def compute_gain_reduction(x):
        if x < threshold_db - knee_width_db/2:
            return 0
        elif x > threshold_db + knee_width_db/2:
            return (x - threshold_db) * (1 - 1/ratio)
        else:
            return (x - threshold_db + knee_width_db/2)**2 / (2 * knee_width_db) * (1 - 1/ratio)

    gain_reduction = np.frompyfunc(compute_gain_reduction, 1, 1)(db)
    gain_reduction = gain_reduction.astype(np.float64)
    
    # Apply attack and release
    attack_samples = int(attack_ms * sample_rate / 1000)
    release_samples = int(release_ms * sample_rate / 1000)
    
    def smooth_envelope(env):
        smoothed = np.zeros_like(env)
        for i in range(1, len(env)):
            if env[i] > smoothed[i-1]:
                smoothed[i] = min(env[i], smoothed[i-1] + 1/attack_samples)
            else:
                smoothed[i] = max(env[i], smoothed[i-1] - 1/release_samples)
        return smoothed
    
    if is_stereo:
        envelope = np.zeros_like(data)
        envelope[:, 0] = smooth_envelope(gain_reduction[:, 0])
        envelope[:, 1] = smooth_envelope(gain_reduction[:, 1])
    else:
        envelope = smooth_envelope(gain_reduction)
    
    # Apply the gain reduction
    compressed = data * 10**(-envelope/20)
    
    return compressed


data_Folder =  cwd / "Data"
test_audio_folder = data_Folder / "0_Test_Audio"

# Usage
input_file = "0.wav"
output_file = "output_processed.wav"

inp_Path = test_audio_folder / input_file
out_Path = test_audio_folder / output_file


# Read the WAV file
sample_rate, data = wavfile.read(inp_Path)

print(f"Input data type: {data.dtype}")
print(f"Input data shape: {data.shape}")
print(f"Input data min: {np.min(data)}, max: {np.max(data)}")
print(f"Sample rate: {sample_rate}")

if len(data.shape) > 1 and data.shape[1] == 2:
    print("Stereo audio detected")
else:
    print("Mono audio detected")
    
    

# Normalize the audio data to float64 in range [-1, 1]
data_float = normalize_audio_data(data)

# Apply the filter
cut_off_value = 80  # Hz
filtered_data = high_pass_filter_cheby2(data_float, cut_off_value, sample_rate)

# Convert back to original data type
filtered_data_original_type = denormalize_audio_data(filtered_data, data.dtype)

# Save the filtered audio
save_audio(filtered_data_original_type, test_audio_folder / "a_cheby.wav", sample_rate)


# After high-pass filtering, apply compression
compressed_data = compress_audio(filtered_data, sample_rate=sample_rate)

# Denormalize the compressed data
compressed_data_original_type = denormalize_audio_data(compressed_data, data.dtype)

# Save the compressed audio
save_audio(compressed_data_original_type, test_audio_folder / "b_0_compressed_output.wav", sample_rate)