//! DPC / ISR з журналу подій ядра (ETW) — обчислення, однакові з latencytest.py (ExecStats, DriverMap,
//! driver_kind, _etw_state), щоб Python і Rust давали той самий результат. Тут лише переносима частина: розбір
//! подій і статистика; сесія ETW і зворотний виклик — у etwwin.rs (лише Windows).
//!
//! Перевіряється на будь-якій системі: `optimax-native --etw-replay=<події> --out=<json>` проганяє записані
//! події через ці обчислення, а тест Python порівнює підсумок із ExecStats (tests/test_native.py).

// розбір запису й частина констант потрібні лише сесії на Windows (etwwin.rs) і тестам
#![cfg_attr(not(windows), allow(dead_code))]

use crate::json::{num, Obj, V};
use std::collections::{BTreeMap, HashMap};

pub const BUCKETS_US: [f64; 10] = [10.0, 25.0, 50.0, 100.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0];
pub const TOP_DRIVERS: usize = 8;
const BURST_GAP_US: f64 = 20.0;
const CORE_HORIZON_US: f64 = 50_000.0;
const FINE_STEP: f64 = 1.1;

pub const PERFINFO_GUID: [u8; 16] =
    guid_le(0xce1dbfb4, 0x137e, 0x4da6, [0x87, 0xb0, 0x3f, 0x59, 0xaa, 0x10, 0x2c, 0xbc]);
pub const IMAGE_GUID: [u8; 16] = guid_le(0x2cb15d1d, 0x5fc1, 0x11d2, [0xab, 0xe1, 0x00, 0xa0, 0xc9, 0x11, 0xf5, 0x18]);
pub const ISR_OPS: [u8; 2] = [50, 67];
pub const DPC_OPS: [u8; 3] = [66, 68, 69];
pub const IMAGE_OPS: [u8; 2] = [3, 10];
pub const HEADER_32BIT: u16 = 0x0020;

const fn guid_le(d1: u32, d2: u16, d3: u16, d4: [u8; 8]) -> [u8; 16] {
    let a = d1.to_le_bytes();
    let b = d2.to_le_bytes();
    let c = d3.to_le_bytes();
    [a[0], a[1], a[2], a[3], b[0], b[1], c[0], c[1], d4[0], d4[1], d4[2], d4[3], d4[4], d4[5], d4[6], d4[7]]
}

const DRIVER_KINDS: &[(&str, &[&str])] = &[
    (
        "net",
        &[
            "ndis.sys",
            "tcpip.sys",
            "netio.sys",
            "afd.sys",
            "wdiwifi.sys",
            "nwifi.sys",
            "vwifibus.sys",
            "netwtw",
            "netwbw",
            "rt640x64",
            "rtux64",
            "rtwlan",
            "rtwlane",
            "rt68cx",
            "e1d",
            "e1r",
            "e2f",
            "ixgbe",
            "athw",
            "qcamain",
            "bcmwl",
            "mrvlpcie",
            "netadaptercx",
            "killer",
            "tap0901",
            "wintun",
            "wireguard",
        ],
    ),
    (
        "gpu",
        &[
            "nvlddmkm.sys",
            "amdkmdag.sys",
            "atikmdag.sys",
            "atikmpag.sys",
            "igdkmd",
            "dxgkrnl.sys",
            "dxgmms2.sys",
            "dxgmms1.sys",
            "basicdisplay.sys",
        ],
    ),
    (
        "audio",
        &[
            "hdaudbus.sys",
            "portcls.sys",
            "hdaudio.sys",
            "rtkvhd64.sys",
            "ks.sys",
            "usbaudio",
            "nvhda64v.sys",
            "atihdw",
            "intcaudiobus",
            "intcdaud",
            "intcsst",
        ],
    ),
    (
        "storage",
        &[
            "storport.sys",
            "stornvme.sys",
            "storahci.sys",
            "iastor",
            "ataport.sys",
            "disk.sys",
            "classpnp.sys",
            "ntfs.sys",
            "volsnap.sys",
            "fltmgr.sys",
            "amdsata",
            "rstmwin",
            "secnvme",
            "samsungnvme",
            "nvme",
        ],
    ),
    (
        "usb",
        &[
            "usbxhci.sys",
            "usbport.sys",
            "ucx01000.sys",
            "usbhub3.sys",
            "usbhub.sys",
            "usbehci.sys",
            "hidclass.sys",
            "hidusb.sys",
            "mouclass.sys",
            "kbdclass.sys",
            "i8042prt.sys",
            "amdxhc",
            "iusb3",
        ],
    ),
    (
        "power",
        &[
            "acpi.sys",
            "intelppm.sys",
            "amdppm.sys",
            "processr.sys",
            "pci.sys",
            "cmbatt.sys",
            "battc.sys",
            "intelpep.sys",
            "amdpsp",
            "amdi2c",
        ],
    ),
    (
        "security",
        &[
            "wdfilter.sys",
            "wdnisdrv.sys",
            "mpfilter",
            "klif.sys",
            "aswsp.sys",
            "avgsp",
            "epfwwfp",
            "eamonm",
            "bdselfpr",
            "cyprotectdrv",
            "sentinel",
        ],
    ),
    ("wdf", &["wdf01000.sys"]),
    ("system", &["ntoskrnl.exe", "ntkrnlmp.exe", "hal.dll", "wpprecorder.sys", "cng.sys", "tm.sys", "clfs.sys"]),
];

