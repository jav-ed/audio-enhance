"""
Assuming the foloowing step was already done
1) Denoise audio with DeepFilterNet

now 
2) Apply some filters

2.1) Highpass filter: all freqs below 80HZ are supposed to be removed with the chebychev II filter
2.2) Compression: Get the deviation between higher and lower volume reduced, that is, try to get the volume be more constant across the speech
2.3) Limiter: if any recording signal meets a certrain threshold (-1db), it will be reduced (negative gain), such that it will effective have the amplitude of -1db
2.4) Peak Normalization: It adjusts the amplitude based on the highest peak in the audio. Scales the entire audio file so that the loudest point reaches the target level. It scales the entire audio file so that the loudest point reaches the target level

"""

import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from scipy.signal import cheby2, sosfilt, butter, freqs 

# ============================================================================ #
# ============================ adjust_filter_order =========================== #
# ============================================================================ #
def adjust_filter_order(data, order):
    """
    Adjust the filter order based on data length.
    """
    while order > 0 and len(data) < 10 * order:
        order -= 1
    if order == 0:
        print("Warning: Input data too short for filtering. Returning original data.")
    return order


# ============================================================================ #
# ========================== high_pass_filter_cheby2 ========================= #
# ============================================================================ #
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
    
    # print(f"Using filter order: {order}")
    
    
    sos = cheby2(order, ripple, normalized_cutoff, btype='high', analog=False, output='sos')
    
    return sosfilt(sos, data)


# ============================================================================ #
# ============================== compress_audio ============================== #
# ============================================================================ #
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


# ============================================================================ #
# =============================== apply_limiter ============================== #
# ============================================================================ #
def apply_limiter(data, sample_rate, threshold_db=-1.0, lookahead_ms=5):
    """
    Apply a lookahead limiter to the audio data.
    
    Parameters:
    - data: numpy array of float
        The input audio data (assumed to be in the range [-1, 1]).
    - threshold_db: float
        The threshold in decibels above which limiting is applied (default: -1 dB).
    - lookahead_ms: float
        Lookahead time in milliseconds (default: 5 ms).
    
    Returns:
    - numpy array of float
        The limited audio data.
    """
    # Convert threshold to linear scale
    threshold_linear = 10 ** (threshold_db / 20)
    
    # Calculate the number of samples for lookahead
    lookahead_samples = int(sample_rate * lookahead_ms / 1000)
    
    # Initialize the output array
    limited_data = np.copy(data)
    
    # Apply limiting
    for i in range(len(data)):
        # Look ahead to find the maximum amplitude
        look_end = min(i + lookahead_samples, len(data))
        max_amplitude = np.max(np.abs(data[i:look_end]))
        
        # If the max amplitude exceeds the threshold, apply gain reduction
        if max_amplitude > threshold_linear:
            gain_reduction = threshold_linear / max_amplitude
            limited_data[i] *= gain_reduction
    
    return limited_data


# ============================================================================ #
# ============================== normalize_audio ============================= #
# ============================================================================ #
def normalize_audio(data, target_dBFS=-1):
    """
    Normalize the audio data to a target dBFS (decibels relative to full scale).
    
    Parameters:
    - data: numpy array of float
        The input audio data (assumed to be in the range [-1, 1]).
    - target_dBFS: float
        The target peak amplitude in dBFS (default: -1 dBFS).
    
    Returns:
    - numpy array of float
        The normalized audio data.
    """
    # Calculate the current peak amplitude
    current_peak = np.max(np.abs(data))
    
    # Calculate the scaling factor
    scaling_factor = 10 ** (target_dBFS / 20) / current_peak
    
    # Apply the scaling
    normalized_data = data * scaling_factor
    
    return normalized_data