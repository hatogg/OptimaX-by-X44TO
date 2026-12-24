//! Ланцюжки: мікрофон (моно всередині) і навушники («Ніч»: тихіше гучне, чутніше тихе).
use crate::dsp::*;
use crate::shm::{Board, Params, PARAMS, RING};
use nnnoiseless::DenoiseState;
use std::collections::VecDeque;

// номери параметрів — ті самі, що в src/sound/soundcfg.py (MIC)
pub const ON: usize = 0;
pub const IN_GAIN: usize = 1;
pub const NS: usize = 2;
pub const GATE: usize = 3;
pub const AGC: usize = 4;
pub const AGC_TARGET: usize = 5;
pub const DEESS: usize = 6;
pub const COMP: usize = 7;
pub const WARMTH: usize = 8;
pub const LOWCUT: usize = 9;
pub const OUT_GAIN: usize = 10;
pub const PITCH: usize = 11;
pub const ROBOT: usize = 12;
pub const RADIO: usize = 13;
pub const ECHO: usize = 14;
pub const REVERB: usize = 15;
pub const DRIVE: usize = 16;
pub const BOARD_GAIN: usize = 17;
pub const BANDS: usize = 19;
pub const BAND0: usize = 20;
pub const MAX_BANDS: usize = 12;

const FRAME: usize = DenoiseState::FRAME_SIZE; // 480 = 10 мс при 48 кГц

/// Шумодав RNNoise. Працює лише на 48 кГц кадрами по 10 мс — для інших частот перетворюємо туди й назад
struct Denoise {
    st: Box<DenoiseState<'static>>,
    up: Option<Resampler>,
    down: Option<Resampler>,
    inp: Vec<f32>,
    out: VecDeque<f32>,
    frame: [f32; FRAME],
    vad: f32,
    hold: u32, // кадрів, поки ще вважаємо, що говорять (кінці слів не рубаємо)
    duck: f32,
}

impl Denoise {
    fn new(sr: f32) -> Denoise {
        let rs = (sr - 48000.0).abs() > 1.0;
        let mut out = VecDeque::with_capacity(sr as usize / 2);
        // запас: один кадр і похибка перетворення частоти, щоб на виході ніколи не бракувало
        let pre = (FRAME as f32 * sr / 48000.0).ceil() as usize + if rs { 24 } else { 0 };
        out.extend(std::iter::repeat(0.0).take(pre));
        Denoise {
            st: DenoiseState::new(),
            up: rs.then(|| Resampler::new(sr, 48000.0)),
            down: rs.then(|| Resampler::new(48000.0, sr)),
            inp: Vec::with_capacity(FRAME * 2),
            out,
            frame: [0.0; FRAME],
            vad: 1.0,
            hold: 0,
            duck: 1.0,
        }
    }

    fn frame(&mut self, mix: f32) {
        self.vad = self.st.process_frame(&mut self.frame, &self.inp[..FRAME]);
        // RNNoise звикає до рівного шипіння кілька секунд. Детектор голосу бачить паузу одразу — у ній ще −14 дБ
        self.hold = if self.vad > 0.35 { 30 } else { self.hold.saturating_sub(1) };
        let to = if self.hold > 0 { 1.0 } else { 0.2 };
        let step = (to - self.duck) * if to > self.duck { 0.6 } else { 0.12 } / FRAME as f32;
        for i in 0..FRAME {
            self.duck += step;
            self.frame[i] *= self.duck;
            let y = (self.frame[i] * mix + self.inp[i] * (1.0 - mix)) / 32768.0;
            match &mut self.down {
                Some(r) => {
                    let o = &mut self.out;
                    r.push(y, |s| o.push_back(s));
                }
                None => self.out.push_back(y),
            }
        }
        self.inp.clear();
    }

    #[inline]
    fn run(&mut self, x: f32, mix: f32) -> f32 {
        match self.up.take() {
            Some(mut r) => {
                let mut tmp = [0f32; 8]; // найгірше: 8 кГц -> 48 кГц — 6 відліків на один
                let mut n = 0;
                r.push(x, |s| {
                    if n < tmp.len() {
                        tmp[n] = s;
                        n += 1;
                    }
                });
                self.up = Some(r);
                for s in &tmp[..n] {
                    self.inp.push(s * 32768.0);
                    if self.inp.len() == FRAME {
                        self.frame(mix);
                    }
                }
            }
            None => {
                self.inp.push(x * 32768.0);
                if self.inp.len() == FRAME {
                    self.frame(mix);
                }
            }
        }
        self.out.pop_front().unwrap_or(0.0)
    }
}

