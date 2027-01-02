//! 7.10: «ігровий» тест процесора й пам'яті. GPU-тест упирається у відеокарту, тож ані XMP чи другої планки, ані змін
//! Windows для процесора не видно. Тут кадр — як у гри, яку обмежує процесор: головний потік ходить великим світом у
//! пам'яті (довільні звертання повз кеш), кілька робочих потоків рахують свою частину, і кадр готовий, коли
//! закінчили всі. Окремо — затримка й швидкість пам'яті: саме їх міняють XMP і другий канал.

use crate::json::{num, write_atomic, Obj, V};
use crate::win;
use std::hint::black_box;
use std::path::Path;
use std::sync::{Arc, Barrier, Condvar, Mutex};
use std::time::{Duration, Instant};

const LINE: usize = 8; // u64 у рядку кешу
const WORLD: usize = (128 << 20) / 64; // рядків: 128 МБ — більше за кеш навіть у X3D
const STEPS: usize = 9000; // звертань головного потоку за кадр
const PART: usize = 24 << 10; // рядків на робочий потік за кадр (1,5 МБ)
const MAX_THREADS: usize = 8; // ігри рідко завантажують більше
const MEM_SECONDS: f64 = 1.2;
const WARM_SECONDS: f64 = 0.7;

fn rng(x: &mut u64) -> u64 {
    *x ^= *x << 13;
    *x ^= *x >> 7;
    *x ^= *x << 17;
    *x
}

/// Світ: у першому слові кожного рядка — номер наступного. Один цикл через усі рядки (алгоритм Саттоло), тож
/// процесор не вгадає адреси, а шлях щоразу той самий.
fn world(lines: usize) -> Option<Vec<u64>> {
    let mut v: Vec<u64> = Vec::new();
    v.try_reserve_exact(lines * LINE).ok()?;
    v.resize(lines * LINE, 1);
    let mut next: Vec<u32> = Vec::new();
    next.try_reserve_exact(lines).ok()?;
    next.extend(0..lines as u32);
    let mut seed = 0x9E37_79B9_7F4A_7C15;
    for i in (1..lines).rev() {
        next.swap(i, (rng(&mut seed) % i as u64) as usize);
    }
    for (i, n) in next.iter().enumerate() {
        v[i * LINE] = *n as u64;
    }
    Some(v)
}

fn walk(w: &[u64], mut at: usize, steps: usize, acc: &mut f64) -> usize {
    for _ in 0..steps {
        let p = at * LINE;
        *acc = (*acc + w[p + 1] as f64) * 0.999_9; // трохи логіки над кожним «об'єктом»
        at = w[p] as usize;
    }
    at
}

fn sum(w: &[u64]) -> u64 {
    w.iter().fold(0u64, |a, x| a.wrapping_add(*x))
}

fn latency_ns(w: &[u64]) -> f64 {
    let (mut at, mut n) = (0usize, 0usize);
    let t = Instant::now();
    while t.elapsed().as_secs_f64() < MEM_SECONDS {
        for _ in 0..100_000 {
            at = w[at * LINE] as usize;
        }
        n += 100_000;
    }
    black_box(at);
    t.elapsed().as_nanos() as f64 / n as f64
}

fn bandwidth_gbs(w: &[u64], threads: usize) -> f64 {
    let part = w.len() / threads;
    let gate = Barrier::new(threads);
    let total: f64 = std::thread::scope(|s| {
        let hs: Vec<_> = w
            .chunks_exact(part)
            .take(threads)
            .map(|c| {
                let gate = &gate;
                s.spawn(move || {
                    gate.wait();
                    let (t, mut n) = (Instant::now(), 0usize);
                    while t.elapsed().as_secs_f64() < MEM_SECONDS {
                        black_box(sum(black_box(c)));
                        n += 1;
                    }
                    (n * c.len() * 8) as f64 / t.elapsed().as_secs_f64()
                })
            })
            .collect();
        hs.into_iter().map(|h| h.join().unwrap_or(0.0)).sum()
    });
    total / 1e9
}

/// Як gpubench.frame_stats: середній FPS, 1 % і 0,1 % найповільніших кадрів
pub fn stats(ms: &[f64]) -> (f64, f64, f64) {
    if ms.is_empty() {
        return (0.0, 0.0, 0.0);
    }
    let mut v = ms.to_vec();
    v.sort_by(|a, b| b.total_cmp(a));
    let worst = |k: usize| {
        let n = (v.len() / k).max(1);
        1000.0 * n as f64 / v[..n].iter().sum::<f64>()
    };
    (1000.0 * v.len() as f64 / v.iter().sum::<f64>(), worst(100), worst(1000))
}

