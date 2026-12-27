//! Записи голосу. Формат .oxs — просто пари f32 (little-endian), стерео 48 кГц.
use crate::dsp::{to_db, Biquad, Kind};
use std::path::Path;

pub const SR: f32 = 48000.0;
const MAX_S: usize = 600; // 10 хв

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
