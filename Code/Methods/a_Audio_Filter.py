from Code.Methods import b_Postproc as m_Post


def apply_audio_filters(sample_rate, 
                        after_noise_scipy, 
                        b_long_vid_5):
        # 2.1) high pass filter
        chosen_order = 5
        cut_off_value = 80 #hz
        
        filtered_cheby = m_Post.high_pass_filter_cheby2(
            after_noise_scipy, 
            cut_off_value, 
            sample_rate, 
            order = chosen_order)
        
        if b_long_vid_5:
            print(f"filter: completed highpass")
        
        # h_plot.plot_filter_response(cut_off_value, sample_rate, order = chosen_order)
        
        # h_plot.plot_waveform(filtered_cheby, sample_rate, "Cheby")
        
        # 2.2) compression
        compressed_data_10 = m_Post.compress_audio(filtered_cheby, sample_rate=sample_rate, threshold_db = -10)
        if b_long_vid_5:
            print(f"filter: completed compressor ")
        
        # h_plot.plot_waveform(compressed_data_10, sample_rate, "compressed_data_10")

        
        # 2.3) Limitier
        limited_data = m_Post.apply_limiter(compressed_data_10,
                                        sample_rate = sample_rate, 
                                        threshold_db=-1.0, 
                                        lookahead_ms=5)
        if b_long_vid_5:
            print(f"filter: completed limiter ")

        # h_plot.plot_waveform(limited_data, sample_rate, "compressed_data_5")
        
        # 2.4) Normalizer
        normalized_data = m_Post.normalize_audio(limited_data, 
                                            target_dBFS=-1)
        if b_long_vid_5:
            print(f"filter: completed normalizer ")

        # h_plot.plot_waveform(normalized_data, sample_rate, "normalized_data")
        
        final_data = normalized_data
        
        return final_data