# List of common video file extensions
video_extensions = ['.mp4', '.mkv', '.avi', '.mov', '.flv', '.wmv']


# ============================================================================ #
# ========================== define_mob_reg_version ========================== #
# ============================================================================ #
def define_mob_reg_version(b_mobile):
    
    # ---------------------------- mobile version ---------------------------- #
    if b_mobile:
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
        
    # ---------------------------- regular version --------------------------- #
    else:
        # wheter the audio shall be denoised or not
        b_denoise = False 


        # experince has shown that the denoised audio is quite good - thus, we can inshallah remove the orginal audio track completely from the final video outcome
        b_only_improved_audio = True


        # if you want to extract the audio as seperate files
        # can be left to False
        b_extract_audio = False


        # if you want to save in between the denoised verisona as a seperate file
        b_save_after_denoise = False

        # in case it is desired to see how the stereo recording behave. rode nt1-a is a mono recording device. however, the s24+ records in stereo. in order to see wheter the stereo can be turned into mono, this might be used 
        b_compare_mono_stereo = False
    
    # -------------------------------- return -------------------------------- #
    return b_denoise, b_only_improved_audio, b_extract_audio, b_save_after_denoise, b_compare_mono_stereo 