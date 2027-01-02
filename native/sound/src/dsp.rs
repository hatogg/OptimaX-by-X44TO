//! Прості цеглинки обробки: фільтри, динаміка, ефекти. Без виділення пам'яті під час обробки.
use std::f32::consts::PI;

pub fn db(x: f32) -> f32 {
    10f32.powf(x / 20.0)
}

pub fn to_db(x: f32) -> f32 {
    20.0 * x.max(1e-9).log10()
}

/// Коефіцієнт згладжування за час (с)
fn coef(sec: f32, sr: f32) -> f32 {
    (-1.0 / (sec * sr).max(1.0)).exp()
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Kind {
    Peak,
    LowShelf,
    HighShelf,
    HighPass,
    LowPass,
}

impl Kind {
    pub fn from(v: f32) -> Kind {
        match v as i32 {
            1 => Kind::LowShelf,
            2 => Kind::HighShelf,
            3 => Kind::HighPass,
            4 => Kind::LowPass,
            _ => Kind::Peak,
        }
    }
}

/// Біквад (RBJ), транспонована форма II
#[derive(Clone, Copy, Default)]
pub struct Biquad {
    b: [f32; 3],
    a: [f32; 2],
    z: [f32; 2],
}

impl Biquad {
    pub fn new(kind: Kind, f: f32, gain: f32, q: f32, sr: f32) -> Biquad {
        let mut s = Biquad { b: [1.0, 0.0, 0.0], ..Default::default() };
        s.set(kind, f, gain, q, sr);
        s
    }

    /// Нові коефіцієнти без скидання стану — інакше клацало б під час руху повзунка
    pub fn set(&mut self, kind: Kind, f: f32, gain: f32, q: f32, sr: f32) {
        let f = f.clamp(10.0, sr * 0.45);
        let w = 2.0 * PI * f / sr;
        let (sn, cs) = w.sin_cos();
        let al = sn / (2.0 * q.clamp(0.1, 20.0));
        let a = 10f32.powf(gain.clamp(-30.0, 30.0) / 40.0);
        let sq = 2.0 * a.sqrt() * al;
        let (b0, b1, b2, a0, a1, a2) = match kind {
            Kind::Peak => (1.0 + al * a, -2.0 * cs, 1.0 - al * a, 1.0 + al / a, -2.0 * cs, 1.0 - al / a),
            Kind::LowShelf => (
                a * ((a + 1.0) - (a - 1.0) * cs + sq),
                2.0 * a * ((a - 1.0) - (a + 1.0) * cs),
                a * ((a + 1.0) - (a - 1.0) * cs - sq),
                (a + 1.0) + (a - 1.0) * cs + sq,
                -2.0 * ((a - 1.0) + (a + 1.0) * cs),
                (a + 1.0) + (a - 1.0) * cs - sq,
            ),
            Kind::HighShelf => (
                a * ((a + 1.0) + (a - 1.0) * cs + sq),
                -2.0 * a * ((a - 1.0) + (a + 1.0) * cs),
                a * ((a + 1.0) + (a - 1.0) * cs - sq),
                (a + 1.0) - (a - 1.0) * cs + sq,
                2.0 * ((a - 1.0) - (a + 1.0) * cs),
                (a + 1.0) - (a - 1.0) * cs - sq,
            ),
            Kind::HighPass => {
                ((1.0 + cs) / 2.0, -(1.0 + cs), (1.0 + cs) / 2.0, 1.0 + al, -2.0 * cs, 1.0 - al)
            }
            Kind::LowPass => ((1.0 - cs) / 2.0, 1.0 - cs, (1.0 - cs) / 2.0, 1.0 + al, -2.0 * cs, 1.0 - al),
        };
        self.b = [b0 / a0, b1 / a0, b2 / a0];
        self.a = [a1 / a0, a2 / a0];
    }

    #[inline]
    pub fn run(&mut self, x: f32) -> f32 {
        let y = self.b[0] * x + self.z[0];
        self.z[0] = self.b[1] * x - self.a[0] * y + self.z[1];
        self.z[1] = self.b[2] * x - self.a[1] * y;
        y
    }
}

/// Згладжений повзунок — без тріску
#[derive(Clone, Copy)]
pub struct Smooth {
    v: f32,
    k: f32,
}

impl Smooth {
    pub fn new(v: f32, sr: f32) -> Smooth {
        Smooth { v, k: coef(0.02, sr) }
    }
    #[inline]
    pub fn to(&mut self, target: f32) -> f32 {
        self.v = target + (self.v - target) * self.k;
        self.v
    }
}

/// Рівень сигналу: швидко вгору, повільно вниз
pub struct Env {
    v: f32,
    up: f32,
    down: f32,
}

impl Env {
    pub fn new(up: f32, down: f32, sr: f32) -> Env {
        Env { v: 0.0, up: coef(up, sr), down: coef(down, sr) }
    }
    #[inline]
    pub fn run(&mut self, x: f32) -> f32 {
        let x = x.abs();
        let k = if x > self.v { self.up } else { self.down };
        self.v = x + (self.v - x) * k;
        self.v
    }
}

/// «Тиша в паузах»: поріг із запасом 6 дБ і затримкою, щоб не рубати кінці слів
pub struct Gate {
    env: Env,
    open: bool,
    hold: u32,
    hold_n: u32,
    g: f32,
    up: f32,
    down: f32,
}

impl Gate {
    pub fn new(sr: f32) -> Gate {
        Gate {
            env: Env::new(0.001, 0.05, sr),
            open: false,
            hold: 0,
            hold_n: (0.25 * sr) as u32,
            g: 0.0,
            up: coef(0.004, sr),
            down: coef(0.12, sr),
        }
    }
    #[inline]
    pub fn run(&mut self, x: f32, thr: f32) -> f32 {
        let e = self.env.run(x);
        if e > thr {
            self.open = true;
            self.hold = self.hold_n;
        } else if e < thr * 0.5 {
            if self.hold > 0 {
                self.hold -= 1;
            } else {
                self.open = false;
            }
        }
        let t = if self.open { 1.0 } else { 0.0 };
        let k = if t > self.g { self.up } else { self.down };
        self.g = t + (self.g - t) * k;
        x * self.g
    }
}

/// Автогучність: повільно веде середню гучність мови до цілі. На паузах не розганяє шум.
pub struct Agc {
    pow: f32,
    k: f32,
    g: f32,
    slow: f32,
    fast: f32,
}

impl Agc {
    pub fn new(sr: f32) -> Agc {
        Agc { pow: 0.0, k: coef(0.4, sr), g: 1.0, slow: coef(1.5, sr), fast: coef(0.15, sr) }
    }
    #[inline]
    pub fn run(&mut self, x: f32, target: f32, voice: bool) -> f32 {
        let p = x * x;
        if voice && p > 1e-8 {
            self.pow = p + (self.pow - p) * self.k;
            let want = (target / self.pow.sqrt().max(1e-5)).clamp(0.25, 8.0);
            let k = if want < self.g { self.fast } else { self.slow };
            self.g = want + (self.g - want) * k;
        }
        x * self.g
    }
    pub fn gain(&self) -> f32 {
        self.g
    }
    pub fn start(&mut self, g: f32) {
        self.g = g;
    }
}

/// Компресор із м'яким коліном. amount 0…1 -> поріг −10…−30 дБ, співвідношення 1.5…5
pub struct Comp {
    env: Env,
}

impl Comp {
    pub fn new(sr: f32) -> Comp {
        Comp { env: Env::new(0.004, 0.14, sr) }
    }
    /// Підсилення для рівня e (без сигналу) — щоб і стерео стискати однаково
    #[inline]
    pub fn gain(&mut self, level: f32, amount: f32) -> f32 {
        let e = to_db(self.env.run(level));
        let thr = -10.0 - 20.0 * amount;
        let ratio = 1.5 + 3.5 * amount;
        let over = e - thr;
        let knee = 6.0;
        let red = if over <= -knee {
            0.0
        } else if over < knee {
            (over + knee) * (over + knee) / (4.0 * knee) * (1.0 - 1.0 / ratio)
        } else {
            over * (1.0 - 1.0 / ratio)
        };
        db(-red + 7.0 * amount) // частину втраченої гучності повертаємо
    }
}

/// «М'які с»: притишує 5–9 кГц лише тоді, коли вони різко гучніші за решту голосу
pub struct DeEss {
    hp: Biquad,
    lp: Biquad,
    hi: Env,
    all: Env,
    g: f32,
    k: f32,
}

impl DeEss {
    pub fn new(sr: f32) -> DeEss {
        DeEss {
            hp: Biquad::new(Kind::HighPass, 5000.0, 0.0, 0.7, sr),
            lp: Biquad::new(Kind::LowPass, 9500.0, 0.0, 0.7, sr),
            hi: Env::new(0.001, 0.03, sr),
            all: Env::new(0.005, 0.12, sr),
            g: 1.0,
            k: coef(0.004, sr),
        }
    }
    #[inline]
    pub fn run(&mut self, x: f32, amount: f32) -> f32 {
        let s = self.hp.run(x);
        let s = self.lp.run(s);
        let h = self.hi.run(s);
        let a = self.all.run(x);
        let ratio = h / a.max(1e-5);
        let t = if h > 0.004 && ratio > 0.35 { (0.35 / ratio).powf(amount * 1.5).max(0.15) } else { 1.0 };
        self.g = t + (self.g - t) * self.k;
        x - s * (1.0 - self.g)
    }
}

/// Захист від вибухів: різкий сплеск, значно гучніший за останні секунди, тихішає — не більш як на 14 дБ.
/// Тихе не чіпає взагалі: поріг не буває нижчим за −26 дБ, тож кроки після тиші лишаються як є.
pub struct Guard {
    env: Env,
    avg: f32, // середня гучність, дБ
    k: f32,
}

impl Guard {
    pub fn new(sr: f32) -> Guard {
        Guard { env: Env::new(0.0008, 0.18, sr), avg: -40.0, k: coef(3.0, sr) }
    }
    #[inline]
    pub fn gain(&mut self, peak: f32) -> f32 {
        let e = to_db(self.env.run(peak)).max(-60.0);
        let over = e - (self.avg + 9.0).clamp(-26.0, -8.0);
        // сам вибух середню майже не піднімає: рахуємо вже притишений рівень
        let red = if over > 0.0 { (over * 0.75).min(14.0) } else { 0.0 };
        self.avg = (e - red) + (self.avg - (e - red)) * self.k;
        db(-red)
    }
}

/// Не дає сигналу перевищити −1 дБ: миттєво вниз, плавно назад
pub struct Limiter {
    g: f32,
    k: f32,
}

impl Limiter {
    pub fn new(sr: f32) -> Limiter {
        Limiter { g: 1.0, k: coef(0.08, sr) }
    }
    #[inline]
    pub fn gain(&mut self, peak: f32) -> f32 {
        let want = if peak * self.g > 0.891 { 0.891 / peak } else { 1.0 };
        self.g = if want < self.g { want } else { want + (self.g - want) * self.k };
        self.g
    }
}

/// Висота голосу: дві голівки, що читають лінію затримки з іншою швидкістю й перехресно змінюють одна одну
pub struct Pitch {
    buf: Vec<f32>,
    w: usize,
    ph: f32,
    win: f32,
}

impl Pitch {
    pub fn clear(&mut self) {
        self.buf.fill(0.0);
    }
    pub fn new(sr: f32) -> Pitch {
        let win = (sr * 0.045).round();
        Pitch { buf: vec![0.0; (win as usize * 2 + 8).next_power_of_two()], w: 0, ph: 0.0, win }
    }
    #[inline]
    fn tap(&self, d: f32) -> f32 {
        let n = self.buf.len();
        let i = d as usize;
        let f = d - i as f32;
        let a = self.buf[(self.w + n - 1 - i) & (n - 1)];
        let b = self.buf[(self.w + n - 2 - i) & (n - 1)];
        a + (b - a) * f
    }
    #[inline]
    pub fn run(&mut self, x: f32, ratio: f32) -> f32 {
        let n = self.buf.len();
        self.buf[self.w] = x;
        self.w = (self.w + 1) & (n - 1);
        self.ph = (self.ph + (1.0 - ratio) / self.win).rem_euclid(1.0);
        let p2 = (self.ph + 0.5).fract();
        let g1 = (PI * self.ph).sin();
        let g2 = (PI * p2).sin();
        self.tap(self.ph * self.win) * g1 * g1 + self.tap(p2 * self.win) * g2 * g2
    }
}

pub struct Echo {
    buf: Vec<f32>,
    i: usize,
}

impl Echo {
    pub fn clear(&mut self) {
        self.buf.fill(0.0);
    }
    pub fn new(sr: f32) -> Echo {
        Echo { buf: vec![0.0; (sr * 0.28) as usize], i: 0 }
    }
    #[inline]
    pub fn run(&mut self, x: f32, amount: f32) -> f32 {
        let d = self.buf[self.i];
        self.buf[self.i] = x + d * 0.45 * amount;
        self.i = (self.i + 1) % self.buf.len();
        x + d * 0.6 * amount
    }
}

/// Реверберація Шредера: чотири гребінці й два всепропускні
pub struct Reverb {
    comb: [(Vec<f32>, usize, f32); 4],
    ap: [(Vec<f32>, usize); 2],
}

impl Reverb {
    pub fn clear(&mut self) {
        for (b, _, lp) in &mut self.comb {
            b.fill(0.0);
            *lp = 0.0;
        }
        for (b, _) in &mut self.ap {
            b.fill(0.0);
        }
    }
    pub fn new(sr: f32) -> Reverb {
        let c = |ms: f32| (vec![0.0; (sr * ms / 1000.0) as usize], 0usize, 0f32);
        let a = |ms: f32| (vec![0.0; (sr * ms / 1000.0) as usize], 0usize);
        Reverb { comb: [c(29.7), c(37.1), c(41.1), c(43.7)], ap: [a(5.0), a(1.7)] }
    }
    #[inline]
    pub fn run(&mut self, x: f32, amount: f32) -> f32 {
        let mut s = 0.0;
        for (b, i, lp) in self.comb.iter_mut() {
            let d = b[*i];
            *lp = d * 0.7 + *lp * 0.3;
            b[*i] = x * 0.3 + *lp * 0.84;
            *i = (*i + 1) % b.len();
            s += d;
        }
        for (b, i) in self.ap.iter_mut() {
            let d = b[*i];
            let y = d - 0.6 * s;
            b[*i] = s + 0.6 * y;
            *i = (*i + 1) % b.len();
            s = y;
        }
        x + s * amount * 0.7
    }
}

/// Потокове перетворення частоти: віконний sinc, 32 відводи (вниз — довше), таблиця на 256 фаз
pub struct Resampler {
    step: f64,
    pos: f64,
    hist: Vec<f32>,
    tab: Vec<f32>,
}

const TAPS: usize = 32;
const PHASES: usize = 256;

impl Resampler {
    pub fn new(from: f32, to: f32) -> Resampler {
        let taps = TAPS * (from / to).ceil().clamp(1.0, 8.0) as usize; // зріз тієї самої крутості в герцах
        let cut = (to / from).min(1.0) * 0.94;
        let mut tab = vec![0.0; (PHASES + 1) * taps];
        for p in 0..=PHASES {
            let mut sum = 0.0;
            for t in 0..taps {
                let x = t as f32 - (taps / 2 - 1) as f32 - p as f32 / PHASES as f32;
                let s = if x.abs() < 1e-6 { cut } else { (PI * x * cut).sin() / (PI * x) };
                let r = (x / (taps as f32 / 2.0)).clamp(-1.0, 1.0);
                let w = 0.42 + 0.5 * (PI * r).cos() + 0.08 * (2.0 * PI * r).cos();
                tab[p * taps + t] = s * w;
                sum += s * w;
            }
            for t in 0..taps {
                tab[p * taps + t] /= sum;
            }
        }
        Resampler { step: from as f64 / to as f64, pos: 0.0, hist: vec![0.0; taps], tab }
    }
    #[inline]
    pub fn push(&mut self, x: f32, mut out: impl FnMut(f32)) {
        let taps = self.hist.len();
        self.hist.copy_within(1.., 0);
        self.hist[taps - 1] = x;
        while self.pos < 1.0 {
            let fp = self.pos as f32 * PHASES as f32;
            let p = (fp as usize).min(PHASES - 1);
            let f = fp - p as f32;
            let (a, b) = (&self.tab[p * taps..], &self.tab[(p + 1) * taps..]);
            let mut s = 0.0;
            for t in 0..taps {
                s += self.hist[t] * (a[t] + (b[t] - a[t]) * f);
            }
            out(s);
            self.pos += self.step;
        }
        self.pos -= 1.0;
    }
}
