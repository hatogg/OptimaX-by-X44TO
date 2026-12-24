//! Файли, спільні для OptimaX і модуля в audiodg.exe: параметри, рівні, звуки саундпада. Файл, а не іменована
//! пам'ять: налаштування лишаються й тоді, коли OptimaX закрита, а доступ визначає захищена папка.
use std::path::Path;

use std::sync::atomic::{fence, AtomicU32, AtomicU64, Ordering};

pub const MAGIC: u32 = 0x4E53_584F; // "OXSN"
pub const PARAMS: usize = 80;
pub const PARAMS_LEN: usize = 16 + PARAMS * 4;
pub const METER_LEN: usize = 64;
pub const RING: usize = 1 << 17; // 2.7 с при 48 кГц
pub const BOARD_LEN: usize = 64 + RING * 4;

pub struct Map {
    p: *mut u8,
    len: usize,
}

unsafe impl Send for Map {}
unsafe impl Sync for Map {}

#[cfg(unix)]
mod sys {
    use std::os::fd::AsRawFd;
    extern "C" {
        fn mmap(a: *mut u8, l: usize, prot: i32, flags: i32, fd: i32, off: i64) -> *mut u8;
        fn munmap(a: *mut u8, l: usize) -> i32;
    }
    pub fn map(f: &std::fs::File, len: usize, write: bool) -> *mut u8 {
        let p = unsafe { mmap(std::ptr::null_mut(), len, if write { 3 } else { 1 }, 1, f.as_raw_fd(), 0) };
        if p as isize == -1 { std::ptr::null_mut() } else { p }
    }
    pub fn unmap(p: *mut u8, len: usize) {
        unsafe { munmap(p, len) };
    }
}

#[cfg(windows)]
mod sys {
    use std::os::windows::io::AsRawHandle;
    #[link(name = "kernel32")]
    extern "system" {
        fn CreateFileMappingW(f: isize, sa: *const u8, prot: u32, hi: u32, lo: u32, name: *const u16) -> isize;
        fn MapViewOfFile(m: isize, access: u32, hi: u32, lo: u32, len: usize) -> *mut u8;
        fn UnmapViewOfFile(p: *const u8) -> i32;
        fn CloseHandle(h: isize) -> i32;
    }
    pub fn map(f: &std::fs::File, len: usize, write: bool) -> *mut u8 {
        unsafe {
            let m = CreateFileMappingW(f.as_raw_handle() as isize, std::ptr::null(), if write { 4 } else { 2 }, 0, 0,
                                       std::ptr::null());
            if m == 0 {
                return std::ptr::null_mut();
            }
            let p = MapViewOfFile(m, if write { 2 } else { 4 }, 0, 0, len);
            CloseHandle(m);
            p
        }
    }
    pub fn unmap(p: *mut u8, _len: usize) {
        unsafe { UnmapViewOfFile(p) };
    }
}

impl Map {
    /// Файл уже має бути потрібного розміру — інакше None (читання за кінцем файлу впало б)
    pub fn open(path: &Path, len: usize, write: bool) -> Option<Map> {
        let f = std::fs::OpenOptions::new().read(true).write(write).open(path).ok()?;
        if (f.metadata().ok()?.len() as usize) < len {
            return None;
        }
        let p = sys::map(&f, len, write);
        if p.is_null() { None } else { Some(Map { p, len }) }
    }

    fn u32(&self, off: usize) -> &AtomicU32 {
        debug_assert!(off + 4 <= self.len);
        unsafe { &*(self.p.add(off) as *const AtomicU32) }
    }
    fn u64(&self, off: usize) -> &AtomicU64 {
        debug_assert!(off + 8 <= self.len);
        unsafe { &*(self.p.add(off) as *const AtomicU64) }
    }
}

impl Drop for Map {
    fn drop(&mut self) {
        sys::unmap(self.p, self.len);
    }
}

/// mic.bin / out.bin: магія, версія, номер запису (непарний — саме пишуть), кількість, далі числа
pub struct Params {
    map: Map,
    seq: u32,
    pub v: [f32; PARAMS],
}

impl Params {
    pub fn open(path: &Path) -> Option<Params> {
        let map = Map::open(path, PARAMS_LEN, false)?;
        if map.u32(0).load(Ordering::Relaxed) != MAGIC {
            return None;
        }
        let mut p = Params { map, seq: u32::MAX, v: [0.0; PARAMS] };
        p.poll();
        Some(p)
    }

    /// -> true, якщо параметри змінилися. Запис посеред читання — беремо наступного разу
    pub fn poll(&mut self) -> bool {
        let s = self.map.u32(8).load(Ordering::Acquire);
        if s == self.seq || s & 1 == 1 {
            return false;
        }
        let mut v = [0f32; PARAMS];
        for (i, x) in v.iter_mut().enumerate() {
            let f = f32::from_bits(self.map.u32(16 + i * 4).load(Ordering::Relaxed));
            *x = if f.is_finite() { f } else { 0.0 };
        }
        fence(Ordering::Acquire);
        if self.map.u32(8).load(Ordering::Relaxed) != s {
            return false;
        }
        self.v = v;
        self.seq = s;
        true
    }
}

/// meter.bin: рівні для індикаторів на сторінці «Звук»
pub struct Meter(Map);

impl Meter {
    pub fn open(path: &Path) -> Option<Meter> {
        Map::open(path, METER_LEN, true).map(Meter)
    }
    pub fn put(&self, vals: [f32; 4]) {
        for (i, v) in vals.iter().enumerate() {
            self.0.u32(4 + i * 4).store(v.to_bits(), Ordering::Relaxed);
        }
        self.0.u32(0).fetch_add(1, Ordering::Release);
    }
}

/// board.bin: кільце моно 48 кГц. Пише лише optimax-sound.exe; читачів скільки завгодно, у кожного своя позиція
pub struct Board(Map);

impl Board {
    pub fn open(path: &Path, write: bool) -> Option<Board> {
        let m = Map::open(path, BOARD_LEN, write)?;
        if m.u32(0).load(Ordering::Relaxed) == MAGIC { Some(Board(m)) } else { None }
    }
    pub fn head(&self) -> u64 {
        self.0.u64(8).load(Ordering::Acquire)
    }
    fn at(&self, pos: u64) -> &AtomicU32 {
        self.0.u32(64 + (pos as usize & (RING - 1)) * 4)
    }
    pub fn get(&self, pos: u64) -> f32 {
        let f = f32::from_bits(self.at(pos).load(Ordering::Relaxed));
        if f.is_finite() { f.clamp(-2.0, 2.0) } else { 0.0 }
    }
    pub fn write(&self, data: &[f32]) {
        let h = self.0.u64(8).load(Ordering::Relaxed);
        for (i, x) in data.iter().enumerate() {
            self.at(h + i as u64).store(x.to_bits(), Ordering::Relaxed);
        }
        self.0.u64(8).store(h + data.len() as u64, Ordering::Release);
    }
}

pub fn blank(path: &Path, len: usize) -> std::io::Result<()> {
    let mut v = vec![0u8; len];
    v[..4].copy_from_slice(&MAGIC.to_le_bytes());
    v[4..8].copy_from_slice(&1u32.to_le_bytes());
    std::fs::write(path, v)
}