#[derive(Default)]
struct Frame {
    no: u64,
    left: usize,
    quit: bool,
}

fn state(name: &str, t: f64, seconds: f64, threads: usize) -> Obj {
    let mut o = Obj::new();
    o.set("kind", V::Str("gamecpu".into()))
        .set("state", V::Str(name.into()))
        .set("t", num(t, 1))
        .set("seconds", num(seconds, 1))
        .set("threads", V::Int(threads as i64));
    o
}

pub fn run(seconds: f64, out: &str) {
    let threads = win::cpu_count().clamp(1, MAX_THREADS);
    write_atomic(out, &state("running", 0.0, seconds, threads));
    let Some(w) = world(WORLD) else {
        let mut o = state("error", 0.0, seconds, threads);
        o.set("error", V::Str("not enough memory".into()));
        write_atomic(out, &o);
        return;
    };
    let w = Arc::new(w);
    let lat = latency_ns(&w);
    let bw = bandwidth_gbs(&w, threads);
    let sync = Arc::new((Mutex::new(Frame::default()), Condvar::new(), Condvar::new()));
    let pool: Vec<_> = (1..threads)
        .map(|id| {
            let (w, sync) = (w.clone(), sync.clone());
            std::thread::spawn(move || {
                let mut seen = 0;
                loop {
                    let mut f = sync.0.lock().unwrap();
                    while f.no == seen && !f.quit {
                        f = sync.1.wait(f).unwrap();
                    }
                    if f.quit {
                        return;
                    }
                    seen = f.no;
                    drop(f);
                    let at = (seen as usize * threads + id) * PART % (WORLD - PART);
                    black_box(sum(&w[at * LINE..(at + PART) * LINE]));
                    let mut f = sync.0.lock().unwrap();
                    f.left -= 1;
                    if f.left == 0 {
                        sync.2.notify_one();
                    }
                }
            })
        })
        .collect();
    let (mut at, mut acc, mut ms) = (0usize, 0f64, Vec::with_capacity(1 << 16));
    let stop = format!("{out}.stop");
    let (start, mut shown, mut cancelled) = (Instant::now(), Instant::now(), false);
    let end = Duration::from_secs_f64(seconds + WARM_SECONDS);
    while start.elapsed() < end {
        let t = Instant::now();
        {
            let mut f = sync.0.lock().unwrap();
            f.no += 1;
            f.left = threads - 1;
            sync.1.notify_all();
        }
        at = walk(&w, at, STEPS, &mut acc);
        let mut f = sync.0.lock().unwrap();
        while f.left > 0 {
            f = sync.2.wait(f).unwrap();
        }
        drop(f);
        let d = t.elapsed().as_secs_f64() * 1000.0;
        if start.elapsed().as_secs_f64() > WARM_SECONDS {
            ms.push(d);
        }
        if shown.elapsed() > Duration::from_millis(500) {
            // запис стану — між кадрами, у час кадру не входить
            write_atomic(out, &state("running", start.elapsed().as_secs_f64().min(seconds), seconds, threads));
            if Path::new(&stop).exists() {
                cancelled = true;
                break;
            }
            shown = Instant::now();
        }
    }
    black_box(acc);
    sync.0.lock().unwrap().quit = true;
    sync.1.notify_all();
    for h in pool {
        let _ = h.join();
    }
    let (avg, low1, low01) = stats(&ms);
    let mut o = state(if cancelled { "cancelled" } else { "done" }, seconds, seconds, threads);
    o.set("avg", num(avg, 2))
        .set("low1", num(low1, 2))
        .set("low01", num(low01, 2))
        .set("frames", V::Int(ms.len() as i64))
        .set("lat_ns", num(lat, 1))
        .set("bw_gbs", num(bw, 1));
    write_atomic(out, &o);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_world_is_one_cycle() {
        let w = world(5000).unwrap();
        let (mut at, mut n) = (0usize, 0);
        loop {
            at = w[at * LINE] as usize;
            n += 1;
            if at == 0 {
                break;
            }
        }
        assert_eq!(n, 5000);
    }

    #[test]
    fn stats_like_gpubench() {
        let mut ms = vec![10.0; 198];
        ms.extend([20.0, 30.0]);
        let (avg, low1, low01) = stats(&ms);
        assert!((avg - 1000.0 * 200.0 / 2030.0).abs() < 1e-9 && low1 == 40.0);
        assert!((low01 - 1000.0 / 30.0).abs() < 1e-9 && stats(&[]) == (0.0, 0.0, 0.0));
    }
}
