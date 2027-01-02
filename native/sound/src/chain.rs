//! Ланцюжки: мікрофон (моно всередині) і навушники («Ніч»: тихіше гучне, чутніше тихе).
use crate::dsp::*;
use crate::shm::{Params, PARAMS};
use nnnoiseless::DenoiseState;
use std::collections::VecDeque;
use std::sync::atomic::{AtomicU32, Ordering::Relaxed};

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
pub const BANDS: usize = 19;
pub const BAND0: usize = 20;
pub const MAX_BANDS: usize = 12;

/// Кількості, які ведемо до цілі плавно (15 мс): стрибок посеред слова клацав би
const AMOUNTS: [usize; 8] = [DEESS, COMP, WARMTH, ROBOT, RADIO, ECHO, REVERB, DRIVE];

/// Остання автогучність. Двигун створює модуль наново після кожної зміни конфігурації (навіть еквалайзера навушників) —
/// без цього голос щоразу стихав би й секунду повертався
static LAST_AGC: AtomicU32 = AtomicU32::new(0);

const FRAME: usize = DenoiseState::FRAME_SIZE; // 480 = 10 мс при 48 кГц

/// Шумодав RNNoise. Працює лише на 48 кГц кадрами по 10 мс — для інших частот перетворюємо туди й назад
struct Denoise {
    st: Box<DenoiseState<'static>>,
    up: Option<Resampler>,
    down: Option<Resampler>,
    inp: Vec<f32>,
    out: VecDeque<f32>,
    frame: [f32; FRAME],
    dry: [f32; FRAME], // попередній кадр: RNNoise віддає звук на кадр пізніше
    pre: usize,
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
            dry: [0.0; FRAME],
            pre,
            vad: 1.0,
            hold: 0,
            duck: 1.0,
        }
    }

    /// Забути старий звук перед новим увімкненням
    fn clear(&mut self) {
        self.inp.clear();
        self.dry = [0.0; FRAME];
        self.out.clear();
        self.out.extend(std::iter::repeat(0.0).take(self.pre));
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
            let y = (self.frame[i] * mix + self.dry[i] * (1.0 - mix)) / 32768.0;
            match &mut self.down {
                Some(r) => {
                    let o = &mut self.out;
                    r.push(y, |s| o.push_back(s));
                }
                None => self.out.push_back(y),
            }
        }
        self.dry.copy_from_slice(&self.inp[..FRAME]);
        self.inp.clear();
    }

    #[inline]
    fn run(&mut self, x: f32, mix: f32) -> f32 {
        let x = if x.is_finite() { x } else { 0.0 }; // 7.9 (аудит 2): від NaN RNNoise глухне назавжди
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

fn shifted(semitones: f32) -> bool {
    semitones.abs() > 0.05
}

/// Що ввімкнено: зміна будь-чого звідси — перемикання, а не плавний рух повзунка
fn kind(p: &[f32; PARAMS]) -> [u32; 7 + MAX_BANDS] {
    let mut k = [0; 7 + MAX_BANDS];
    let n = (p[BANDS].max(0.0) as usize).min(MAX_BANDS);
    let on = [p[ON] > 0.5, p[NS] > 0.0, shifted(p[PITCH]), p[AGC] > 0.5, p[GATE] > -90.0, p[LOWCUT] >= 20.0];
    for (a, b) in k.iter_mut().zip(on) {
        *a = b as u32;
    }
    k[6] = n as u32;
    for i in 0..n {
        k[7 + i] = p[BAND0 + i * 4] as u32;
    }
    k
}

pub struct Mic {
    sr: f32,
    p: [f32; PARAMS],
    to: [f32; PARAMS],
    switch: bool, // щось вмикається чи вимикається: міняємо весь набір у короткій тиші, інакше клацне
    fade: f32,
    hold: usize, // скільки ще мовчати після перемикання: новий шумодав чи висота віддають звук із затримкою
    env: f32, // рівень і шум для автогучності без шумодава
    floor: f32,
    heard: f32,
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
    pub peak_in: f32,
    pub peak_out: f32,
}

impl Mic {
    pub fn new(sr: f32, p: &[f32; PARAMS]) -> Mic {
        let mut m = Mic {
            sr,
            p: *p,
            to: *p,
            switch: false,
            fade: 1.0,
            hold: 0,
            env: 0.0,
            floor: 1.0,
            heard: 0.0,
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
            // 7.9 (аудит 2): ті самі межі, що й у part(): з нескінченності плавний рух уже не вийшов би (NaN назавжди)
            g_in: Smooth::new(db(p[IN_GAIN].clamp(-30.0, 30.0)), sr),
            g_out: Smooth::new(db(p[OUT_GAIN].clamp(-30.0, 30.0)), sr),
            mix: Smooth::new(p[NS].clamp(0.0, 1.0), sr),
            peak_in: 0.0,
            peak_out: 0.0,
        };
        let g = f32::from_bits(LAST_AGC.load(Relaxed));
        if p[AGC] > 0.5 && (0.25..=8.0).contains(&g) {
            m.agc.start(g);
        }
        m.tune();
        m
    }

    pub fn set(&mut self, p: &[f32; PARAMS]) {
        self.to = *p;
        self.switch = kind(p) != kind(&self.p);
        if !self.switch {
            self.take();
        }
    }

    /// Прийняти нові параметри (кількості далі ведемо плавно)
    fn take(&mut self) {
        let old = self.p;
        self.p = self.to;
        for i in AMOUNTS {
            self.p[i] = old[i];
        }
        self.tune();
    }

    fn tune(&mut self) {
        let p = self.p;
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

    pub fn run(&mut self, buf: &mut [f32]) {
        for c in buf.chunks_mut(32) {
            self.glide(c.len());
            self.part(c);
        }
        if self.p[AGC] > 0.5 {
            LAST_AGC.store(self.agc.gain().to_bits(), Relaxed);
        }
    }

    fn glide(&mut self, n: usize) {
        let k = (n as f32 / (0.015 * self.sr)).min(1.0);
        for i in AMOUNTS {
            let d = self.to[i] - self.p[i];
            if d == 0.0 {
                continue;
            }
            self.p[i] = if d.abs() < 0.002 { self.to[i] } else { self.p[i] + d * k };
            if self.p[i] == 0.0 {
                match i {
                    ECHO => self.echo.clear(),
                    REVERB => self.rev.clear(),
                    _ => {}
                }
            }
        }
        if self.switch && self.fade <= 0.0 {
            self.switch = false;
            let old = self.p;
            self.take();
            let on = |a: bool, b: bool, ms: f32| if a && !b { ms } else { 0.0 };
            let ms = on(self.p[NS] > 0.0, old[NS] > 0.0, 25.0) + on(shifted(self.p[PITCH]), shifted(old[PITCH]), 46.0);
            self.hold = (ms * 0.001 * self.sr) as usize;
            self.dn.clear();
            self.pitch.clear();
        }
    }

    fn part(&mut self, buf: &mut [f32]) {
        let p = self.p;
        let ramp = if self.switch { -1.0 } else { 1.0 } / (0.005 * self.sr);
        let on = p[ON] > 0.5;
        let amt = |i: usize| p[i].clamp(0.0, 1.0);
        let gate = (p[GATE] > -90.0).then(|| db(p[GATE]));
        let target = db(p[AGC_TARGET].clamp(-40.0, -6.0));
        let ratio = 2f32.powf(p[PITCH].clamp(-12.0, 12.0) / 12.0);
        for s in buf.iter_mut() {
            // один хибний відлік (NaN) отруїв би фільтри, і мікрофон мовчав би до перезапуску
            let mut x = if s.is_finite() { s.clamp(-8.0, 8.0) } else { 0.0 };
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
                    let voice = if p[NS] > 0.0 { self.dn.vad > 0.5 } else { self.speaks(x) };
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
            if self.hold > 0 {
                self.hold -= 1;
            } else {
                self.fade = (self.fade + ramp).clamp(0.0, 1.0);
            }
            if self.fade < 1.0 {
                x *= self.fade;
            }
            if on {
                x *= self.lim.gain(x.abs());
            }
            if !x.is_finite() {
                x = 0.0;
            }
            self.peak_out = self.peak_out.max(x.abs());
            *s = x;
        }
    }

    /// Мова чи рівний шум: без шумодава немає детектора голосу, тож рівень порівнюємо з найтихішим за останні секунди
    #[inline]
    fn speaks(&mut self, x: f32) -> bool {
        let a = x.abs();
        let t = if a > self.env { 0.002 } else { 0.06 };
        self.env += (a - self.env) / (t * self.sr);
        self.heard += 1.0 / self.sr;
        if self.heard < 0.1 {
            return false; // рівень ще набирається з нуля — це не тиша в кімнаті
        }
        self.heard = 1.0;
        self.floor = if self.env < self.floor { self.env.max(2e-4) } else { self.floor * (1.0 + 0.35 / self.sr) };
        self.env > 0.003 && self.env > self.floor * 3.0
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

/// Навушники: вихідний тракт. «Ніч» (p[1]) стискає гучне, захист від вибухів — p[3], makeup (p[2], дБ)
/// повертає гучність, яку з'їв запас Preamp еквалайзера, а лімітер утримує рідкі піки підсиленої смуги від хрипу.
/// Обидва канали — однаково.
pub struct Night {
    music: Music,
    comp: Comp,
    lim: Limiter,
    guard: Guard,
    g: Smooth,
}

impl Night {
    pub fn new(sr: f32) -> Night {
        Night {
            music: Music::new(sr),
            comp: Comp::new(sr),
            lim: Limiter::new(sr),
            guard: Guard::new(sr),
            g: Smooth::new(1.0, sr),
        }
    }
    pub fn run(&mut self, l: &mut [f32], r: &mut [f32], p: &Params) {
        let a = p.v[1].clamp(0.0, 1.0);
        let mk = db(p.v[2].clamp(0.0, 12.0)); // повертаємо гучність, зрізану запасом Preamp
        for (x, y) in l.iter_mut().zip(r.iter_mut()) {
            for s in [&mut *x, &mut *y] {
                *s = if s.is_finite() { s.clamp(-8.0, 8.0) } else { 0.0 };
            }
            if p.v[0] > 0.5 {
                self.music.run(x, y, &p.v[4..8], mk);
            }
            let peak = x.abs().max(y.abs());
            let c = if p.v[0] > 0.5 && a > 0.0 { self.comp.gain(peak, a) } else { 1.0 };
            let b = if p.v[0] > 0.5 && p.v[3] > 0.5 { self.guard.gain(peak) } else { 1.0 };
            let g = self.g.to(c * mk) * b; // вибух — одразу, без згладжування повзунків
            let g = g * self.lim.gain(peak * g);
            *x *= g;
            *y *= g;
        }
    }
}

/// Ефекти для музики: глибокий бас, динамічний бас, лампове тепло (кількості 0…1 — p[4..7]); p[7] — гучність
/// Windows, дБ. Усе вимкнено — звук не змінюється ні на біт. Ефекти не піднімають піків: місце для них звільняє плавне
/// притишення (hold), а не лімітер — той на басі «качав» би.
struct Music {
    amt: [Smooth; 3],
    low: [Biquad; 2],
    low_env: Env,
    harm: [Biquad; 2],
    level: Env,
    boost: Smooth,
    shelf: [f32; 2],
    k: f32,
    top: [Biquad; 2],
    dc: [Biquad; 2],
    peak_in: Env,
    peak_out: Env,
    hold: Smooth,
}

impl Music {
    fn new(sr: f32) -> Music {
        let lp = |f| Biquad::new(Kind::LowPass, f, 0.0, 0.7, sr);
        let hp = |f| Biquad::new(Kind::HighPass, f, 0.0, 0.7, sr);
        Music {
            amt: [Smooth::new(0.0, sr); 3],
            low: [lp(90.0); 2],
            low_env: Env::new(0.004, 0.08, sr),
            harm: [hp(70.0), lp(400.0)],
            level: Env::new(0.01, 3.0, sr),
            boost: Smooth::new(0.0, sr),
            shelf: [0.0; 2],
            k: 1.0 - (-2.0 * std::f32::consts::PI * 110.0 / sr).exp(),
            top: [lp(5000.0); 2],
            dc: [hp(25.0); 2],
            peak_in: Env::new(0.002, 2.0, sr),
            peak_out: Env::new(0.002, 2.0, sr),
            hold: Smooth::new(1.0, sr),
        }
    }

    #[inline]
    fn run(&mut self, x: &mut f32, y: &mut f32, p: &[f32], makeup: f32) {
        let want = |i: usize| if p[i].is_finite() { p[i].clamp(0.0, 1.0) } else { 0.0 };
        let [deep, dynamic, warm] = [0, 1, 2].map(|i| self.amt[i].to(want(i)));
        if deep.max(dynamic).max(warm) < 1e-4 {
            return;
        }
        let peak = x.abs().max(y.abs());
        let level = to_db(self.level.run(peak)) + if p[3].is_finite() { p[3].clamp(-60.0, 0.0) } else { 0.0 };
        // глибокий бас: обертони (2-й і 3-й) самого низу — за ними вухо «домальовує» бас, якого навушники не грають.
        // Низ ділимо на його ж рівень, тож частка обертонів однакова і в тихій, і в гучній музиці
        let low = self.low.iter_mut().fold((*x + *y) * 0.5, |s, f| f.run(s));
        let e = self.low_env.run(low);
        let u = (low / e.max(1e-5)).clamp(-1.0, 1.0);
        let h = e * (0.6 * (2.0 * u * u - 1.0) + 0.4 * (4.0 * u * u * u - 3.0 * u));
        let h = self.harm.iter_mut().fold(h, |s, f| f.run(s)) * deep * 0.9;
        // динамічний бас: що тихіше слухають, то більше низу (вухо на малій гучності чує його гірше) — до +9 дБ
        let b = self.boost.to(db(dynamic * 9.0 * ((-10.0 - level) / 30.0).clamp(0.0, 1.0)) - 1.0);
        for (i, s) in [&mut *x, &mut *y].into_iter().enumerate() {
            self.shelf[i] += (*s - self.shelf[i]) * self.k;
            // лампове тепло: переважно друга гармоніка; верх не чіпаємо — його обертони повернулися б скреготом
            let t = self.top[i].run(*s).clamp(-1.0, 1.0);
            let t = self.dc[i].run(0.3 * t * t - 0.15 * t * t * t);
            *s += b * self.shelf[i] + h + warm * t;
        }
        let top = self.peak_in.run(peak).max(0.85 / makeup);
        let g = self.hold.to((top / self.peak_out.run(x.abs().max(y.abs())).max(1e-6)).min(1.0));
        *x *= g;
        *y *= g;
    }
}

/// Crossfeed для навушників: низ одного каналу трохи чути й в іншому, як від колонок. Формули — Bauer stereophonic-to-
/// binaural (bs2b, MIT); тут свій запис. Підсилення ніде не перевищує 1, тож запас гучності не потрібен.
pub struct Feed {
    lo: [f32; 2],         // a0, b1
    hi: [f32; 3],         // a0, a1, b1
    k: f32,
    z: [[f32; 3]; 2],     // на канал: вихід низу, попередній вхід, вихід верху
}

impl Feed {
    /// Ті самі рівні, що soundcfg.FEED
    pub fn new(level: u8, sr: f32) -> Feed {
        let (fc, db) = match level {
            1 => (650.0f32, 9.5f32),
            2 => (700.0, 6.0),
            _ => (700.0, 4.5),
        };
        let gl = 10f32.powf((-db * 5.0 / 6.0 - 3.0) / 20.0);
        let gh = 1.0 - 10f32.powf((db / 6.0 - 3.0) / 20.0);
        let fh = fc * 2f32.powf((20.0 * gl.log10() - 20.0 * gh.log10()) / 12.0);
        let x = (-2.0 * std::f32::consts::PI * fc / sr).exp();
        let y = (-2.0 * std::f32::consts::PI * fh / sr).exp();
        Feed { lo: [gl * (1.0 - x), x], hi: [1.0 - gh * (1.0 - y), -y, y], k: 1.0 / (1.0 - gh + gl), z: [[0.0; 3]; 2] }
    }

    pub fn run(&mut self, l: &mut [f32], r: &mut [f32]) {
        for (x, y) in l.iter_mut().zip(r.iter_mut()) {
            for (s, z) in [*x, *y].into_iter().zip(self.z.iter_mut()) {
                let s = if s.is_finite() { s.clamp(-8.0, 8.0) } else { 0.0 };
                z[0] = self.lo[0] * s + self.lo[1] * z[0];
                z[2] = self.hi[0] * s + self.hi[1] * z[1] + self.hi[2] * z[2];
                z[1] = s;
            }
            *x = (self.z[0][2] + self.z[1][0]) * self.k;
            *y = (self.z[1][2] + self.z[0][0]) * self.k;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// 7.9 (аудит 2): зіпсоване підсилення в mic.bin на мить створення модуля не має вимкнути мікрофон назавжди
    #[test]
    fn broken_gain_at_start_does_not_mute_the_microphone() {
        for (i, bad) in [(IN_GAIN, 1000.0), (IN_GAIN, f32::MAX), (OUT_GAIN, 1000.0), (OUT_GAIN, -1e30)] {
            let mut p = [0.0; PARAMS];
            (p[ON], p[NS], p[GATE]) = (1.0, 0.5, -100.0);
            let good = p;
            p[i] = bad;
            let mut m = Mic::new(48000.0, &p);
            let go = |m: &mut Mic| {
                let mut b: Vec<f32> = (0..48000).map(|n| 0.2 * (n as f32 * 0.05).sin()).collect();
                m.run(&mut b);
                assert!(b.iter().all(|x| x.is_finite()));
                (b[24000..].iter().map(|x| x * x).sum::<f32>() / 24000.0).sqrt()
            };
            go(&mut m);
            m.set(&good);
            go(&mut m);
            assert!(go(&mut m) > 0.03, "param {i} = {bad}");
        }
    }

    /// Низ моно лишається, жоден сигнал не стає гучнішим, а крайнє ліве чути й справа
    #[test]
    fn crossfeed_never_gets_louder() {
        for level in 1..=3 {
            for (sr, f) in [(48000.0, 60.0), (48000.0, 1000.0), (44100.0, 9000.0), (192000.0, 300.0)] {
                for side in [1.0f32, 0.0, -1.0] {
                    let mut c = Feed::new(level, sr);
                    let mut l: Vec<f32> = (0..sr as usize).map(|n| (n as f32 * 6.283_185_5 * f / sr).sin()).collect();
                    let mut r: Vec<f32> = l.iter().map(|x| x * side).collect();
                    c.run(&mut l, &mut r);
                    let top = |v: &[f32]| v[v.len() / 2..].iter().fold(0f32, |a, x| a.max(x.abs()));
                    assert!(top(&l) <= 1.001 && top(&r) <= 1.001, "{level} {sr} {f} {side}");
                    if f < 100.0 && side == 1.0 {
                        assert!(top(&l) > 0.97);
                    }
                    if f < 100.0 && side == 0.0 {
                        assert!(top(&r) > 0.15, "{}", top(&r));
                    }
                }
            }
        }
    }

    /// Рівень частоти f у другій половині запису
    fn tone(v: &[f32], f: f32, sr: f32) -> f32 {
        let v = &v[v.len() / 2..];
        let (mut a, mut b) = (0f64, 0f64);
        for (n, x) in v.iter().enumerate() {
            let w = n as f64 * std::f64::consts::TAU * f as f64 / sr as f64;
            a += *x as f64 * w.cos();
            b += *x as f64 * w.sin();
        }
        (2.0 * (a * a + b * b).sqrt() / v.len() as f64) as f32
    }

    fn music(f: f32, amp: f32, p: [f32; 4], sr: f32) -> Vec<f32> {
        let mut m = Music::new(sr);
        (0..2 * sr as usize)
            .map(|n| {
                let x = amp * (n as f64 * std::f64::consts::TAU * f as f64 / sr as f64).sin() as f32;
                let (mut l, mut r) = (x, x);
                m.run(&mut l, &mut r, &p, 1.0);
                assert!(l == r && l.is_finite());
                l
            })
            .collect()
    }

    #[test]
    fn music_effects() {
        for sr in [44100.0, 48000.0, 192000.0] {
            // вимкнено — біт у біт
            let off = music(50.0, 0.5, [0.0, f32::NAN, -3.0, -20.0], sr);
            assert!(off.iter().enumerate().all(|(n, x)| {
                *x == 0.5 * (n as f64 * std::f64::consts::TAU * 50.0 / sr as f64).sin() as f32
            }));
            // глибокий бас: обертони є за будь-якої гучності, а голос (1 кГц) — як був
            for amp in [0.01, 0.3] {
                let v = music(50.0, amp, [1.0, 0.0, 0.0, 0.0], sr);
                assert!(tone(&v, 100.0, sr) > 0.3 * amp && tone(&v, 150.0, sr) > 0.15 * amp, "{sr} {amp}");
                let v = music(1000.0, amp, [1.0, 0.0, 0.0, 0.0], sr);
                assert!((tone(&v, 1000.0, sr) / amp - 1.0).abs() < 0.01 && tone(&v, 2000.0, sr) < 0.01 * amp);
            }
            // динамічний бас: гучно — без змін, тихо (сама музика або гучність Windows) — більше, верх — той самий
            let low = |amp, vol| tone(&music(40.0, amp, [0.0, 1.0, 0.0, vol], sr), 40.0, sr) / amp;
            assert!(low(0.5, 0.0) < 1.01 && low(0.01, 0.0) > 2.0 && low(0.1, -20.0) > 1.9, "{sr}");
            let high = tone(&music(3000.0, 0.01, [0.0, 1.0, 0.0, -20.0], sr), 3000.0, sr) / 0.01;
            assert!((high - 1.0).abs() < 0.05, "{high}");
            // тепло: друга гармоніка помітна, третя слабша, 9 кГц без скреготу
            let v = music(300.0, 0.5, [0.0, 0.0, 1.0, 0.0], sr);
            let (h2, h3) = (tone(&v, 600.0, sr), tone(&v, 900.0, sr));
            assert!(h2 > 0.02 && h2 < 0.06 && h3 < h2 * 0.5, "{h2} {h3}");
        }
    }

    /// Усе на повну й гучна музика на тихій гучності Windows: піки не вищі, ніж були, і рівень не «гуляє»
    #[test]
    fn music_effects_never_clip() {
        for f in [30.0, 45.0, 90.0, 500.0] {
            for amp in [0.2, 0.6, 0.99] {
                let v = music(f, amp, [1.0, 1.0, 1.0, -30.0], 48000.0);
                let top = |v: &[f32]| v.iter().fold(0f32, |a, x| a.max(x.abs()));
                assert!(top(&v[24000..]) <= amp.max(0.85) * 1.02, "{f} {amp} {}", top(&v[24000..]));
                assert!((top(&v[48000..72000]) / top(&v[72000..]) - 1.0).abs() < 0.03, "{f} {amp}");
            }
        }
    }

    /// Кроки після тиші й рівна стрілянина — без змін; вибух одразу після тихої сцени — помітно тихіший
    #[test]
    fn guard_tames_only_explosions() {
        for sr in [44100.0f32, 48000.0, 192000.0] {
            let mut g = crate::dsp::Guard::new(sr);
            let mut go = |amp: f32, sec: f32| -> f32 {
                let mut low = 1f32;
                for n in 0..(sec * sr) as usize {
                    low = low.min(g.gain((amp * (n as f32 * 6283.0 / sr).sin()).abs()));
                }
                low
            };
            assert_eq!(go(0.0, 2.0), 1.0);
            assert_eq!(go(0.045, 1.0), 1.0, "footsteps");
            let boom = go(0.9, 0.3);
            assert!((0.19..0.45).contains(&boom), "{boom}");
            go(0.045, 1.0);
            assert_eq!(go(0.045, 0.5), 1.0, "footsteps after the explosion");
        }
    }

    #[test]
    fn a_broken_sample_does_not_poison_the_denoiser() {
        for sr in [48000.0, 16000.0] {
            let mut d = Denoise::new(sr);
            d.run(f32::NAN, 1.0);
            d.run(f32::INFINITY, 1.0);
            assert!((0..9600).all(|n| d.run(0.2 * (n as f32 * 0.05).sin(), 0.5).is_finite()));
        }
    }
}