/// Як latencytest.driver_kind: назва з «.sys/.exe/.dll» — точний збіг, без — початок назви.
pub fn driver_kind(name: &str) -> &'static str {
    let n = name.to_lowercase();
    for (kind, pats) in DRIVER_KINDS {
        for p in pats.iter() {
            let exact = p.ends_with(".sys") || p.ends_with(".exe") || p.ends_with(".dll");
            if n == *p || (!exact && n.starts_with(p)) {
                return kind;
            }
        }
    }
    "other"
}

/// bisect.bisect_left(BUCKETS_US, us)
pub fn bucket(us: f64) -> usize {
    BUCKETS_US.iter().position(|b| us <= *b).unwrap_or(BUCKETS_US.len())
}

pub fn fine_bucket(us: f64) -> i64 {
    (us.max(0.05).ln() / FINE_STEP.ln()).floor() as i64
}

// ───────────────────────── адреса -> драйвер ─────────────────────────
#[derive(Default)]
pub struct DriverMap {
    bases: Vec<u64>,
    items: Vec<(String, u64)>,
}

impl DriverMap {
    pub fn add(&mut self, base: u64, name: &str, size: u64) {
        if base == 0 || name.is_empty() {
            return;
        }
        let name = name.replace('\\', "/");
        let name = name.rsplit('/').next().unwrap_or("").to_string();
        match self.bases.binary_search(&base) {
            Ok(i) => {
                if size != 0 && self.items[i].1 == 0 {
                    self.items[i] = (name, size);
                }
            }
            Err(i) => {
                self.bases.insert(i, base);
                self.items.insert(i, (name, size));
            }
        }
    }

    pub fn len(&self) -> usize {
        self.bases.len()
    }

    pub fn lookup(&self, addr: u64) -> &str {
        if addr == 0 {
            return "";
        }
        let i = self.bases.partition_point(|b| *b <= addr);
        if i == 0 {
            return "";
        }
        let (name, size) = &self.items[i - 1];
        if *size != 0 && addr >= self.bases[i - 1].saturating_add(*size) {
            return "";
        }
        name
    }
}

// ───────────────────────── статистика ─────────────────────────
#[derive(Default, Clone, Copy)]
struct Routine {
    v: [f64; 6], // isr_n, isr_max, isr_sum, dpc_n, dpc_max, dpc_sum
    seq: u64,    // порядок появи — як порядок словника в Python: рівні драйвери в тому самому порядку
}

