//! Вікно налаштувань плагіна VST 2 — окремим процесом: збій плагіна не зачепить ні OptimaX, ні звук. Друкує налаштування так,
//! як їх читає двигун: ChunkData "…" або пари "Назва" число.
use std::ffi::c_void;

type Master = extern "C" fn(*mut c_void, i32, i32, isize, *mut c_void, f32) -> isize;
type Dispatch = extern "C" fn(*mut c_void, i32, i32, isize, *mut c_void, f32) -> isize;

#[repr(C)]
struct Fx {
    magic: i32,
    dispatcher: Dispatch,
    process: usize,
    set: extern "C" fn(*mut c_void, i32, f32),
    get: extern "C" fn(*mut c_void, i32) -> f32,
    programs: i32,
    params: i32,
    ins: i32,
    outs: i32,
    flags: i32,
}

extern "C" fn master(_f: *mut c_void, op: i32, i: i32, v: isize, p: *mut c_void, _o: f32) -> isize {
    let text = |s: &[u8]| {
        if p.is_null() {
            return 0;
        }
        unsafe { std::ptr::copy_nonoverlapping(s.as_ptr(), p as *mut u8, s.len()) };
        1
    };
    match op {
        15 => sys::resize(i, v as i32),
        32 => text(b"X44TO\0"),
        33 => text(b"OptimaX\0"),
        37 if !p.is_null() => (unsafe { std::ffi::CStr::from_ptr(p as *const _) }.to_bytes() == b"sizeWindow") as isize,
        1 => 2400,  // версія VST
        16 => 48000,
        17 => 512,
        _ => 0,
    }
}

const B64: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

pub fn b64(d: &[u8]) -> String {
    let mut s = String::with_capacity(d.len() / 3 * 4 + 4);
    for c in d.chunks(3) {
        let n = (c[0] as u32) << 16 | (*c.get(1).unwrap_or(&0) as u32) << 8 | *c.get(2).unwrap_or(&0) as u32;
        for i in 0..4 {
            s.push(if i <= c.len() { B64[(n >> (18 - 6 * i) & 63) as usize] as char } else { '=' });
        }
    }
    s
}

pub fn unb64(t: &str) -> Vec<u8> {
    let (mut n, mut k, mut o) = (0u32, 0, Vec::new());
    for v in t.bytes().filter_map(|b| B64.iter().position(|x| *x == b)) {
        n = n << 6 | v as u32;
        k += 6;
        if k >= 8 {
            k -= 8;
            o.push((n >> k) as u8);
        }
    }
    o
}

/// "a b" 1 c 2 -> [a b, 1, c, 2]
fn words(t: &str) -> Vec<String> {
    let (mut out, mut cur, mut q) = (vec![], String::new(), false);
    for c in t.chars() {
        match c {
            '"' => q = !q,
            ' ' if !q => {
                if !cur.is_empty() {
                    out.push(std::mem::take(&mut cur));
                }
            }
            _ => cur.push(c),
        }
    }
    if !cur.is_empty() {
        out.push(cur);
    }
    out
}

struct Plug(*mut Fx);

impl Plug {
    fn d(&self, op: i32, v: isize, p: *mut c_void, o: f32) -> isize {
        let i = (op == 23 || op == 24) as i32; // налаштування — програми, а не банку: так само їх читає двигун
        unsafe { ((*self.0).dispatcher)(self.0 as *mut c_void, op, i, v, p, o) }
    }
    fn name(&self, i: i32) -> String {
        let mut b = [0u8; 256];
        unsafe { ((*self.0).dispatcher)(self.0 as *mut c_void, 8, i, 0, b.as_mut_ptr() as *mut c_void, 0.0) };
        b[255] = 0;
        let n = b.iter().position(|x| *x == 0).unwrap_or(0);
        String::from_utf8_lossy(&b[..n]).chars().filter(|c| *c != '"' && !c.is_control()).collect()
    }
    fn load(&self, tail: &str) {
        let w = words(tail);
        let f = unsafe { &*self.0 };
        for p in w.chunks_exact(2) {
            if f.flags & 32 != 0 {
                if p[0] == "ChunkData" {
                    let mut d = unb64(&p[1]);
                    self.d(24, d.len() as isize, d.as_mut_ptr() as *mut c_void, 0.0);
                }
            } else if let Ok(v) = p[1].parse::<f32>() {
                if let Some(i) = (0..f.params.min(4096)).find(|i| self.name(*i) == p[0]) {
                    (f.set)(self.0 as *mut c_void, i, v);
                }
            }
        }
    }
    fn save(&self) -> Result<String, String> {
        let f = unsafe { &*self.0 };
        if f.flags & 32 != 0 {
            let mut p: *const u8 = std::ptr::null();
            let n = self.d(23, 0, &mut p as *mut _ as *mut c_void, 0.0);
            if p.is_null() || n <= 0 || n > 3 << 20 {
                return Err("chunk".into()); // краще старі налаштування, ніж порожні
            }
            let d = unsafe { std::slice::from_raw_parts(p, n as usize) };
            return Ok(format!(" ChunkData \"{}\"", b64(d)));
        }
        Ok((0..f.params.min(4096))
            .map(|i| (self.name(i), (f.get)(self.0 as *mut c_void, i)))
            .filter(|(n, v)| !n.is_empty() && v.is_finite())
            .map(|(n, v)| format!(" \"{n}\" {v}"))
            .collect())
    }
}