/// Читач кільця саундпада з власною позицією. Почав грати — тримаємось за записом, скінчилось — мовчимо
struct BoardReader {
    pos: f64,
    on: bool,
    seen: u64,
    step: f64,
}

impl BoardReader {
    fn run(&mut self, b: &Board, head: u64) -> f32 {
        if !self.on {
            if head != self.seen && head > self.seen + 2400 {
                self.pos = self.seen.max(head.saturating_sub(RING as u64 / 2)) as f64;
                self.on = true;
            } else {
                return 0.0;
            }
        }
        if self.pos + 2.0 > head as f64 || head as f64 - self.pos > (RING - 4800) as f64 {
            self.on = false;
            self.seen = head;
            return 0.0;
        }
        let i = self.pos as u64;
        let f = (self.pos - i as f64) as f32;
        let (a, c) = (b.get(i), b.get(i + 1));
        self.pos += self.step;
        a + (c - a) * f
    }
}

pub struct Mic {
    sr: f32,
    p: [f32; PARAMS],
    cut: [Biquad; 2],
    dn: Denoise,
    gate: Gate,
    agc: Agc,
    eq: [Biquad; MAX_BANDS],
    n_eq: usize,
    dess: DeEss,
    comp: Comp,
    warm: Biquad,
    pitch: Pitch,
    robot: f32,
    robot_hp: Biquad,
    radio: [Biquad; 3],
    echo: Echo,
    rev: Reverb,
    lim: Limiter,
    g_in: Smooth,
    g_out: Smooth,
    mix: Smooth,
    board: BoardReader,
    pub peak_in: f32,
    pub peak_out: f32,
}

impl Mic {
    pub fn new(sr: f32, p: &[f32; PARAMS], board_head: u64) -> Mic {
        let mut m = Mic {
            sr,
            p: *p,
            cut: [Biquad::new(Kind::HighPass, 80.0, 0.0, 0.7, sr); 2],
            dn: Denoise::new(sr),
            gate: Gate::new(sr),
            agc: Agc::new(sr),
            eq: [Biquad::new(Kind::Peak, 1000.0, 0.0, 1.0, sr); MAX_BANDS],
            n_eq: 0,
            dess: DeEss::new(sr),
            comp: Comp::new(sr),
            warm: Biquad::new(Kind::LowShelf, 180.0, 0.0, 0.7, sr),
            pitch: Pitch::new(sr),
            robot: 0.0,
            robot_hp: Biquad::new(Kind::HighPass, 120.0, 0.0, 0.7, sr),
            radio: [
                Biquad::new(Kind::HighPass, 420.0, 0.0, 0.8, sr),
                Biquad::new(Kind::LowPass, 3000.0, 0.0, 0.8, sr),
                Biquad::new(Kind::Peak, 1500.0, 6.0, 0.9, sr),
            ],
            echo: Echo::new(sr),
            rev: Reverb::new(sr),
            lim: Limiter::new(sr),
            g_in: Smooth::new(db(p[IN_GAIN]), sr),
            g_out: Smooth::new(db(p[OUT_GAIN]), sr),
            mix: Smooth::new(p[NS].clamp(0.0, 1.0), sr),
            board: BoardReader { pos: 0.0, on: false, seen: board_head, step: 48000.0 / sr as f64 },
            peak_in: 0.0,
            peak_out: 0.0,
        };
        m.set(p);
        m
    }

    pub fn set(&mut self, p: &[f32; PARAMS]) {
        self.p = *p;
        for c in &mut self.cut {
            c.set(Kind::HighPass, p[LOWCUT].max(20.0), 0.0, 0.7, self.sr);
        }
        self.warm.set(Kind::LowShelf, 180.0, 3.0 * p[WARMTH].clamp(0.0, 1.0), 0.7, self.sr);
        self.n_eq = (p[BANDS].max(0.0) as usize).min(MAX_BANDS);
        for i in 0..self.n_eq {
            let b = &p[BAND0 + i * 4..];
            self.eq[i].set(Kind::from(b[0]), b[1], b[2], b[3], self.sr);
        }
    }

