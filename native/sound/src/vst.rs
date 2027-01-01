//! Мінімальний інтерфейс VST 2.4 для Equalizer APO (своїми описами, без SDK). Кожен вхід захищено від паніки:
//! збій обробки — звук іде без змін, audiodg.exe живе далі.
use crate::chain::{Feed, Mic, Night};
use crate::shm::{Meter, Params};
use std::ffi::{c_char, c_void};
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::path::PathBuf;

type Master = extern "C" fn(*mut AEffect, i32, i32, isize, *mut c_void, f32) -> isize;

#[repr(C)]
pub struct AEffect {
    magic: i32,
    dispatcher: extern "C" fn(*mut AEffect, i32, i32, isize, *mut c_void, f32) -> isize,
    process: extern "C" fn(*mut AEffect, *const *mut f32, *const *mut f32, i32),
    set_parameter: extern "C" fn(*mut AEffect, i32, f32),
    get_parameter: extern "C" fn(*mut AEffect, i32) -> f32,
    num_programs: i32,
    num_params: i32,
    num_inputs: i32,
    num_outputs: i32,
    flags: i32,
    resvd1: isize,
    resvd2: isize,
    initial_delay: i32,
    real_qualities: i32,
    off_qualities: i32,
    io_ratio: f32,
    object: *mut c_void,
    user: *mut c_void,
    unique_id: i32,
    version: i32,
    process_replacing: extern "C" fn(*mut AEffect, *const *mut f32, *const *mut f32, i32),
    process_double: *const c_void,
    future: [u8; 56],
}

const OPEN: i32 = 0;
const CLOSE: i32 = 1;
const SET_RATE: i32 = 10;
const MAINS: i32 = 12;
const GET_CHUNK: i32 = 23;
const SET_CHUNK: i32 = 24;
const EFFECT_NAME: i32 = 45;
const VENDOR: i32 = 47;
const PRODUCT: i32 = 48;
const VST_VERSION: i32 = 58;
const PIN_CONNECTED: i32 = 4;

struct Plugin {
    master: Master,
    fx: *mut AEffect,
    sr: f32,
    mode: Vec<u8>, // "mic", "out" або "xf1".."xf3" — з ChunkData конфігурації
    params: Option<Params>,
    meter: Option<Meter>,
    mic: Option<Box<Mic>>,
    night: Option<Night>,
    feed: Option<Feed>,
    mono: Vec<f32>,
    stereo: bool,
    left: f32, // ціль і поточна частка лівого каналу
    wl: f32,
    count: usize,
    dead: bool,
}

impl Plugin {
    /// Папка sound: бібліотека лежить у sound\bin, дані — у sound\live
    fn dir() -> PathBuf {
        #[cfg(not(windows))]
        return PathBuf::from(std::env::var("OPTIMAX_SOUND_DIR").unwrap_or_default());
        #[cfg(windows)]
        {
            use std::os::windows::ffi::OsStringExt;
            #[link(name = "kernel32")]
            extern "system" {
                fn GetModuleHandleExW(flags: u32, addr: *const c_void, out: *mut isize) -> i32;
                fn GetModuleFileNameW(m: isize, buf: *mut u16, n: u32) -> u32;
            }
            let mut m = 0isize;
            let mut buf = [0u16; 1024];
            let n = unsafe {
                GetModuleHandleExW(2 | 4, dispatcher as *const c_void, &mut m);
                GetModuleFileNameW(m, buf.as_mut_ptr(), 1024)
            };
            let dll = PathBuf::from(std::ffi::OsString::from_wide(&buf[..n as usize]));
            dll.parent().and_then(|p| p.parent()).map(|p| p.join("live")).unwrap_or_default()
        }
    }