/// Вікно; після закриття — save(налаштування), ще до ефекту «закрити»: деякі плагіни саме на ньому й падають.
/// Err("noeditor") — у плагіна немає вікна
pub fn edit(dll: &std::path::Path, tail: &str, title: &str, save: impl Fn(&str) -> Result<(), String>) -> Result<(), String> {
    sys::init();
    let main = sys::load(dll).ok_or("load")?;
    let main: extern "C" fn(Master) -> *mut Fx = unsafe { std::mem::transmute(main) };
    let fx = main(master);
    if fx.is_null() || unsafe { (*fx).magic } != 0x5673_7450 {
        return Err("load".into());
    }
    let p = Plug(fx);
    p.d(0, 0, std::ptr::null_mut(), 0.0);
    p.d(10, 0, std::ptr::null_mut(), 48000.0);
    p.d(11, 512, std::ptr::null_mut(), 0.0);
    p.load(tail);
    if unsafe { (*fx).flags } & 1 != 0 {
        sys::window(&p, title);
    } else if title != "-" {
        return Err("noeditor".into());
    }
    save(&p.save()?)?;
    p.d(1, 0, std::ptr::null_mut(), 0.0);
    Ok(())
}

#[cfg(windows)]
mod sys {
    use super::{c_void, Plug};
    use std::os::windows::ffi::OsStrExt;
    use std::sync::atomic::{AtomicIsize, Ordering::Relaxed};

    #[repr(C)]
    struct Class {
        size: u32,
        style: u32,
        proc_: extern "system" fn(isize, u32, usize, isize) -> isize,
        ex1: i32,
        ex2: i32,
        inst: isize,
        icon: isize,
        cursor: isize,
        brush: isize,
        menu: *const u16,
        name: *const u16,
        small: isize,
    }
    #[repr(C)]
    #[derive(Default)]
    struct Msg {
        h: isize,
        m: u32,
        w: usize,
        l: isize,
        t: u32,
        x: i32,
        y: i32,
        p: u32,
    }
    #[link(name = "kernel32")]
    extern "system" {
        fn LoadLibraryExW(p: *const u16, f: isize, fl: u32) -> isize;
        fn GetProcAddress(m: isize, n: *const u8) -> *const c_void;
        fn GetModuleHandleW(n: *const u16) -> isize;
    }
    #[link(name = "user32")]
    extern "system" {
        fn RegisterClassExW(c: *const Class) -> u16;
        fn CreateWindowExW(ex: u32, c: *const u16, t: *const u16, st: u32, x: i32, y: i32, w: i32, h: i32, p: isize,
                           m: isize, i: isize, l: *const c_void) -> isize;
        fn DefWindowProcW(h: isize, m: u32, w: usize, l: isize) -> isize;
        fn PostQuitMessage(c: i32);
        fn GetMessageW(m: *mut Msg, h: isize, a: u32, b: u32) -> i32;
        fn TranslateMessage(m: *const Msg) -> i32;
        fn DispatchMessageW(m: *const Msg) -> isize;
        fn SetTimer(h: isize, id: usize, ms: u32, f: *const c_void) -> usize;
        fn AdjustWindowRectEx(r: *mut [i32; 4], st: u32, menu: i32, ex: u32) -> i32;
        fn ShowWindow(h: isize, c: i32) -> i32;
        fn DestroyWindow(h: isize) -> i32;
        fn SetForegroundWindow(h: isize) -> i32;
        fn LoadCursorW(i: isize, n: usize) -> isize;
    }

    static WIN: AtomicIsize = AtomicIsize::new(0);
    const STYLE: u32 = 0x02CA_0000; // заголовок, меню, «згорнути», CLIPCHILDREN

