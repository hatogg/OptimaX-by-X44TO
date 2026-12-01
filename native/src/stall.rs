//! Тест затримки: «зупинки програми» — порт latencytest.stall_child 1:1 (ті самі пороги, кошики гістограми, формат
//! стану й протокол зупинки). Перевага Rust: один оберт циклу — десятки наносекунд замість сотень, і немає пауз
//! інтерпретатора чи збирача сміття, які в Python могли видаватися за зупинки системи.

use crate::json::{num, write_atomic, Obj, V};
use crate::win;
use std::path::Path;
use std::time::{Duration, Instant};

// ті самі значення, що в latencytest.py (тест test_native.py звіряє їх із Python)
pub const STALL_MIN_US: f64 = 10.0;
pub const STALL_WARN_US: f64 = 1000.0;
pub const BUCKETS_US: [f64; 10] = [10.0, 25.0, 50.0, 100.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0];
const MAX_CORES: usize = 64;

/// Номер кошика гістограми, як latencytest.bucket (bisect_left): перша межа, не менша за значення; останній —
/// «більше».
pub fn bucket(us: f64) -> usize {
    BUCKETS_US.iter().position(|&b| b >= us).unwrap_or(BUCKETS_US.len())
}

pub struct StallStats {
    max: f64,
    over: i64,
    count: i64,
    lost_us: f64,
    run_us: f64,
    hist: [i64; BUCKETS_US.len() + 1],
    core_max: Vec<f64>,
    series: Vec<f64>,
    sec_max: f64,
}

impl StallStats {
    pub fn new(cores: usize) -> Self {
        StallStats {
            max: 0.0,
            over: 0,
            count: 0,
            lost_us: 0.0,
            run_us: 0.0,
            hist: [0; BUCKETS_US.len() + 1],
            core_max: vec![0.0; cores.max(1)],
            series: Vec::new(),
            sec_max: 0.0,
        }
    }

    pub fn add(&mut self, us: f64, core: usize) {
        self.count += 1;
        self.lost_us += us;
        self.hist[bucket(us)] += 1;
        if us >= STALL_WARN_US {
            self.over += 1;
        }
        if us > self.sec_max {
            self.sec_max = us;
            if us > self.max {
                self.max = us;
            }
        }
        if let Some(c) = self.core_max.get_mut(core) {
            if us > *c {
                *c = us;
            }
        }
    }

    pub fn second(&mut self, run_us: f64) {
        self.run_us += run_us;
        self.series.push(round1(self.sec_max));
        self.sec_max = 0.0;
    }

    pub fn fill(&self, o: &mut Obj) {
        o.set("max_us", num(self.max, 1))
            .set("over", V::Int(self.over))
            .set("stalls", V::Int(self.count))
            .set("hist", V::Arr(self.hist.iter().map(|&h| V::Int(h)).collect()))
            .set("lost_pct", if self.run_us > 0.0 { num(100.0 * self.lost_us / self.run_us, 3) } else { V::Null })
            .set("core_max", V::Arr(self.core_max.iter().map(|&x| num(x, 1)).collect()))
            .set("series", V::Arr(self.series.iter().map(|&x| num(x, 1)).collect()));
    }
}

fn round1(x: f64) -> f64 {
    (x * 10.0).round() / 10.0
}

fn stop_requested(out: &str) -> bool {
    Path::new(&format!("{out}.stop")).exists()
}

/// Потік найвищого пріоритету безперервно читає лічильник часу (Instant = QueryPerformanceCounter) і записує кожен
/// проміжок понад STALL_MIN_US; щосекунди — стан у файл і перехід на наступне ядро. Перший проміжок після переходу
/// не рахується (як у Python: лічильник починається заново).
pub fn run(seconds: f64, out: &str) {
    let cores = win::cpu_count().clamp(1, MAX_CORES);
    win::boost_current_thread(cores);
    let mut st = StallStats::new(cores);
    let thr = Duration::from_nanos((STALL_MIN_US * 1000.0) as u64);
    let start = Instant::now();
    let total = Duration::from_secs_f64(seconds.max(0.0));
    let mut core = 0usize;
    win::pin_current_thread(core);
    let mut t = Instant::now();
    let mut sec_start = t;
    let mut next_sec = t + Duration::from_secs(1);
    loop {
        let t2 = Instant::now();
        let d = t2.duration_since(t);
        t = t2;
        if d > thr {
            st.add(d.as_nanos() as f64 / 1000.0, core);
        }
        if t2 >= next_sec {
            st.second(t2.duration_since(sec_start).as_nanos() as f64 / 1000.0);
            let el = t2.duration_since(start);
            let mut o = Obj::new();
            o.set("kind", V::Str("latency_stall".into()))
                .set("state", V::Str("running".into()))
                .set("t", num(el.as_secs_f64(), 1))
                .set("seconds", num(seconds, 1))
                .set("cores", V::Int(cores as i64))
                .set("engine", V::Str("rust".into()));
            st.fill(&mut o);
            let (done, stop) = (el >= total, stop_requested(out));
            if done || stop {
                o.set("state", V::Str(if done { "done" } else { "cancelled" }.into()));
                write_atomic(out, &o);
                return;
            }
            write_atomic(out, &o);
            core = (core + 1) % cores;
            win::pin_current_thread(core);
            t = Instant::now();
            sec_start = t;
            next_sec = t + Duration::from_secs(1);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn buckets_like_python() {
        assert_eq!(bucket(9.9), 0);
        assert_eq!(bucket(10.0), 0);
        assert_eq!(bucket(10.1), 1);
        assert_eq!(bucket(1000.0), 6);
        assert_eq!(bucket(1000.1), 7);
        assert_eq!(bucket(8000.0), 9);
        assert_eq!(bucket(8000.1), 10);
    }

    #[test]
    fn stats_like_python() {
        let mut s = StallStats::new(2);
        s.add(12.0, 0);
        s.add(1500.0, 1);
        s.add(30.0, 5); // ядро поза межами — не панікуємо
        s.second(1_000_000.0);
        let mut o = Obj::new();
        s.fill(&mut o);
        let r = o.render();
        assert!(r.contains(r#""max_us": 1500.0"#), "{r}");
        assert!(r.contains(r#""over": 1"#) && r.contains(r#""stalls": 3"#), "{r}");
        assert!(r.contains(r#""lost_pct": 0.154"#), "{r}");
        assert!(r.contains(r#""core_max": [12.0, 1500.0]"#) && r.contains(r#""series": [1500.0]"#), "{r}");
        assert!(r.contains(r#""hist": [0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0]"#), "{r}");
        // 12, 30, 1500
    }
}
