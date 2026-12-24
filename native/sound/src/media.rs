//! Звукові файли: mp3, wav, ogg, flac, m4a -> стерео 48 кГц, без тиші по краях, з рівною гучністю.
//! Формат .oxs — просто пари f32 (little-endian): exe читає його без розбору.
use crate::dsp::{db, to_db, Biquad, Kind, Resampler};
use std::path::Path;
use symphonia::core::audio::{Channels, SampleBuffer};
use symphonia::core::codecs::{DecoderOptions, CODEC_TYPE_NULL};
use symphonia::core::errors::Error;
use symphonia::core::formats::FormatOptions;
use symphonia::core::io::MediaSourceStream;
use symphonia::core::meta::MetadataOptions;
use symphonia::core::probe::Hint;

pub const SR: f32 = 48000.0;
pub const MAX_S: usize = 600; // 10 хв
const TARGET: f32 = -18.0; // дБ, середня гучність звуків — близько до гучності мови в чатах

pub fn decode(path: &Path) -> Result<Vec<[f32; 2]>, String> {
    let f = std::fs::File::open(path).map_err(|_| "open")?;
    let mss = MediaSourceStream::new(Box::new(f), Default::default());
    let mut hint = Hint::new();
    if let Some(e) = path.extension().and_then(|e| e.to_str()) {
        hint.with_extension(e);
    }
    let mut fmt = symphonia::default::get_probe()
        .format(&hint, mss, &FormatOptions::default(), &MetadataOptions::default())
        .map_err(|_| "format")?
        .format;
    let track = fmt.tracks().iter().find(|t| t.codec_params.codec != CODEC_TYPE_NULL).ok_or("format")?;
    let id = track.id;
    let mut dec = symphonia::default::get_codecs()
        .make(&track.codec_params, &DecoderOptions::default())
        .map_err(|_| "format")?;
    let mut out: Vec<[f32; 2]> = Vec::new();
    let mut rs: Option<(u32, [Resampler; 2])> = None;
    let (mut good, mut bad) = (0u32, 0u32);
    loop {
        let pkt = match fmt.next_packet() {
            Ok(p) => p,
            Err(_) => break, // кінець файлу або обрізаний файл — беремо, що прочитали
        };
        if pkt.track_id() != id {
            continue;
        }
        let buf = match dec.decode(&pkt) {
            Ok(b) => b,
            Err(Error::DecodeError(_)) if bad < 200 => {
                bad += 1;
                continue;
            }
            Err(_) => break,
        };
        let spec = *buf.spec();
        let ch = spec.channels.count();
        if ch == 0 || !(8000..=384_000).contains(&spec.rate) || buf.frames() == 0 {
            continue;
        }
        let mut sb = SampleBuffer::<f32>::new(buf.capacity() as u64, spec);
        sb.copy_interleaved_ref(buf);
        good += 1;
        if spec.rate as f32 != SR && rs.as_ref().map(|r| r.0) != Some(spec.rate) {
            let r = || Resampler::new(spec.rate as f32, SR);
            rs = Some((spec.rate, [r(), r()]));
        }
        let mix = surround(spec.channels);
        for fr in sb.samples().chunks_exact(ch) {
            let s = if ch > 2 {
                fr.iter().zip(&mix).fold([0f32; 2], |s, (x, g)| [s[0] + x * g[0], s[1] + x * g[1]])
            } else {
                [fr[0], fr[ch - 1]]
            };
            let s = s.map(|x| if x.is_finite() { x } else { 0.0 });
            if spec.rate as f32 == SR {
                out.push(s);
            } else if let Some((_, r)) = &mut rs {
                let at = out.len();
                r[0].push(s[0], |v| out.push([v, 0.0]));
                let mut i = at;
                r[1].push(s[1], |v| {
                    if i < out.len() {
                        out[i][1] = v;
                    }
                    i += 1;
                });
            }
        }
        if out.len() > MAX_S * SR as usize {
            return Err("long".into());
        }
    }
    if good == 0 || out.is_empty() { Err("empty".into()) } else { Ok(out) }
}

/// Частка кожного каналу 5.1 / 7.1 у лівому й правому: діалоги фільмів — у центральному
fn surround(c: Channels) -> Vec<[f32; 2]> {
    let left = Channels::FRONT_LEFT | Channels::SIDE_LEFT | Channels::REAR_LEFT;
    let right = Channels::FRONT_RIGHT | Channels::SIDE_RIGHT | Channels::REAR_RIGHT;
    let front = Channels::FRONT_LEFT | Channels::FRONT_RIGHT;
    c.iter()
        .map(|x| {
            let g = if front.contains(x) { 1.0 } else { 0.5 };
            if x == Channels::LFE1 || x == Channels::LFE2 {
                [0.0; 2]
            } else if left.contains(x) {
                [g, 0.0]
            } else if right.contains(x) {
                [0.0, g]
            } else {
                [0.707; 2]
            }
        })
        .collect()
}

