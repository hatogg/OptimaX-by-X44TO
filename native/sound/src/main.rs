//! optimax-sound.exe — робота зі звуковими файлами й саундпад. Кожна команда друкує один рядок JSON.
//!   decode <файл> <вихід.oxs>      підготувати звук для саундпада
//!   voice <файл.oxs>               розбір запису голосу («Мій голос»)
//!   record <с> <вихід.oxs> [GUID]  запис із мікрофона, без GUID — з типового (лише Windows)
//!   render <папка live> <вхід.oxs> <вихід.oxs>  прогнати запис через обробку мікрофона — без Windows
//!   blank <папка live>             створити порожні board.bin і meter.bin
//!   vst <плагін.dll> <файл налаштувань> <заголовок>  вікно плагіна VST 2; нові налаштування — у той самий файл
//!   board <папка live>             саундпад: команди — рядками зі stdin (див. board())
mod host;
use optimax_sound::{chain::Mic, media, shm};
use std::io::{BufRead, Write};
use std::path::{Path, PathBuf};
use std::sync::mpsc;
use std::time::{Duration, Instant};

fn say(s: String) {
    let mut o = std::io::stdout().lock();
    let _ = writeln!(o, "{s}");
    let _ = o.flush();
}

fn fail(e: &str) -> ! {
    say(format!("{{\"ok\":false,\"err\":\"{}\"}}", e.replace(['"', '\\'], " ")));
    std::process::exit(1)
}

fn main() {
    let a: Vec<PathBuf> = std::env::args_os().skip(1).map(PathBuf::from).collect();
    let cmd = a.first().and_then(|c| c.to_str()).unwrap_or("").to_string();
    match (cmd.as_str(), a.len()) {
        ("decode", 3) => {
            let r = media::decode(&a[1]).and_then(media::prepare);
            let s = r.unwrap_or_else(|e| fail(&e));
            media::save(&a[2], &s).unwrap_or_else(|_| fail("write"));
            say(format!("{{\"ok\":true,\"seconds\":{:.2}}}", s.len() as f32 / media::SR));
        }
        ("voice", 2) => {
            let s = media::load(&a[1]).unwrap_or_else(|_| fail("open"));
            let v = media::voice(&s);
            say(format!(
                "{{\"ok\":true,\"noise\":{:.1},\"speech\":{:.1},\"low\":{:.1},\"mud\":{:.1},\"presence\":{:.1},\
                 \"sib\":{:.1},\"spoken\":{:.1}}}",
                v.noise, v.speech, v.low, v.mud, v.presence, v.sib, v.spoken
            ));
        }
        ("record", 3 | 4) => {
            let sec = a[1].to_str().and_then(|s| s.parse::<f32>().ok()).unwrap_or(0.0).clamp(0.5, 30.0);
            let s = wave::record(sec, a.get(3).and_then(|g| g.to_str()).unwrap_or("")).unwrap_or_else(|e| fail(&e));
            media::save(&a[2], &s).unwrap_or_else(|_| fail("write"));
            let peak = s.iter().fold(0f32, |m, x| m.max(x[0].abs()));
            say(format!("{{\"ok\":true,\"seconds\":{:.2},\"peak\":{:.4}}}", s.len() as f32 / media::SR, peak));
        }
        ("render", 4) => {
            let p = shm::Params::open(&a[1].join("mic.bin")).unwrap_or_else(|| fail("params"));
            let mut s = media::load(&a[2]).unwrap_or_else(|_| fail("open"));
            let mut m = Mic::new(media::SR, &p.v, 0);
            let mut mono: Vec<f32> = s.iter().map(|x| (x[0] + x[1]) * 0.5).collect();
            for c in mono.chunks_mut(480) {
                m.run(c, None);
            }
            s.iter_mut().zip(&mono).for_each(|(x, y)| *x = [*y, *y]);
            media::save(&a[3], &s).unwrap_or_else(|_| fail("write"));
            say("{\"ok\":true}".into());
        }
        ("blank", 2) => {
            for (n, l) in [("board.bin", shm::BOARD_LEN), ("meter.bin", shm::METER_LEN)] {
                let p = a[1].join(n);
                if std::fs::metadata(&p).map(|m| m.len() as usize != l).unwrap_or(true) {
                    shm::blank(&p, l).unwrap_or_else(|_| fail("write"));
                }
            }
            say("{\"ok\":true}".into());
        }
        ("vst", 4) => {
            let old = std::fs::read_to_string(&a[2]).unwrap_or_default();
            let save = |t: &str| std::fs::write(&a[2], t).map_err(|_| "write".to_string());
            host::edit(&a[1], &old, a[3].to_str().unwrap_or("VST"), save).unwrap_or_else(|e| fail(&e));
            say("{\"ok\":true}".into());
        }
        ("board", 2) => board(&a[1]),
        _ => fail("usage"),
    }
}