pub struct ExecStats {
    k: f64,
    routines: HashMap<u64, Routine>,
    pub hist_isr: [u64; 11],
    pub hist_dpc: [u64; 11],
    pub count_isr: u64,
    pub count_dpc: u64,
    pub max_isr: f64,
    pub max_dpc: f64,
    pub bad: u64,
    t0: Option<i64>,
    sec: i64,
    sec_max: f64,
    sec_cpu: HashMap<u32, f64>,
    pub series_max: Vec<f64>,
    pub series_pct: Vec<f64>,
    gap: f64,
    bursts: HashMap<u32, (i64, i64)>,
    pub burst_max: f64,
    core_burst: BTreeMap<u32, f64>,
    cpu_rt: HashMap<(u32, u64), (u64, f64, f64)>,
    // вимір для прив'язки переривань: зайнятість ядер без власних DPC пристрою, об'єднання проміжків
    pub own: Option<&'static str>,
    own_cache: HashMap<u64, bool>,
    horizon: f64,
    core_iv: HashMap<u32, Vec<(i64, i64)>>,
    core_busy: BTreeMap<u32, f64>,
    core_sec: HashMap<u32, BTreeMap<i64, f64>>,
    core_hist: HashMap<u32, BTreeMap<i64, u64>>,
}

impl ExecStats {
    pub fn new(freq: i64) -> Self {
        let k = 1e6 / (if freq > 0 { freq } else { 1 }) as f64;
        ExecStats {
            k,
            routines: HashMap::new(),
            hist_isr: [0; 11],
            hist_dpc: [0; 11],
            count_isr: 0,
            count_dpc: 0,
            max_isr: 0.0,
            max_dpc: 0.0,
            bad: 0,
            t0: None,
            sec: -1,
            sec_max: 0.0,
            sec_cpu: HashMap::new(),
            series_max: Vec::new(),
            series_pct: Vec::new(),
            gap: BURST_GAP_US / k,
            bursts: HashMap::new(),
            burst_max: 0.0,
            core_burst: BTreeMap::new(),
            cpu_rt: HashMap::new(),
            own: None,
            own_cache: HashMap::new(),
            horizon: CORE_HORIZON_US / k,
            core_iv: HashMap::new(),
            core_busy: BTreeMap::new(),
            core_sec: HashMap::new(),
            core_hist: HashMap::new(),
        }
    }

    fn is_own(&mut self, routine: u64, dmap: &DriverMap) -> bool {
        if let Some(g) = self.own_cache.get(&routine) {
            return *g;
        }
        let name = dmap.lookup(routine);
        let g = !name.is_empty() && Some(driver_kind(name)) == self.own;
        if !name.is_empty() {
            self.own_cache.insert(routine, g);
        }
        g
    }

    pub fn add(&mut self, isr: bool, ts: i64, initial: i64, routine: u64, cpu: u32, dmap: &DriverMap) {
        let us = ts.wrapping_sub(initial) as f64 * self.k;
        if !(0.0..=1e6).contains(&us) {
            self.bad += 1;
            return;
        }
        let t0 = *self.t0.get_or_insert(ts);
        let sec = ((ts - t0) as f64 * self.k / 1e6) as i64;
        if sec > self.sec {
            self.close_second(sec);
        }
        if self.own.is_some() && !self.is_own(routine, dmap) {
            self.core_add(cpu, initial, ts, us);
        }
        if isr {
            self.count_isr += 1;
            if us > self.max_isr {
                self.max_isr = us;
            }
            self.hist_isr[bucket(us)] += 1;
        } else {
            self.count_dpc += 1;
            if us > self.max_dpc {
                self.max_dpc = us;
            }
            self.hist_dpc[bucket(us)] += 1;
        }
        let seq = self.routines.len() as u64;
        let r = self.routines.entry(routine).or_insert(Routine { v: [0.0; 6], seq });
        let j = if isr { 0 } else { 3 };
        r.v[j] += 1.0;
        if us > r.v[j + 1] {
            r.v[j + 1] = us;
        }
        r.v[j + 2] += us;
        if us > self.sec_max {
            self.sec_max = us;
        }
        let c = self.cpu_rt.entry((cpu, routine)).or_insert((0, 0.0, 0.0));
        c.0 += 1;
        c.1 += us;
        if us > c.2 {
            c.2 = us;
        }
        *self.sec_cpu.entry(cpu).or_insert(0.0) += us;
        let gap = self.gap;
        let b = match self.bursts.get_mut(&cpu) {
            Some(b) if (b.0 as f64 - gap) <= ts as f64 && initial as f64 <= b.1 as f64 + gap => {
                if initial < b.0 {
                    b.0 = initial;
                }
                if ts > b.1 {
                    b.1 = ts;
                }
                *b
            }
            _ => {
                self.bursts.insert(cpu, (initial, ts));
                (initial, ts)
            }
        };
        let dur = (b.1 - b.0) as f64 * self.k;
        if dur < 1e6 {
            if dur > self.burst_max {
                self.burst_max = dur;
            }
            let cb = self.core_burst.entry(cpu).or_insert(0.0);
            if dur > *cb {
                *cb = dur;
            }
        }
    }