    pub fn run(&mut self, buf: &mut [f32], board: Option<&Board>) {
        let p = self.p;
        let on = p[ON] > 0.5;
        let amt = |i: usize| p[i].clamp(0.0, 1.0);
        let gate = (p[GATE] > -90.0).then(|| db(p[GATE]));
        let target = db(p[AGC_TARGET].clamp(-40.0, -6.0));
        let ratio = 2f32.powf(p[PITCH].clamp(-12.0, 12.0) / 12.0);
        let bg = db(p[BOARD_GAIN].clamp(-60.0, 12.0));
        let head = board.map(|b| b.head()).unwrap_or(0);
        for s in buf.iter_mut() {
            let mut x = *s;
            self.peak_in = self.peak_in.max(x.abs());
            if on {
                x *= self.g_in.to(db(p[IN_GAIN].clamp(-30.0, 30.0)));
                if p[LOWCUT] >= 20.0 {
                    x = self.cut[0].run(x);
                    x = self.cut[1].run(x);
                }
                // шумодав дає затримку 10 мс; вимкнений (0) — не рахуємо взагалі
                let m = self.mix.to(amt(NS));
                if p[NS] > 0.0 {
                    x = self.dn.run(x, m);
                }
                if let Some(t) = gate {
                    x = self.gate.run(x, t);
                }
                if p[AGC] > 0.5 {
                    let voice = if p[NS] > 0.0 { self.dn.vad > 0.5 } else { x.abs() > 0.003 };
                    x = self.agc.run(x, target, voice);
                }
                for b in &mut self.eq[..self.n_eq] {
                    x = b.run(x);
                }
                if p[DEESS] > 0.0 {
                    x = self.dess.run(x, amt(DEESS));
                }
                if p[COMP] > 0.0 {
                    x *= self.comp.gain(x, amt(COMP));
                }
                if p[WARMTH] > 0.0 {
                    let k = amt(WARMTH);
                    x = self.warm.run(x);
                    let d = 1.0 + 1.5 * k; // легка асиметрія додає парні гармоніки — «тепло»
                    let y = ((x * d + 0.08 * k).tanh() - (0.08 * k).tanh()) / d;
                    x += (y - x) * k;
                }
                x = self.effects(x, ratio, &amt);
                x *= self.g_out.to(db(p[OUT_GAIN].clamp(-30.0, 30.0)));
            }
            if let Some(b) = board {
                x += self.board.run(b, head) * bg;
            }
            if on || self.board.on {
                x *= self.lim.gain(x.abs());
            }
            if !x.is_finite() {
                x = 0.0;
            }
            self.peak_out = self.peak_out.max(x.abs());
            *s = x;
        }
    }

    #[inline]
    fn effects(&mut self, mut x: f32, ratio: f32, amt: &impl Fn(usize) -> f32) -> f32 {
        if (ratio - 1.0).abs() > 0.003 {
            x = self.pitch.run(x, ratio);
        }
        let r = amt(ROBOT);
        if r > 0.0 {
            self.robot = (self.robot + 55.0 / self.sr).fract();
            let c = (2.0 * std::f32::consts::PI * self.robot).sin();
            let y = self.robot_hp.run(x * c.signum() * c.abs().sqrt()) * 1.3;
            x += (y - x) * r;
        }
        let d = amt(DRIVE);
        if d > 0.0 {
            let y = (x * (1.0 + 14.0 * d)).tanh() * 0.5;
            x += (y - x) * d.min(0.9);
        }
        let k = amt(RADIO);
        if k > 0.0 {
            let mut y = x;
            for b in &mut self.radio {
                y = b.run(y);
            }
            y = (y * 3.0).tanh() * 0.45;
            x += (y - x) * k;
        }
        if self.p[ECHO] > 0.0 {
            x = self.echo.run(x, amt(ECHO));
        }
        if self.p[REVERB] > 0.0 {
            x = self.rev.run(x, amt(REVERB));
        }
        x
    }

    pub fn agc_gain(&self) -> f32 {
        self.agc.gain()
    }

    pub fn vad(&self) -> f32 {
        self.dn.vad
    }
}

/// Навушники: «Ніч». Обидва канали стискаються однаково — інакше «пливло» б, звідки звук
pub struct Night {
    comp: Comp,
    lim: Limiter,
    g: Smooth,
}

impl Night {
    pub fn new(sr: f32) -> Night {
        Night { comp: Comp::new(sr), lim: Limiter::new(sr), g: Smooth::new(1.0, sr) }
    }
    pub fn run(&mut self, l: &mut [f32], r: &mut [f32], p: &Params) {
        let a = p.v[1].clamp(0.0, 1.0);
        for (x, y) in l.iter_mut().zip(r.iter_mut()) {
            let peak = x.abs().max(y.abs());
            let c = if p.v[0] > 0.5 && a > 0.0 { self.comp.gain(peak, a) } else { 1.0 };
            let g = self.g.to(c);
            let g = g * self.lim.gain(peak * g);
            *x *= g;
            *y *= g;
        }
    }
}