struct Voice {
    id: String,
    pcm: Vec<[f32; 2]>,
    gain: f32,
    mic: usize, // позиції відтворення; usize::MAX — не грає сюди
    own: usize,
}

enum Cmd {
    Play(Voice),
    Stop(String),
    Quit,
}

/// Команди: play <id> <гучність 0…2> <у мікрофон 0|1> <собі 0|1> <файл.oxs> · stop [id] · quit.
/// Відповіді: {"ended":"id"}. Тиша — потік спить і нічого не рахує.
fn board(dir: &Path) {
    wave::hurry(); // гра на 100 % процесора не має рвати звук; роботи тут — частки відсотка
    let mut lim = optimax_sound::dsp::Limiter::new(48000.0);
    let ring = shm::Board::open(&dir.join("board.bin"), true).unwrap_or_else(|| fail("board"));
    let (tx, rx) = mpsc::channel();
    std::thread::spawn(move || {
        for line in std::io::stdin().lock().lines() {
            let Ok(line) = line else { break };
            let mut it = line.splitn(6, ' ');
            let cmd = match (it.next(), it.next(), it.next(), it.next(), it.next(), it.next()) {
                (Some("play"), Some(id), Some(g), Some(m), Some(s), Some(path)) => match media::load(Path::new(path)) {
                    Ok(pcm) => Cmd::Play(Voice {
                        id: id.into(),
                        pcm,
                        gain: g.parse::<f32>().unwrap_or(1.0).clamp(0.0, 2.0),
                        mic: if m == "1" { 0 } else { usize::MAX },
                        own: if s == "1" { 0 } else { usize::MAX },
                    }),
                    Err(_) => {
                        say(format!("{{\"ended\":\"{id}\",\"err\":\"open\"}}"));
                        continue;
                    }
                },
                (Some("stop"), id, ..) => Cmd::Stop(id.unwrap_or("").into()),
                (Some("quit"), ..) => break,
                _ => continue,
            };
            if tx.send(cmd).is_err() {
                return;
            }
        }
        let _ = tx.send(Cmd::Quit); // OptimaX закрилася — і ми теж
    });
    let mut voices: Vec<Voice> = Vec::new();
    let mut out: Option<wave::Out> = None;
    let mut clock: Option<(Instant, u64)> = None; // коли почали писати в кільце і скільки записали
    let mut tail = 0usize;
    loop {
        let cmd = if voices.is_empty() && clock.is_none() && out.is_none() {
            rx.recv().ok()
        } else {
            rx.recv_timeout(Duration::from_millis(5)).ok()
        };
        match cmd {
            Some(Cmd::Play(v)) => {
                voices.retain(|x| x.id != v.id); // те саме ще раз — спочатку
                if v.own == 0 && out.is_none() {
                    out = wave::Out::open();
                }
                voices.push(v);
            }
            Some(Cmd::Stop(id)) => voices.retain(|v| {
                let keep = !id.is_empty() && v.id != id;
                if !keep {
                    say(format!("{{\"ended\":\"{}\"}}", v.id));
                }
                keep
            }),
            Some(Cmd::Quit) => return,
            None => {}
        }
        // у мікрофон: тримаємо 80 мс запасу попереду часу
        if voices.iter().any(|v| v.mic < v.pcm.len()) {
            tail = 9600; // після кінця — 200 мс тиші, щоб читачі дограли все до кінця
            clock.get_or_insert((Instant::now(), 0));
        }
        if let Some((t0, done)) = &mut clock {
            let need = ((t0.elapsed().as_secs_f64() + 0.08) * 48000.0) as u64;
            while *done < need {
                let mut b = [0f32; 480];
                let mut any = false;
                for v in &mut voices {
                    if v.mic < v.pcm.len() {
                        any = true;
                        let n = (v.pcm.len() - v.mic).min(480);
                        for (x, s) in b.iter_mut().zip(&v.pcm[v.mic..v.mic + n]) {
                            *x += (s[0] + s[1]) * 0.5 * v.gain;
                        }
                        v.mic += n;
                    }
                }
                ring.write(&b);
                *done += 480;
                if !any {
                    tail = tail.saturating_sub(480);
                }
                if tail == 0 {
                    break;
                }
            }
            if tail == 0 {
                clock = None;
            }
        }
        if let Some(o) = &mut out {
            while let Some(buf) = o.free() {
                let mut any = false;
                buf.iter_mut().for_each(|s| *s = [0; 2]);
                for (i, s) in buf.iter_mut().enumerate() {
                    let mut m = [0f32; 2];
                    for v in &voices {
                        if let Some(x) = v.own.checked_add(i).and_then(|k| v.pcm.get(k)) {
                            any = true;
                            m[0] += x[0] * v.gain;
                            m[1] += x[1] * v.gain;
                        }
                    }
                    let g = lim.gain(m[0].abs().max(m[1].abs()));
                    *s = m.map(|x| ((x * g).clamp(-1.0, 1.0) * 32767.0) as i16);
                }
                let n = buf.len();
                for v in &mut voices {
                    if v.own < v.pcm.len() {
                        v.own = (v.own + n).min(v.pcm.len());
                    }
                }
                if !any {
                    break;
                }
                o.send();
            }
        } else {
            for v in &mut voices {
                v.own = usize::MAX; // пристрою виведення немає
            }
        }
        voices.retain(|v| {
            let keep = v.mic < v.pcm.len() || v.own < v.pcm.len();
            if !keep {
                say(format!("{{\"ended\":\"{}\"}}", v.id));
            }
            keep
        });
        if !voices.iter().any(|v| v.own < v.pcm.len()) && out.as_ref().is_some_and(|o| o.idle()) {
            out = None;
        }
    }
}

