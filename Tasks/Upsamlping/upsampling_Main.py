from pathlib import Path
import librosa
import soundfile as sf
import torchaudio
from tqdm import tqdm

cwd = Path.cwd()

# ----------------------------------- acer ----------------------------------- #
# input folder
# inp_Folder = Path("/home/jav/Musik/4_Training_Sets/0_Eng/LJSpeech-1.1/0_Orig/wavs")

# output folder
# out_Folder = Path("/home/jav/Musik/4_Training_Sets/0_Eng/LJSpeech-1.1/1_Upsampled_24KHz/wavs")

# ----------------------------------- bern ----------------------------------- #
inp_Folder = cwd / "Data/6_Train_Aud/LJSpeech-1.1/wavs"
out_Folder = cwd / "Data/6_Train_Aud/LJSpeech-1.1/0_Wav_24_KHz"

out_Folder.mkdir(parents=True, exist_ok=True)


# Use a list comprehension to get all .wav files in the directory
wav_Files_All = sorted([file for file in inp_Folder.glob('*.wav')])
print(f"\n{len(wav_Files_All)}: wav files were found in: {inp_Folder}")


b_Librosa = False
b_Torch = True



# ------------------------------ librosa version ----------------------------- #
if b_Librosa:
    
    print(f"\nchosen version: Librosa")
    
    # Iterate through all wav files in the source directory
    for inp_Path in tqdm(wav_Files_All):
        
        # get output path
        out_Path = out_Folder / inp_Path.name

        # # to see what the sample rate of the original file was
        # audio, orig_Sample_Rate = librosa.load(str(file_Path), sr = None)
        
        # Load/convert the file with librosa at/to 24 kHz
        audio, new_Sample_Rate = librosa.load(str(inp_Path), sr=24000)  
        
        # Save the upsampled file
        sf.write(str(out_Path), 
                audio,
                new_Sample_Rate,
                format='WAV',
                
                # 16 bit should suffice for online videos and Text To Speech
                # subtype='PCM_24'
                )
        
      
# ---------------------------- torchaudio version ---------------------------- #
if b_Torch:
    
    print(f"\nchosen version: Torchaudio")
    
    # define desired sample rate
    target_Sample_Rate = 24000
    
    # Iterate through all wav files in the source directory
    for inp_Path in tqdm(wav_Files_All):
        
        # get output path
        out_Path = out_Folder / inp_Path.name

        # Load original audio
        waveform, original_Sample_Rate = torchaudio.load(str(inp_Path))

        # Resample the waveform to the target sample rate
        resampler = torchaudio.transforms.Resample(
            original_Sample_Rate,
            target_Sample_Rate)
        
        upsampled_Waveform = resampler(waveform)

        # Save the upsampled waveform
        torchaudio.save(str(out_Path), 
                        upsampled_Waveform,
                        target_Sample_Rate)
    

print("\nDone with upsampling")