    /// Усе, що виділяє пам'ять і відкриває файли, — тут, до початку обробки
    fn start(&mut self) {
        let d = Plugin::dir();
        self.dead = false;
        self.mic = None;
        self.night = None;
        self.feed = None;
        if let [b'x', b'f', n @ b'1'..=b'3'] = self.mode[..] {
            self.feed = Some(Feed::new(n - b'0', self.sr)); // параметрів у файлі не має: рівень — у самій конфігурації
            return;
        }
        if self.mode == b"out" {
            self.params = Params::open(&d.join("out.bin"));
            self.night = Some(Night::new(self.sr));
            return;
        }
        self.params = Params::open(&d.join("mic.bin"));
        self.meter = Meter::open(&d.join("meter.bin"));
        self.mono = vec![0.0; 16384];
        let pin = (self.master)(self.fx, PIN_CONNECTED, 1, 0, std::ptr::null_mut(), 0.0);
        self.stereo = pin == 0; // мікрофон часто моно: другий вхід порожній, і середнє двох дало б −6 дБ
        if let Some(p) = &self.params {
            self.mic = Some(Box::new(Mic::new(self.sr, &p.v)));
        }
    }

    fn block(&mut self, l: &mut [f32], r: &mut [f32]) {
        if let Some(f) = &mut self.feed {
            f.run(l, r);
            return;
        }
        let Some(p) = &mut self.params else { return };
        let changed = p.poll();
        if let Some(n) = &mut self.night {
            n.run(l, r, p);
            return;
        }
        let Some(m) = &mut self.mic else { return };
        if changed {
            m.set(&p.v);
        }
        let n = l.len();
        let mono = &mut self.mono[..n];
        for i in 0..n {
            mono[i] = l[i];
        }
        if self.stereo {
            // звукова карта з мікрофоном лише в одному з входів: середнє двох дало б −6 дБ — беремо той, де є звук
            let e = |v: &[f32]| v.iter().map(|x| x * x).filter(|x| x.is_finite()).sum::<f32>();
            let (a, b) = (e(l), e(r));
            if a.max(b) > n as f32 * 1e-8 {
                self.left = if a > b * 1000.0 { 1.0 } else if b > a * 1000.0 { 0.0 } else { 0.5 };
            }
            let k = 1.0 / (0.05 * self.sr);
            for i in 0..n {
                self.wl += (self.left - self.wl) * k;
                mono[i] = l[i] * self.wl + r[i] * (1.0 - self.wl);
            }
        }
        m.run(mono);
        l.copy_from_slice(mono);
        r.copy_from_slice(mono);
        self.count += n;
        if self.count as f32 > self.sr * 0.05 {
            self.count = 0;
            if let Some(t) = &self.meter {
                t.put([m.peak_in, m.peak_out, m.agc_gain(), m.vad()]);
            }
            m.peak_in = 0.0;
            m.peak_out = 0.0;
        }
    }
}

unsafe fn plug<'a>(fx: *mut AEffect) -> Option<&'a mut Plugin> {
    if fx.is_null() { None } else { ((*fx).object as *mut Plugin).as_mut() }
}

fn text(ptr: *mut c_void, s: &str) -> isize {
    if !ptr.is_null() {
        unsafe {
            std::ptr::copy_nonoverlapping(s.as_ptr(), ptr as *mut u8, s.len());
            *(ptr as *mut c_char).add(s.len()) = 0;
        }
    }
    1
}

extern "C" fn dispatcher(fx: *mut AEffect, op: i32, _i: i32, val: isize, ptr: *mut c_void, opt: f32) -> isize {
    catch_unwind(AssertUnwindSafe(|| unsafe {
        if op == CLOSE {
            if !fx.is_null() {
                drop(Box::from_raw((*fx).object as *mut Plugin));
                drop(Box::from_raw(fx));
            }
            return 1;
        }
        let Some(p) = plug(fx) else { return 0 };
        match op {
            OPEN => 1,
            SET_RATE => {
                p.sr = if (8000.0..=384000.0).contains(&opt) { opt } else { 48000.0 };
                0
            }
            MAINS => {
                if val == 1 {
                    p.start();
                }
                0
            }
            SET_CHUNK => {
                if !ptr.is_null() && (1..=16).contains(&val) {
                    p.mode = std::slice::from_raw_parts(ptr as *const u8, val as usize).to_vec();
                }
                1
            }
            GET_CHUNK => {
                if ptr.is_null() {
                    return 0;
                }
                *(ptr as *mut *const u8) = p.mode.as_ptr();
                p.mode.len() as isize
            }
            EFFECT_NAME | PRODUCT => text(ptr, "OptimaX Sound"),
            VENDOR => text(ptr, "X44TO"),
            VST_VERSION => 2400,
            _ => 0,
        }
    }))
    .unwrap_or(0)
}