/// Відтворення й запис через winmm: типові пристрої Windows, без COM
#[cfg(windows)]
mod wave {
    use super::media::SR;

    #[repr(C, packed(1))]
    struct Format {
        tag: u16,
        ch: u16,
        rate: u32,
        bytes: u32,
        align: u16,
        bits: u16,
        extra: u16,
    }
    #[repr(C)]
    struct Hdr {
        data: *mut u8,
        len: u32,
        recorded: u32,
        user: usize,
        flags: u32,
        loops: u32,
        next: *mut Hdr,
        res: usize,
    }
    const DONE: u32 = 1;
    const HDR: u32 = std::mem::size_of::<Hdr>() as u32;
    #[link(name = "winmm")]
    extern "system" {
        fn waveOutOpen(h: *mut usize, id: u32, f: *const Format, cb: usize, u: usize, fl: u32) -> u32;
        fn waveOutPrepareHeader(h: usize, p: *mut Hdr, n: u32) -> u32;
        fn waveOutUnprepareHeader(h: usize, p: *mut Hdr, n: u32) -> u32;
        fn waveOutWrite(h: usize, p: *mut Hdr, n: u32) -> u32;
        fn waveOutReset(h: usize) -> u32;
        fn waveOutClose(h: usize) -> u32;
        fn waveInOpen(h: *mut usize, id: u32, f: *const Format, cb: usize, u: usize, fl: u32) -> u32;
        fn waveInPrepareHeader(h: usize, p: *mut Hdr, n: u32) -> u32;
        fn waveInUnprepareHeader(h: usize, p: *mut Hdr, n: u32) -> u32;
        fn waveInAddBuffer(h: usize, p: *mut Hdr, n: u32) -> u32;
        fn waveInStart(h: usize) -> u32;
        fn waveInReset(h: usize) -> u32;
        fn waveInClose(h: usize) -> u32;
        fn waveInGetNumDevs() -> u32;
        fn waveInMessage(h: usize, m: u32, a: usize, b: usize) -> u32;
    }

    fn fmt() -> Format {
        Format { tag: 1, ch: 2, rate: SR as u32, bytes: SR as u32 * 4, align: 4, bits: 16, extra: 0 }
    }

    const N: usize = 5;
    const LEN: usize = 960; // 20 мс

    pub struct Out {
        h: usize,
        bufs: Vec<Box<[[i16; 2]; LEN]>>,
        hdr: Vec<Box<Hdr>>,
        cur: usize,
    }

