from Methods import a_Helper as a_h
from pathlib import Path

def main(input_file, output_file):

    orig_fps = a_h.get_ffprobe_fps(input_file)
    
    a_h.remux_to_mkv(input_file, output_file)
    
    new_fps = a_h.get_ffprobe_fps(output_file)
    
    print(f"\nMediaInfo for remuxed file: {output_file}")
    # print(get_mediainfo(output_file))

if __name__ == "__main__":
    
    input_file = '/home/jav/Videos/3_Ct_Video/20240810_193612.mp4'
    output_file = '/home/jav/Videos/3_Ct_Video/20240810_193612_remuxed.mkv'
    main(input_file, output_file)