    fn core_add(&mut self, cpu: u32, a0: i64, b0: i64, us: f64) {
        *self.core_hist.entry(cpu).or_default().entry(fine_bucket(us)).or_insert(0) += 1;
        let horizon = self.horizon;
        let iv = self.core_iv.entry(cpu).or_default();
        let (mut a, mut b) = (a0, b0);
        let mut j = iv.len();
        while j > 0 && iv[j - 1].1 >= a {
            j -= 1;
        }
        let mut k = j;
        while k < iv.len() && iv[k].0 <= b {
            a = a.min(iv[k].0);
            b = b.max(iv[k].1);
            k += 1;
        }
        iv.splice(j..k, [(a, b)]);
        let lim = iv[iv.len() - 1].1 as f64 - horizon;
        let mut n = 0;
        while n + 1 < iv.len() && (iv[n].1 as f64) < lim {
            n += 1;
        }
        let closed: Vec<(i64, i64)> = iv.drain(..n).collect();
        for (s, e) in closed {
            self.core_close(cpu, s, e);
        }
    }

    fn core_close(&mut self, cpu: u32, s: i64, e: i64) {
        let us = (e - s) as f64 * self.k;
        *self.core_busy.entry(cpu).or_insert(0.0) += us;
        let t0 = self.t0.unwrap_or(e);
        let sec = (((e - t0) as f64 * self.k / 1e6) as i64).max(0);
        *self.core_sec.entry(cpu).or_default().entry(sec).or_insert(0.0) += us;
    }

    fn close_second(&mut self, sec: i64) {
        if self.sec >= 0 {
            self.series_max.push(round(self.sec_max, 1));
            let mx = self.sec_cpu.values().cloned().fold(None, |m: Option<f64>, v| Some(m.map_or(v, |m| m.max(v))));
            self.series_pct.push(mx.map_or(0.0, |m| round(m / 1e4, 2)));
            for _ in (self.sec + 1)..sec {
                self.series_max.push(0.0);
                self.series_pct.push(0.0);
            }
        }
        self.sec = sec;
        self.sec_max = 0.0;
        self.sec_cpu.clear();
    }

    pub fn finish(&mut self) {
        if self.sec >= 0 {
            self.close_second(self.sec + 1);
        }
        let all: Vec<(u32, Vec<(i64, i64)>)> = self.core_iv.drain().collect();
        for (cpu, iv) in all {
            for (s, e) in iv {
                self.core_close(cpu, s, e);
            }
        }
    }

    pub fn drivers(&self, dmap: &DriverMap, top: usize) -> Vec<V> {
        let mut agg: Vec<(String, [f64; 6])> = Vec::new();
        let mut idx: HashMap<String, usize> = HashMap::new();
        let mut order: Vec<(&u64, &Routine)> = self.routines.iter().collect();
        order.sort_by_key(|(_, r)| r.seq);
        for (addr, r) in order {
            let mut name = dmap.lookup(*addr).to_string();
            if name.is_empty() {
                name = "?".into();
            }
            let i = *idx.entry(name.clone()).or_insert_with(|| {
                agg.push((name.clone(), [0.0; 6]));
                agg.len() - 1
            });
            let a = &mut agg[i].1;
            for j in [0usize, 3] {
                a[j] += r.v[j];
                a[j + 1] = a[j + 1].max(r.v[j + 1]);
                a[j + 2] += r.v[j + 2];
            }
        }
        agg.sort_by(|x, y| {
            let kx = round(x.1[1], 1).max(round(x.1[4], 1));
            let ky = round(y.1[1], 1).max(round(y.1[4], 1));
            ky.partial_cmp(&kx).unwrap_or(std::cmp::Ordering::Equal)
        });
        agg.into_iter()
            .take(top)
            .map(|(n, a)| {
                let mut o = Obj::new();
                o.set("name", V::Str(n.clone()))
                    .set("kind", V::Str(driver_kind(&n).into()))
                    .set("isr_n", V::Int(a[0] as i64))
                    .set("isr_max", num(a[1], 1))
                    .set("isr_sum", V::Int(a[2].round() as i64))
                    .set("dpc_n", V::Int(a[3] as i64))
                    .set("dpc_max", num(a[4], 1))
                    .set("dpc_sum", V::Int(a[5].round() as i64));
                V::Obj(o)
            })
            .collect()
    }