    impl Out {
        pub fn open() -> Option<Out> {
            let mut h = 0;
            if unsafe { waveOutOpen(&mut h, u32::MAX, &fmt(), 0, 0, 0) } != 0 {
                return None;
            }
            let mut o = Out { h, bufs: vec![], hdr: vec![], cur: 0 };
            for _ in 0..N {
                let mut b = Box::new([[0i16; 2]; LEN]);
                let mut p = Box::new(Hdr {
                    data: b.as_mut_ptr() as *mut u8,
                    len: (LEN * 4) as u32,
                    recorded: 0,
                    user: 0,
                    flags: 0,
                    loops: 0,
                    next: std::ptr::null_mut(),
                    res: 0,
                });
                unsafe { waveOutPrepareHeader(h, &mut *p, HDR) };
                p.flags |= DONE;
                o.bufs.push(b);
                o.hdr.push(p);
            }
            Some(o)
        }
        fn done(&self, i: usize) -> bool {
            unsafe { std::ptr::read_volatile(&self.hdr[i].flags) & DONE != 0 }
        }
        pub fn free(&mut self) -> Option<&mut [[i16; 2]]> {
            if self.done(self.cur) { Some(&mut self.bufs[self.cur][..]) } else { None }
        }
        pub fn send(&mut self) {
            let i = self.cur;
            self.hdr[i].flags &= !DONE;
            if unsafe { waveOutWrite(self.h, &mut *self.hdr[i], HDR) } != 0 {
                self.hdr[i].flags |= DONE;
            }
            self.cur = (i + 1) % N;
        }
        pub fn idle(&self) -> bool {
            (0..N).all(|i| self.done(i))
        }
    }

    impl Drop for Out {
        fn drop(&mut self) {
            unsafe {
                waveOutReset(self.h);
                for p in &mut self.hdr {
                    waveOutUnprepareHeader(self.h, &mut **p, HDR);
                }
                waveOutClose(self.h);
            }
        }
    }

    pub fn hurry() {
        #[link(name = "kernel32")]
        extern "system" {
            fn GetCurrentProcess() -> isize;
            fn SetPriorityClass(h: isize, c: u32) -> i32;
        }
        unsafe { SetPriorityClass(GetCurrentProcess(), 0x80) };
    }

    /// Номер пристрою winmm за GUID Windows; не знайшли — типовий
    fn mic(guid: &str) -> u32 {
        let guid = guid.to_lowercase();
        if guid.is_empty() {
            return u32::MAX;
        }
        for i in 0..unsafe { waveInGetNumDevs() } {
            let (mut n, mut b) = (0u32, [0u16; 256]);
            unsafe {
                // DRV_QUERYFUNCTIONINSTANCEIDSIZE, DRV_QUERYFUNCTIONINSTANCEID
                if waveInMessage(i as usize, 0x812, &mut n as *mut _ as usize, 0) != 0 || n as usize > 512 {
                    continue;
                }
                if waveInMessage(i as usize, 0x811, b.as_mut_ptr() as usize, n as usize) != 0 {
                    continue;
                }
            }
            if String::from_utf16_lossy(&b).to_lowercase().contains(&guid) {
                return i;
            }
        }
        u32::MAX
    }

    pub fn record(sec: f32, guid: &str) -> Result<Vec<[f32; 2]>, String> {
        let mut h = 0;
        let r = unsafe { waveInOpen(&mut h, mic(guid), &fmt(), 0, 0, 0) };
        if r != 0 {
            return Err(format!("mic {r}"));
        }
        let n = (sec * SR) as usize;
        let mut b = vec![[0i16; 2]; n];
        let mut p = Box::new(Hdr {
            data: b.as_mut_ptr() as *mut u8,
            len: (n * 4) as u32,
            recorded: 0,
            user: 0,
            flags: 0,
            loops: 0,
            next: std::ptr::null_mut(),
            res: 0,
        });
        unsafe {
            waveInPrepareHeader(h, &mut *p, HDR);
            waveInAddBuffer(h, &mut *p, HDR);
            waveInStart(h);
            let t = std::time::Instant::now();
            while std::ptr::read_volatile(&p.flags) & DONE == 0 && t.elapsed().as_secs_f32() < sec + 3.0 {
                std::thread::sleep(std::time::Duration::from_millis(20));
            }
            waveInReset(h);
            waveInUnprepareHeader(h, &mut *p, HDR);
            waveInClose(h);
        }
        b.truncate(p.recorded as usize / 4);
        if b.is_empty() {
            return Err("mic silent".into());
        }
        Ok(b.into_iter().map(|s| s.map(|x| x as f32 / 32768.0)).collect())
    }
}

#[cfg(not(windows))]
mod wave {
    pub struct Out;
    impl Out {
        pub fn open() -> Option<Out> {
            None
        }
        pub fn free(&mut self) -> Option<&mut [[i16; 2]]> {
            None
        }
        pub fn send(&mut self) {}
        pub fn idle(&self) -> bool {
            true
        }
    }
    pub fn hurry() {}
    pub fn record(_: f32, _: &str) -> Result<Vec<[f32; 2]>, String> {
        Err("windows".into())
    }
}