extern "C" fn replacing(fx: *mut AEffect, inp: *const *mut f32, out: *const *mut f32, n: i32) {
    if n <= 0 {
        return;
    }
    let n = n as usize;
    unsafe {
        let (il, ir, ol, or) = (*inp, *inp.add(1), *out, *out.add(1));
        std::ptr::copy(il, ol, n);
        std::ptr::copy(ir, or, n);
        let Some(p) = plug(fx) else { return };
        if p.dead {
            return;
        }
        let l = std::slice::from_raw_parts_mut(ol, n);
        let r = std::slice::from_raw_parts_mut(or, n);
        let _d = Denormals::off();
        let ok = catch_unwind(AssertUnwindSafe(|| {
            for (a, b) in l.chunks_mut(8192).zip(r.chunks_mut(8192)) {
                p.block(a, b);
            }
        }));
        if ok.is_err() {
            p.dead = true;
        }
    }
}

/// Надмалі числа після тиші уповільнюють процесор у рази — скидаємо їх у нуль на час обробки
struct Denormals(u32);

impl Denormals {
    #[allow(deprecated)]
    fn off() -> Denormals {
        #[cfg(target_arch = "x86_64")]
        unsafe {
            use std::arch::x86_64::{_mm_getcsr, _mm_setcsr};
            let old = _mm_getcsr();
            _mm_setcsr(old | 0x8040);
            Denormals(old)
        }
        #[cfg(not(target_arch = "x86_64"))]
        Denormals(0)
    }
}

impl Drop for Denormals {
    #[allow(deprecated)]
    fn drop(&mut self) {
        #[cfg(target_arch = "x86_64")]
        unsafe {
            std::arch::x86_64::_mm_setcsr(self.0)
        };
    }
}

extern "C" fn set_parameter(_: *mut AEffect, _: i32, _: f32) {}
extern "C" fn get_parameter(_: *mut AEffect, _: i32) -> f32 {
    0.0
}

#[no_mangle]
pub extern "C" fn VSTPluginMain(master: Master) -> *mut AEffect {
    let fx = Box::into_raw(Box::new(AEffect {
        magic: 0x5673_7450, // "VstP"
        dispatcher,
        process: replacing,
        set_parameter,
        get_parameter,
        num_programs: 0,
        num_params: 0,
        num_inputs: 2,
        num_outputs: 2,
        flags: 1 << 4 | 1 << 5, // CanReplacing | ProgramChunks
        resvd1: 0,
        resvd2: 0,
        initial_delay: 0,
        real_qualities: 0,
        off_qualities: 0,
        io_ratio: 1.0,
        object: std::ptr::null_mut(),
        user: std::ptr::null_mut(),
        unique_id: 0x4F58_534E, // "OXSN"
        version: 1,
        process_replacing: replacing,
        process_double: std::ptr::null(),
        future: [0; 56],
    }));
    let p = Box::new(Plugin {
        master,
        fx,
        sr: 48000.0,
        mode: b"mic".to_vec(),
        params: None,
        meter: None,
        mic: None,
        night: None,
        feed: None,
        mono: Vec::new(),
        stereo: true,
        left: 0.5,
        wl: 0.5,
        count: 0,
        dead: false,
    });
    unsafe { (*fx).object = Box::into_raw(p) as *mut c_void };
    fx
}
