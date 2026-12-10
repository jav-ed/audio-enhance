use std::io::{self, BufReader, BufWriter, Read, Seek, SeekFrom, Write};

use hound::{SampleFormat, WavReader, WavSpec, WavWriter};
use js_sys::{Function, Uint8Array};
use rubato::audioadapter_buffers::direct::SequentialSlice;
use rubato::{
    Async, FixedAsync, Resampler, SincInterpolationParameters, SincInterpolationType,
    WindowFunction,
};
use voice_dsp::{denoise_plan::SAMPLE_RATE, wav};
use wasm_bindgen::prelude::*;

const IO_BUFFER: usize = 256 * 1024;
const RESAMPLE_BLOCK: usize = 4096;

struct FileReader {
    read: Function,
    offset: u64,
}

impl Read for FileReader {
    fn read(&mut self, out: &mut [u8]) -> io::Result<usize> {
        let data = self
            .read
            .call2(
                &JsValue::UNDEFINED,
                &(self.offset as f64).into(),
                &out.len().into(),
            )
            .map_err(js_io_error)?;
        let bytes = Uint8Array::new(&data);
        let count = bytes.length() as usize;
        if count > out.len() {
            return Err(io::Error::other(
                "File slice exceeded its requested length.",
            ));
        }
        bytes.copy_to(&mut out[..count]);
        self.offset += count as u64;
        Ok(count)
    }
}

struct FileWriter {
    write: Function,
    offset: u64,
    length: u64,
}

impl Write for FileWriter {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        self.write
            .call2(
                &JsValue::UNDEFINED,
                &(self.offset as f64).into(),
                &Uint8Array::from(bytes),
            )
            .map_err(js_io_error)?;
        self.offset += bytes.len() as u64;
        self.length = self.length.max(self.offset);
        Ok(bytes.len())
    }

    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

impl Seek for FileWriter {
    fn seek(&mut self, offset: SeekFrom) -> io::Result<u64> {
        let target = match offset {
            SeekFrom::Start(value) => Some(value),
            SeekFrom::Current(delta) => self.offset.checked_add_signed(delta),
            SeekFrom::End(delta) => self.length.checked_add_signed(delta),
        };
        self.offset = target.ok_or_else(|| io::Error::other("WAV header seek left the file."))?;
        Ok(self.offset)
    }
}

fn js_io_error(value: JsValue) -> io::Error {
    let message = if let Some(error) = value.dyn_ref::<js_sys::Error>() {
        String::from(error.message())
    } else {
        format!("{value:?}")
    };
    io::Error::other(message)
}

#[wasm_bindgen]
pub struct WaveInput {
    reader: WavReader<BufReader<FileReader>>,
    name: String,
}

#[wasm_bindgen]
impl WaveInput {
    #[wasm_bindgen(constructor)]
    pub fn new(read: Function, name: String) -> Result<Self, String> {
        let reader = WavReader::new(BufReader::with_capacity(
            IO_BUFFER,
            FileReader { read, offset: 0 },
        ))
        .map_err(|error| {
            format!("Cannot read WAV '{name}': {error}. Export a mono or stereo PCM WAV.")
        })?;
        let channels = reader.spec().channels;
        if !(1..=2).contains(&channels) {
            return Err(format!(
                "WAV '{name}' has {channels} channels. Export mono or stereo audio."
            ));
        }
        Ok(Self { reader, name })
    }

    pub fn rate(&self) -> u32 {
        self.reader.spec().sample_rate
    }

    pub fn frames(&self) -> u32 {
        self.reader.duration()
    }

    pub fn read(&mut self, frames: usize) -> Result<Vec<f32>, String> {
        wav::read_mono_block(&mut self.reader, frames, &self.name).map_err(|e| e.to_string())
    }
}

#[wasm_bindgen]
pub struct WaveOutput {
    writer: WavWriter<BufWriter<FileWriter>>,
}