/// Середня гучність із врахуванням слуху: низи важать менше, верхи — більше; тихі місця не рахуються
pub fn loudness(a: &[[f32; 2]]) -> f32 {
    let mut f = [0, 1].map(|_| {
        (Biquad::new(Kind::HighPass, 38.0, 0.0, 0.5, SR), Biquad::new(Kind::HighShelf, 1680.0, 4.0, 0.7, SR))
    });
    let win = (SR * 0.1) as usize;
    let mut pw = Vec::with_capacity(a.len() / win + 1);
    for c in a.chunks(win) {
        let mut s = 0.0;
        for x in c {
            for k in 0..2 {
                let y = f[k].0.run(x[k]);
                let y = f[k].1.run(y);
                s += y * y;
            }
        }
        pw.push(s / (2 * c.len()) as f32);
    }
    let avg = |v: &[f32]| v.iter().sum::<f32>() / v.len().max(1) as f32;
    let loud: Vec<f32> = pw.iter().copied().filter(|p| *p > 1e-7).collect();
    let thr = avg(&loud) * 0.1;
    let loud: Vec<f32> = loud.into_iter().filter(|p| *p > thr).collect();
    10.0 * avg(&loud).max(1e-12).log10()
}

pub fn prepare(mut a: Vec<[f32; 2]>) -> Result<Vec<[f32; 2]>, String> {
    let quiet = db(-50.0);
    let loud = |s: &[f32; 2]| s[0].abs().max(s[1].abs()) > quiet;
    let first = a.iter().position(loud).ok_or("silent")?;
    let last = a.iter().rposition(loud).unwrap_or(first);
    a.truncate((last + (SR * 0.08) as usize).min(a.len()));
    a.drain(..first.saturating_sub((SR * 0.005) as usize));
    let peak = a.iter().fold(0f32, |m, s| m.max(s[0].abs()).max(s[1].abs()));
    let g = db((TARGET - loudness(&a)).clamp(-30.0, 24.0)).min(0.89 / peak);
    let n = a.len();
    let fade = (SR * 0.004) as usize;
    for (i, s) in a.iter_mut().enumerate() {
        let e = ((i + 1) as f32 / fade as f32).min((n - i) as f32 / fade as f32).min(1.0);
        s[0] *= g * e;
        s[1] *= g * e;
    }
    Ok(a)
}

pub fn save(path: &Path, a: &[[f32; 2]]) -> std::io::Result<()> {
    let mut v = Vec::with_capacity(a.len() * 8);
    for s in a {
        v.extend_from_slice(&s[0].to_le_bytes());
        v.extend_from_slice(&s[1].to_le_bytes());
    }
    std::fs::write(path, v)
}

pub fn load(path: &Path) -> std::io::Result<Vec<[f32; 2]>> {
    if std::fs::metadata(path)?.len() > (MAX_S * 48000 * 8 + 48000) as u64 {
        return Err(std::io::ErrorKind::InvalidData.into());
    }
    let f = |b: &[u8]| {
        let x = f32::from_le_bytes([b[0], b[1], b[2], b[3]]);
        if x.is_finite() { x } else { 0.0 }
    };
    Ok(std::fs::read(path)?.chunks_exact(8).map(|c| [f(c), f(&c[4..])]).collect())
}

/// «Мій голос»: що в записі варто виправити. Рівні в дБ відносно середини голосу (400–2000 Гц)
pub struct Voice {
    pub noise: f32,
    pub speech: f32,
    pub low: f32,
    pub mud: f32,
    pub presence: f32,
    pub sib: f32,
    pub spoken: f32,
}

pub fn voice(a: &[[f32; 2]]) -> Voice {
    let win = (SR * 0.02) as usize;
    let mono: Vec<f32> = a.iter().map(|s| (s[0] + s[1]) * 0.5).collect();
    let rms = |v: &[f32]| (v.iter().map(|x| x * x).sum::<f32>() / v.len().max(1) as f32).sqrt();
    let lv: Vec<f32> = mono.chunks(win).map(|c| to_db(rms(c))).collect();
    let mut s = lv.clone();
    s.sort_by(|x, y| x.total_cmp(y));
    let q = |k: f32| s.get(((s.len().max(1) - 1) as f32 * k) as usize).copied().unwrap_or(-90.0);
    let noise = q(0.1);
    let base = noise.max(-65.0); // гарнітури з власним шумодавом дають у паузах цифрову тишу
    let thr = base + (q(0.95) - base).max(0.0) * 0.5;
    let on: Vec<bool> = lv.iter().map(|x| *x > thr).collect();
    let band = |lo: f32, hi: f32| {
        let mut f = [Biquad::new(Kind::HighPass, lo, 0.0, 0.7, SR), Biquad::new(Kind::LowPass, hi, 0.0, 0.7, SR)];
        let (mut e, mut n) = (0f32, 0usize);
        for (i, c) in mono.chunks(win).enumerate() {
            for x in c {
                let y = f[0].run(*x);
                let y = f[1].run(y);
                if on[i] {
                    e += y * y;
                    n += 1;
                }
            }
        }
        10.0 * (e / n.max(1) as f32).max(1e-12).log10()
    };
    let mid = band(400.0, 2000.0);
    let sp: Vec<f32> = lv.iter().zip(&on).filter(|(_, o)| **o).map(|(x, _)| *x).collect();
    Voice {
        noise,
        speech: sp.iter().sum::<f32>() / sp.len().max(1) as f32,
        low: band(80.0, 180.0) - mid,
        mud: band(200.0, 450.0) - mid,
        presence: band(2500.0, 5000.0) - mid,
        sib: band(5500.0, 9500.0) - mid,
        spoken: sp.len() as f32 * win as f32 / SR,
    }
}
