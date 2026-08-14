import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
from scipy.signal import cheby2, sosfilt, butter, freqs 


# ============================================================================ #
# =============================== plot_waveform ============================== #
# ============================================================================ #
def plot_waveform(data, sample_rate, title="Waveform"):
    duration = len(data) / sample_rate
    time = np.linspace(0., duration, len(data))
    
    plt.figure(figsize=(12, 4))
    plt.plot(time, data)
    plt.xlabel("Time (s)")
    plt.ylabel("Amplitude")
    plt.title(title)
    plt.grid(True)
    plt.show()
    
    
# ============================================================================ #
# =========================== plot_filter_response =========================== #
# ============================================================================ #
def plot_filter_response(cutoff, sample_rate, order=5):
    """
    Plot the frequency response of both Chebyshev II and Butterworth filters.
    """
    nyquist_freq = 0.5 * sample_rate
    normalized_cutoff = cutoff / nyquist_freq
    
    w_cheby, h_cheby = cheby2(order, 60, normalized_cutoff, btype='high', analog=False, output='ba')
    w_butter, h_butter = butter(order, normalized_cutoff, btype='high', analog=False, output='ba')
    
    w, h_cheby = freqs(w_cheby, h_cheby)
    _, h_butter = freqs(w_butter, h_butter)
    
    plt.figure(figsize=(10, 6))
    plt.semilogx(w / (2 * np.pi) * sample_rate, 20 * np.log10(np.abs(h_cheby)), label='Chebyshev II')
    plt.semilogx(w / (2 * np.pi) * sample_rate, 20 * np.log10(np.abs(h_butter)), label='Butterworth')
    plt.grid(True)
    plt.legend()
    plt.title('Filter Frequency Response')
    plt.xlabel('Frequency [Hz]')
    plt.ylabel('Amplitude [dB]')
    plt.ylim(-80, 5)
    plt.xlim(20, sample_rate/2)
    plt.axvline(cutoff, color='r', linestyle='--', label='Cutoff Frequency')
    plt.show()