    pub fn cores(&self, dmap: &DriverMap) -> Vec<V> {
        let mut agg: BTreeMap<u32, [f64; 6]> = BTreeMap::new();
        let mut kinds: HashMap<String, bool> = HashMap::new();
        let own = self.own.unwrap_or("gpu");
        for ((cpu, routine), (n, s, mx)) in &self.cpu_rt {
            let name = match dmap.lookup(*routine) {
                "" => "?",
                x => x,
            };
            let is_own = *kinds.entry(name.to_string()).or_insert_with(|| driver_kind(name) == own);
            let a = agg.entry(*cpu).or_insert([0.0; 6]);
            let j = if is_own { 3 } else { 0 };
            a[j] += *n as f64;
            a[j + 1] += s;
            a[j + 2] = a[j + 2].max(*mx);
        }
        let mut n_sec = self.series_max.len() as i64;
        for d in self.core_sec.values() {
            if let Some((last, _)) = d.iter().next_back() {
                n_sec = n_sec.max(last + 1);
            }
        }
        let mut cpus: Vec<u32> = agg.keys().cloned().collect();
        for c in self.core_busy.keys() {
            if !cpus.contains(c) {
                cpus.push(*c);
            }
        }
        cpus.sort_unstable();
        cpus.into_iter()
            .map(|c| {
                let a = agg.get(&c).cloned().unwrap_or([0.0; 6]);
                let secs = self.core_sec.get(&c);
                let series: Vec<V> = (0..n_sec)
                    .map(|i| num(round(secs.and_then(|s| s.get(&i)).cloned().unwrap_or(0.0), 1), 1))
                    .collect();
                let hist: Vec<V> = self
                    .core_hist
                    .get(&c)
                    .map(|h| h.iter().map(|(b, n)| V::Arr(vec![V::Int(*b), V::Int(*n as i64)])).collect())
                    .unwrap_or_default();
                let mut o = Obj::new();
                o.set("cpu", V::Int(c as i64))
                    .set("n", V::Int(a[0] as i64))
                    .set("sum", V::Int(a[1].round() as i64))
                    .set("max", num(a[2], 1))
                    .set("own_n", V::Int(a[3] as i64))
                    .set("own_sum", V::Int(a[4].round() as i64))
                    .set("own_max", num(a[5], 1))
                    .set("busy", num(round(self.core_busy.get(&c).cloned().unwrap_or(0.0), 1), 1))
                    .set("series", V::Arr(series))
                    .set("hist", V::Arr(hist));
                V::Obj(o)
            })
            .collect()
    }