    pub fn init() {
        #[link(name = "ole32")]
        extern "system" {
            fn OleInitialize(p: *mut c_void) -> i32;
        }
        unsafe { OleInitialize(std::ptr::null_mut()) };
    }

    /// Плагін просить інший розмір вікна (audioMasterSizeWindow)
    pub fn resize(w: i32, h: i32) -> isize {
        let win = WIN.load(Relaxed);
        if win == 0 || !(1..=8192).contains(&w) || !(1..=8192).contains(&h) {
            return 0;
        }
        let mut b = [0, 0, w, h];
        unsafe {
            AdjustWindowRectEx(&mut b, STYLE, 0, 8);
            SetWindowPos(win, 0, 0, 0, b[2] - b[0], b[3] - b[1], 6);
        }
        1
    }

    fn w(s: &std::ffi::OsStr) -> Vec<u16> {
        s.encode_wide().chain([0]).collect()
    }

    pub fn load(p: &std::path::Path) -> Option<*const c_void> {
        unsafe {
            let m = LoadLibraryExW(w(p.as_os_str()).as_ptr(), 0, 8); // залежності — з папки самого плагіна
            if m == 0 {
                return None;
            }
            let f = GetProcAddress(m, b"VSTPluginMain\0".as_ptr());
            if f.is_null() { None } else { Some(f) }
        }
    }

    extern "system" fn proc_(h: isize, m: u32, wp: usize, l: isize) -> isize {
        unsafe {
            if m == 0x10 {
                PostQuitMessage(0); // WM_CLOSE: спершу плагін закриє свою панель, потім знищимо вікно
                return 0;
            }
            DefWindowProcW(h, m, wp, l)
        }
    }

    pub fn window(p: &Plug, title: &str) {
        unsafe {
            let inst = GetModuleHandleW(std::ptr::null());
            let cls = w("OptimaXPlugin".as_ref());
            RegisterClassExW(&Class {
                size: std::mem::size_of::<Class>() as u32,
                style: 3,
                proc_,
                ex1: 0,
                ex2: 0,
                inst,
                icon: 0,
                cursor: LoadCursorW(0, 32512),
                brush: 5,
                menu: std::ptr::null(),
                name: cls.as_ptr(),
                small: 0,
            });
            let h = CreateWindowExW(8, cls.as_ptr(), w(title.as_ref()).as_ptr(), STYLE, 200, 120, 640, 480, 0, 0, inst,
                                    std::ptr::null());
            WIN.store(h, Relaxed);
            let size = || {
                let mut r: *const [i16; 4] = std::ptr::null(); // верх, ліво, низ, право
                p.d(13, 0, &mut r as *mut _ as *mut c_void, 0.0);
                if !r.is_null() {
                    resize(((*r)[3] - (*r)[1]).max(120) as i32, ((*r)[2] - (*r)[0]).max(60) as i32);
                }
            };
            size();
            p.d(14, 0, h as *mut c_void, 0.0);
            size();
            ShowWindow(h, 5);
            SetForegroundWindow(h);
            SetTimer(h, 1, 30, std::ptr::null());
            let mut m = Msg::default();
            while GetMessageW(&mut m, 0, 0, 0) > 0 {
                if m.m == 0x113 && m.h == h {
                    p.d(19, 0, std::ptr::null_mut(), 0.0);
                }
                TranslateMessage(&m);
                DispatchMessageW(&m);
            }
            p.d(15, 0, std::ptr::null_mut(), 0.0);
            WIN.store(0, Relaxed);
            DestroyWindow(h);
        }
    }
    #[link(name = "user32")]
    extern "system" {
        fn SetWindowPos(h: isize, a: isize, x: i32, y: i32, w: i32, he: i32, f: u32) -> i32;
    }
}

#[cfg(not(windows))]
mod sys {
    extern "C" {
        fn dlopen(p: *const std::ffi::c_char, f: i32) -> *mut super::c_void;
        fn dlsym(h: *mut super::c_void, n: *const u8) -> *mut super::c_void;
    }
    pub fn load(p: &std::path::Path) -> Option<*const super::c_void> {
        let c = std::ffi::CString::new(p.to_str()?).ok()?;
        unsafe {
            let h = dlopen(c.as_ptr(), 2);
            if h.is_null() {
                return None;
            }
            let f = dlsym(h, b"VSTPluginMain\0".as_ptr());
            if f.is_null() { None } else { Some(f as *const _) }
        }
    }
    pub fn window(_p: &super::Plug, _t: &str) {}
    pub fn init() {}
    pub fn resize(_w: i32, _h: i32) -> isize {
        0
    }
}