#[wasm_bindgen]
impl WaveOutput {
    #[wasm_bindgen(constructor)]
    pub fn new(write: Function, float: bool) -> Result<Self, String> {
        let writer = BufWriter::with_capacity(
            IO_BUFFER,
            FileWriter {
                write,
                offset: 0,
                length: 0,
            },
        );
        let (bits_per_sample, sample_format) = if float {
            (32, SampleFormat::Float)
        } else {
            (16, SampleFormat::Int)
        };
        let spec = WavSpec {
            sample_rate: SAMPLE_RATE,
            channels: 1,
            bits_per_sample,
            sample_format,
        };
        Ok(Self {
            writer: WavWriter::new(writer, spec).map_err(|e| e.to_string())?,
        })
    }

    pub fn push(&mut self, samples: &[f32]) -> Result<(), String> {
        if self.writer.spec().sample_format == SampleFormat::Float {
            for &sample in samples {
                self.writer
                    .write_sample(sample)
                    .map_err(|e| e.to_string())?;
            }
        } else {
            let count = u32::try_from(samples.len()).map_err(|e| e.to_string())?;
            let mut writer = self.writer.get_i16_writer(count);
            for &sample in samples {
                writer.write_sample((sample.clamp(-1.0, 1.0) * 32767.0).round() as i16);
            }
            writer.flush().map_err(|e| e.to_string())?;
        }
        Ok(())
    }

    pub fn finish(self) -> Result<(), String> {
        self.writer.finalize().map_err(|e| e.to_string())
    }
}

#[wasm_bindgen]
pub fn mono(samples: &[f32], channels: usize, source: &str) -> Result<Vec<f32>, String> {
    wav::mix_to_mono(samples, channels, source).map_err(|e| e.to_string())
}

#[wasm_bindgen]
pub fn plausible_peak(samples: &[f32], source: &str) -> Result<f32, String> {
    wav::require_plausible_peak(samples, source).map_err(|e| e.to_string())
}

#[wasm_bindgen]
pub fn resample_block() -> usize {
    RESAMPLE_BLOCK
}

#[wasm_bindgen]
pub struct SampleRateConverter {
    engine: Async<f32>,
    output: Vec<f32>,
    delay: usize,
}

#[wasm_bindgen]
impl SampleRateConverter {
    #[wasm_bindgen(constructor)]
    pub fn new(rate: u32) -> Result<Self, String> {
        if !(8_000..=384_000).contains(&rate) {
            return Err(format!(
                "Input sample rate is {rate} Hz. Convert to PCM WAV at 48,000 Hz."
            ));
        }
        let params = SincInterpolationParameters {
            sinc_len: 128,
            f_cutoff: None,
            oversampling_factor: 128,
            interpolation: SincInterpolationType::Linear,
            window: WindowFunction::BlackmanHarris2,
        };
        let ratio = f64::from(SAMPLE_RATE) / f64::from(rate);
        let engine = Async::new_sinc(ratio, 1.0, &params, RESAMPLE_BLOCK, 1, FixedAsync::Input)
            .map_err(|e| format!("Cannot resample {rate} Hz to {SAMPLE_RATE} Hz: {e}."))?;
        let delay = engine.output_delay();
        let output = vec![0.0; engine.output_frames_max()];
        Ok(Self {
            engine,
            output,
            delay,
        })
    }

    pub fn push(&mut self, samples: &[f32]) -> Result<Vec<f32>, String> {
        if samples.len() > self.engine.input_frames_next() {
            return Err(format!(
                "Resampler got {} samples, expected at most {RESAMPLE_BLOCK}.",
                samples.len()
            ));
        }
        let input = SequentialSlice::new(samples, 1, samples.len()).map_err(|e| e.to_string())?;
        let length = self.output.len();
        let mut output =
            SequentialSlice::new_mut(&mut self.output, 1, length).map_err(|e| e.to_string())?;
        let options = rubato::Indexing {
            partial_len: Some(samples.len()),
            ..Default::default()
        };
        let (_, written) = self
            .engine
            .process_into_buffer(&input, &mut output, Some(&options))
            .map_err(|e| format!("Resampling failed: {e}."))?;
        let delay = written.min(self.delay);
        self.delay -= delay;
        Ok(self.output[delay..written].to_vec())
    }
}