    /// Як latencytest._etw_state.
    pub fn state(&self, dmap: &DriverMap, events: u64, state: &str, el: f64, seconds: f64, top: usize) -> Obj {
        let mut hist = Obj::new();
        hist.set("isr", V::Arr(self.hist_isr.iter().map(|n| V::Int(*n as i64)).collect()))
            .set("dpc", V::Arr(self.hist_dpc.iter().map(|n| V::Int(*n as i64)).collect()));
        let mut cb = Obj::new();
        for (k, v) in &self.core_burst {
            cb.set(&k.to_string(), num(*v, 1));
        }
        let mut o = Obj::new();
        o.set("kind", V::Str("latency_etw".into()))
            .set("state", V::Str(state.into()))
            .set("t", num(el, 1))
            .set("seconds", num(seconds, 1))
            .set("events", V::Int(events as i64))
            .set("isr_n", V::Int(self.count_isr as i64))
            .set("dpc_n", V::Int(self.count_dpc as i64))
            .set("isr_max", num(self.max_isr, 1))
            .set("dpc_max", num(self.max_dpc, 1))
            .set("hist", V::Obj(hist))
            .set("bad", V::Int(self.bad as i64))
            .set("modules", V::Int(dmap.len() as i64))
            .set("drivers", V::Arr(self.drivers(dmap, top)))
            .set("series_max", V::Arr(self.series_max.iter().map(|x| num(*x, 1)).collect()))
            .set("series_pct", V::Arr(self.series_pct.iter().map(|x| num(*x, 2)).collect()))
            .set("burst_max", num(self.burst_max, 1))
            .set("core_burst", V::Obj(cb))
            .set("cores", V::Arr(if state != "running" { self.cores(dmap) } else { Vec::new() }))
            .set("engine", V::Str("rust".into()));
        o
    }
}

pub fn round(x: f64, n: i32) -> f64 {
    let p = 10f64.powi(n);
    (x * p).round() / p
}

// ───────────────────────── розбір запису події ─────────────────────────
/// Поля EVENT_RECORD (x64), як latencytest.decode_header: час, клас, тип події, ядро, прапорці, довжина даних.
pub struct Header {
    pub ts: i64,
    pub class: [u8; 16],
    pub op: u8,
    pub cpu: u8,
    pub flags: u16,
    pub ulen: u16,
}

pub fn decode_header(rec: &[u8]) -> Option<Header> {
    if rec.len() < 104 {
        return None;
    }
    let mut class = [0u8; 16];
    class.copy_from_slice(&rec[24..40]);
    Some(Header {
        ts: i64::from_le_bytes(rec[16..24].try_into().ok()?),
        class,
        op: rec[45],
        cpu: rec[80],
        flags: u16::from_le_bytes([rec[4], rec[5]]),
        ulen: u16::from_le_bytes([rec[86], rec[87]]),
    })
}

/// Дані DPC / ISR: InitialTime і адреса процедури.
pub fn decode_exec(data: &[u8], p32: bool) -> Option<(i64, u64)> {
    let initial = i64::from_le_bytes(data.get(0..8)?.try_into().ok()?);
    let routine = if p32 {
        u32::from_le_bytes(data.get(8..12)?.try_into().ok()?) as u64
    } else {
        u64::from_le_bytes(data.get(8..16)?.try_into().ok()?)
    };
    Some((initial, routine))
}

/// Дані Image: адреса, розмір, процес (0 — ядро) і шлях модуля.
pub fn decode_image(data: &[u8], p32: bool) -> Option<(u64, u64, u32, String)> {
    let (base, size, pid, off) = if p32 {
        (
            u32::from_le_bytes(data.get(0..4)?.try_into().ok()?) as u64,
            u32::from_le_bytes(data.get(4..8)?.try_into().ok()?) as u64,
            u32::from_le_bytes(data.get(8..12)?.try_into().ok()?),
            40,
        )
    } else {
        (
            u64::from_le_bytes(data.get(0..8)?.try_into().ok()?),
            u64::from_le_bytes(data.get(8..16)?.try_into().ok()?),
            u32::from_le_bytes(data.get(16..20)?.try_into().ok()?),
            56,
        )
    };
    let name = if data.len() > off {
        let w: Vec<u16> = data[off..].chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).collect();
        let s = String::from_utf16_lossy(&w);
        s.split('\0').next().unwrap_or("").to_string()
    } else {
        String::new()
    };
    Some((base, size, pid, name))
}

