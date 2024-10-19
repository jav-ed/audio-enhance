"""
modifiying the audio of videos. there are two different approached. one for mobile and for videos that are obtianed through other sources.

the difference is inshallah that mobile audios are denoised before the other main effects are applied to them.

mobile and net recordings are both bein converted to mono

possible steps
1) Denoise audio with DeepFilterNet
2) Apply some filters

2.1) Highpass filter: all freqs below 80HZ are supposed to be removed with the chebychev II filter
2.2) Compression: Get the deviation between higher and lower volume reduced, that is, try to get the volume be more constant across the speech
2.3) Limiter: if any recording signal meets a certrain threshold (-1db), it will be reduced (negative gain), such that it will effective have the amplitude of -1db
2.4) Peak Normalization: It adjusts the amplitude based on the highest peak in the audio. Scales the entire audio file so that the loudest point reaches the target level. It scales the entire audio file so that the loudest point reaches the target level

"""
import Code.Mobile.mob_Main as mob 
import Code.Reg_Videos.reg_Main as reg 

# videos recorded with mobile or obtained through net
b_mobile = False

# after having done the modifcaitosn the oringal audio files can be deleted
b_delete_orig_vids = False




# vid_fold = "/home/jav/Videos/3_Ct_Video"
vid_fold = "/home/jav/Videos/3_Ct_Video/2_Material/5_Motion/0_Refs"
# vid_fold = "/home/jav/Videos/3_Ct_Video/Testing"

    
# ------------------------------ mobile version ------------------------------ #
if b_mobile:
    suc_info_coll = mob.run_mob(
        vid_fold,
        b_delete_orig_vids)
    
    
else:
    suc_info_coll = reg.run_reg(
        vid_fold,
        b_delete_orig_vids)

# ---------------------------------------------------------------------------- #
if all(suc_info_coll):
    print("\n\n\nalhamdulillah, everything went fine")
    
else:
    print("\n\n\nastagfirullah, something went wrong")