// ───────────────────────── відтворення записаних подій (перевірка) ─────────────────────────
/// Рядки: «F <частота> [own]», «M <адреса> <розмір> <назва>», «E <isr 0|1> <ts> <initial> <процедура> <ядро>».
pub fn replay(text: &str) -> (ExecStats, DriverMap, u64) {
    let mut stats = ExecStats::new(10_000_000);
    let mut dmap = DriverMap::default();
    let mut events = 0u64;
    for line in text.lines() {
        let p: Vec<&str> = line.split_whitespace().collect();
        match p.first() {
            Some(&"F") => {
                stats = ExecStats::new(p.get(1).and_then(|s| s.parse().ok()).unwrap_or(10_000_000));
                stats.own = match p.get(2) {
                    Some(&"gpu") => Some("gpu"),
                    Some(&"usb") => Some("usb"),
                    Some(&"none") => Some("none"),
                    _ => None,
                };
            }
            Some(&"M") if p.len() >= 4 => {
                dmap.add(p[1].parse().unwrap_or(0), p[3], p[2].parse().unwrap_or(0));
            }
            Some(&"E") if p.len() >= 6 => {
                events += 1;
                let isr = p[1] == "1";
                let (ts, initial) = (p[2].parse().unwrap_or(0), p[3].parse().unwrap_or(0));
                stats.add(isr, ts, initial, p[4].parse().unwrap_or(0), p[5].parse().unwrap_or(0), &dmap);
            }
            _ => {}
        }
    }
    stats.finish();
    (stats, dmap, events)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn kinds_and_buckets_like_python() {
        assert_eq!(driver_kind("nvlddmkm.sys"), "gpu");
        assert_eq!(driver_kind("Netwtw10.sys"), "net");
        assert_eq!(driver_kind("USBXHCI.SYS"), "usb");
        assert_eq!(driver_kind("foo.sys"), "other");
        assert_eq!(bucket(10.0), 0);
        assert_eq!(bucket(10.5), 1);
        assert_eq!(bucket(9000.0), 10);
        assert_eq!(fine_bucket(1.0), 0);
        assert_eq!(fine_bucket(1.2), 1);
    }

    #[test]
    fn driver_map_lookup() {
        let mut d = DriverMap::default();
        d.add(1000, r"\SystemRoot\System32\drivers\ndis.sys", 100);
        d.add(5000, "nvlddmkm.sys", 0);
        assert_eq!(d.lookup(1050), "ndis.sys");
        assert_eq!(d.lookup(1100), "");
        assert_eq!(d.lookup(999), "");
        assert_eq!(d.lookup(9_999_999), "nvlddmkm.sys");
    }

    #[test]
    fn nested_interval_counted_once() {
        let mut d = DriverMap::default();
        d.add(1, "acpi.sys", 1);
        d.add(2, "storport.sys", 1);
        let mut s = ExecStats::new(10_000_000);
        s.own = Some("gpu");
        s.add(true, 10_000_150, 10_000_100, 2, 4, &d); // ISR 5 мкс усередині
        s.add(false, 10_000_200, 10_000_000, 1, 4, &d); // DPC 20 мкс
        s.finish();
        assert_eq!(s.core_busy.get(&4).cloned(), Some(20.0));
        assert_eq!(s.count_isr, 1);
        assert_eq!(s.count_dpc, 1);
    }

    #[test]
    fn header_and_payload() {
        let mut rec = vec![0u8; 104];
        rec[4] = 0x20;
        rec[16..24].copy_from_slice(&12345i64.to_le_bytes());
        rec[24..40].copy_from_slice(&PERFINFO_GUID);
        rec[45] = 68;
        rec[80] = 3;
        rec[86] = 16;
        let h = decode_header(&rec).unwrap();
        assert_eq!((h.ts, h.op, h.cpu, h.flags, h.ulen), (12345, 68, 3, 0x20, 16));
        assert_eq!(h.class, PERFINFO_GUID);
        let mut d = vec![0u8; 16];
        d[0..8].copy_from_slice(&777i64.to_le_bytes());
        d[8..16].copy_from_slice(&0xfffff800_0000_1234u64.to_le_bytes());
        assert_eq!(decode_exec(&d, false), Some((777, 0xfffff800_0000_1234)));
        let mut img = vec![0u8; 56];
        img[0..8].copy_from_slice(&0x1000u64.to_le_bytes());
        img[8..16].copy_from_slice(&0x200u64.to_le_bytes());
        for c in "a.sys\0".encode_utf16() {
            img.extend_from_slice(&c.to_le_bytes());
        }
        assert_eq!(decode_image(&img, false), Some((0x1000, 0x200, 0, "a.sys".into())));
    }
}
