//! Сесія журналу подій ядра (ETW) у реальному часі — як latencytest.etw_child, але події обробляє Rust: без
//! інтерпретатора на кожну подію менше навантаження на систему й менше втрачених подій під час піків.
//! Структури — ті самі, що в _etw_api() (ctypes), поле в поле.

#[cfg(windows)]
use crate::etw::{self, DriverMap, ExecStats};
use crate::json::{write_atomic, Obj, V};

#[cfg_attr(not(windows), allow(dead_code))]
pub struct Opts {
    pub seconds: f64,
    pub irq: bool,
    pub own: Option<&'static str>,
    pub pin: Option<u32>,
}

#[cfg(not(windows))]
pub fn run(_o: Opts, out: &str) {
    let mut o = Obj::new();
    o.set("kind", V::Str("latency_etw".into())).set("state", V::Str("error".into()));
    o.set("error", V::Str("windows only".into()));
    write_atomic(out, &o);
}

#[cfg(windows)]
pub use imp::run;

#[cfg(windows)]
mod imp {
    use super::*;
    use std::ffi::c_void;
    use std::path::Path;
    use std::sync::atomic::{AtomicU64, Ordering};
    use std::sync::{Mutex, OnceLock};
    use std::time::{Duration, Instant};

    type Handle = *mut c_void;

    #[repr(C)]
    #[derive(Clone, Copy, Default)]
    struct Guid {
        d1: u32,
        d2: u16,
        d3: u16,
        d4: [u8; 8],
    }

    impl Guid {
        const fn new(d1: u32, d2: u16, d3: u16, d4: [u8; 8]) -> Self {
            Guid { d1, d2, d3, d4 }
        }
    }

    #[repr(C)]
    #[derive(Default)]
    struct WnodeHeader {
        buffer_size: u32,
        provider_id: u32,
        historical_context: u64,
        time_stamp: i64,
        guid: Guid,
        client_context: u32,
        flags: u32,
    }

    #[repr(C)]
    #[derive(Default)]
    struct Props {
        wnode: WnodeHeader,
        buffer_size: u32,
        minimum_buffers: u32,
        maximum_buffers: u32,
        maximum_file_size: u32,
        log_file_mode: u32,
        flush_timer: u32,
        enable_flags: u32,
        age_limit: i32,
        number_of_buffers: u32,
        free_buffers: u32,
        events_lost: u32,
        buffers_written: u32,
        log_buffers_lost: u32,
        real_time_buffers_lost: u32,
        logger_thread_id: usize,
        log_file_name_offset: u32,
        logger_name_offset: u32,
    }

    #[repr(C)]
    struct PropsBuf {
        p: Props,
        name: [u16; 128],
        file: [u16; 4],
    }

    #[repr(C)]
    struct EventTraceHeader {
        size: u16,
        field_type_flags: u16,
        version: u32,
        thread_id: u32,
        process_id: u32,
        time_stamp: i64,
        guid: Guid,
        processor_time: u64,
    }

    #[repr(C)]
    struct EventTrace {
        header: EventTraceHeader,
        instance_id: u32,
        parent_instance_id: u32,
        parent_guid: Guid,
        mof_data: *mut c_void,
        mof_length: u32,
        client_context: u32,
    }

    #[repr(C)]
    struct SystemTime([u16; 8]);

    #[repr(C)]
    struct TimeZoneInformation {
        bias: i32,
        standard_name: [u16; 32],
        standard_date: SystemTime,
        standard_bias: i32,
        daylight_name: [u16; 32],
        daylight_date: SystemTime,
        daylight_bias: i32,
    }

    #[repr(C)]
    struct TraceLogfileHeader {
        buffer_size: u32,
        version: u32,
        provider_version: u32,
        number_of_processors: u32,
        end_time: i64,
        timer_resolution: u32,
        maximum_file_size: u32,
        log_file_mode: u32,
        buffers_written: u32,
        log_instance_guid: Guid,
        logger_name: *mut u16,
        log_file_name: *mut u16,
        time_zone: TimeZoneInformation,
        boot_time: i64,
        perf_freq: i64,
        start_time: i64,
        reserved_flags: u32,
        buffers_lost: u32,
    }

    type RecordCallback = unsafe extern "system" fn(*mut u8);

    #[repr(C)]
    struct EventTraceLogfileW {
        log_file_name: *mut u16,
        logger_name: *mut u16,
        current_time: i64,
        buffers_read: u32,
        process_trace_mode: u32,
        current_event: EventTrace,
        logfile_header: TraceLogfileHeader,
        buffer_callback: *mut c_void,
        buffer_size: u32,
        filled: u32,
        events_lost: u32,
        event_record_callback: Option<RecordCallback>,
        is_kernel_trace: u32,
        context: *mut c_void,
    }

    #[repr(C)]
    struct Luid {
        low: u32,
        high: i32,
    }

    #[repr(C)]
    struct TokenPrivileges {
        count: u32,
        luid: Luid,
        attr: u32,
    }

    #[link(name = "advapi32")]
    extern "system" {
        fn StartTraceW(handle: *mut u64, name: *const u16, props: *mut PropsBuf) -> u32;
        fn ControlTraceW(handle: u64, name: *const u16, props: *mut PropsBuf, code: u32) -> u32;
        fn OpenTraceW(lf: *mut EventTraceLogfileW) -> u64;
        fn ProcessTrace(handles: *const u64, count: u32, start: *const c_void, end: *const c_void) -> u32;
        fn CloseTrace(handle: u64) -> u32;
        fn OpenProcessToken(process: Handle, access: u32, token: *mut Handle) -> i32;
        fn LookupPrivilegeValueW(system: *const u16, name: *const u16, luid: *mut Luid) -> i32;
        fn AdjustTokenPrivileges(
            t: Handle,
            dis: i32,
            new: *const TokenPrivileges,
            len: u32,
            p: Handle,
            r: Handle,
        ) -> i32;
    }

    #[link(name = "kernel32")]
    extern "system" {
        fn QueryPerformanceFrequency(f: *mut i64) -> i32;
        fn GetCurrentProcess() -> Handle;
        fn SetProcessAffinityMask(h: Handle, mask: usize) -> i32;
        fn CloseHandle(h: Handle) -> i32;
        fn K32EnumDeviceDrivers(arr: *mut *mut c_void, cb: u32, need: *mut u32) -> i32;
        fn K32GetDeviceDriverBaseNameW(base: *mut c_void, name: *mut u16, size: u32) -> u32;
    }

    const SESSION: &str = "OptimaX Latency";
    const IRQ_SESSION: &str = "OptimaX IRQ";
    const KERNEL_SESSION: &str = "NT Kernel Logger";
    // ті самі GUID, що в latencytest.py
    const SESSION_GUID: Guid = Guid::new(0x5b0f3d2a, 0x6c41, 0x4f7e, [0x9a, 0x8e, 0x0b, 0x7d, 0x3c, 0x2e, 0x1f, 0x64]);
    const IRQ_SESSION_GUID: Guid =
        Guid::new(0x8c2a6e19, 0x47d3, 0x4b5f, [0xa1, 0xe0, 0x3d, 0x9b, 0x7f, 0x6c, 0x2a, 0x58]);
    const KERNEL_GUID: Guid = Guid::new(0x9e814aad, 0x3204, 0x11d2, [0x9a, 0x82, 0x00, 0x60, 0x08, 0xa8, 0x69, 0x39]);
    const ERROR_ALREADY_EXISTS: u32 = 183;
    const ERROR_ACCESS_DENIED: u32 = 5;
    const ERROR_NO_SYSTEM_RESOURCES: u32 = 1450;
    const ERROR_INVALID_PARAMETER: u32 = 87;
    const ERROR_NOT_SUPPORTED: u32 = 50;
    const FLAGS: u32 = 0x4 | 0x20 | 0x40; // IMAGE_LOAD | DPC | INTERRUPT
    const INVALID_TRACE: u64 = u64::MAX;

    // 7.4: розміри структур — як у Windows SDK (x64) і в latencytest._etw_api; інша розрядність — не збирається
    #[cfg(not(target_pointer_width = "64"))]
    compile_error!("optimax-native: лише x64 (розміщення EVENT_RECORD і структур ETW)");
    const _: () = assert!(std::mem::size_of::<PropsBuf>() == 384);
    const _: () = assert!(std::mem::size_of::<EventTrace>() == 88);
    const _: () = assert!(std::mem::size_of::<TraceLogfileHeader>() == 280);
    const _: () = assert!(std::mem::size_of::<EventTraceLogfileW>() == 448);

    struct Shared {
        stats: ExecStats,
        dmap: DriverMap,
    }

    static SHARED: OnceLock<Mutex<Shared>> = OnceLock::new();
    static EVENTS: AtomicU64 = AtomicU64::new(0);

    fn wide(s: &str) -> Vec<u16> {
        s.encode_utf16().chain(std::iter::once(0)).collect()
    }

    fn props(name: &str, guid: Guid, kernel: bool, big: bool) -> Box<PropsBuf> {
        let mut b = Box::new(PropsBuf { p: Props::default(), name: [0; 128], file: [0; 4] });
        b.p.wnode.buffer_size = std::mem::size_of::<PropsBuf>() as u32;
        b.p.wnode.flags = 0x0002_0000; // WNODE_FLAG_TRACED_GUID
        b.p.wnode.client_context = 1; // QPC, як InitialTime подій DPC/ISR
        b.p.wnode.guid = guid;
        b.p.buffer_size = 128;
        b.p.minimum_buffers = if big { 64 } else { 16 };
        b.p.maximum_buffers = if big { 512 } else { 64 };
        b.p.flush_timer = 1;
        b.p.log_file_mode = if kernel { 0x100 } else { 0x100 | 0x0200_0000 };
        b.p.enable_flags = FLAGS;
        b.p.logger_name_offset = std::mem::size_of::<Props>() as u32;
        for (i, c) in name.encode_utf16().take(127).enumerate() {
            b.name[i] = c;
        }
        b
    }

    fn stop(name: &str, kernel: bool) -> Option<(u32, u32)> {
        let mut pr = props(name, if kernel { KERNEL_GUID } else { Guid::default() }, kernel, false);
        let n = wide(name);
        // SAFETY: структура з місцем під назву сесії, як вимагає ControlTraceW
        let rc = unsafe { ControlTraceW(0, n.as_ptr(), &mut *pr, 1) };
        if rc != 0 {
            return None;
        }
        Some((pr.p.events_lost, pr.p.real_time_buffers_lost.saturating_add(pr.p.log_buffers_lost)))
    }

    /// 7.4: зупинити сесію за її дескриптором — лише нашу: якщо «NT Kernel Logger» уже зупинили й запустила інша
    /// програма (LatencyMon, WPR), у неї інший дескриптор, і Windows відмовить, а не зупинить чужу сесію.
    fn stop_handle(handle: u64, kernel: bool) -> Option<(u32, u32)> {
        let mut pr = props(KERNEL_SESSION, if kernel { KERNEL_GUID } else { Guid::default() }, kernel, false);
        // SAFETY: структура з місцем під назву сесії; назву не передаємо — сесію визначає дескриптор
        let rc = unsafe { ControlTraceW(handle, std::ptr::null(), &mut *pr, 1) };
        if rc != 0 {
            return None;
        }
        Some((pr.p.events_lost, pr.p.real_time_buffers_lost.saturating_add(pr.p.log_buffers_lost)))
    }

    unsafe extern "system" fn on_event(rec: *mut u8) {
        if rec.is_null() {
            return;
        }
        // SAFETY: Windows передає дійсний EVENT_RECORD (x64: 104 байти) на час виклику
        let head = std::slice::from_raw_parts(rec as *const u8, 104);
        let Some(h) = etw::decode_header(head) else { return };
        EVENTS.fetch_add(1, Ordering::Relaxed);
        let uptr = u64::from_le_bytes(head[96..104].try_into().unwrap_or([0; 8])) as *const u8;
        if uptr.is_null() {
            return;
        }
        let p32 = h.flags & etw::HEADER_32BIT != 0;
        let Some(m) = SHARED.get() else { return };
        if h.class == etw::PERFINFO_GUID && (etw::ISR_OPS.contains(&h.op) || etw::DPC_OPS.contains(&h.op)) {
            let need = if p32 { 12 } else { 16 };
            if (h.ulen as usize) < need {
                return;
            }
            // SAFETY: UserData довжиною UserDataLength належить події на час виклику
            let data = std::slice::from_raw_parts(uptr, need);
            if let Some((initial, routine)) = etw::decode_exec(data, p32) {
                if let Ok(mut g) = m.lock() {
                    let s = &mut *g;
                    s.stats.add(etw::ISR_OPS.contains(&h.op), h.ts, initial, routine, h.cpu as u32, &s.dmap);
                }
            }
        } else if h.class == etw::IMAGE_GUID && etw::IMAGE_OPS.contains(&h.op) && h.ulen > 56 {
            // SAFETY: як вище; не більше 1200 байтів, як у Python
            let data = std::slice::from_raw_parts(uptr, (h.ulen as usize).min(1200));
            if let Some((base, size, pid, name)) = etw::decode_image(data, p32) {
                if pid == 0 {
                    if let Ok(mut g) = m.lock() {
                        g.dmap.add(base, &name, size);
                    }
                }
            }
        }
    }

    fn enable_debug_privilege() {
        let name = wide("SeDebugPrivilege");
        // SAFETY: стандартна послідовність OpenProcessToken → LookupPrivilegeValue → AdjustTokenPrivileges
        unsafe {
            let mut tok: Handle = std::ptr::null_mut();
            if OpenProcessToken(GetCurrentProcess(), 0x0020 | 0x0008, &mut tok) == 0 {
                return;
            }
            let mut tp = TokenPrivileges { count: 1, luid: Luid { low: 0, high: 0 }, attr: 0x2 };
            if LookupPrivilegeValueW(std::ptr::null(), name.as_ptr(), &mut tp.luid) != 0 {
                AdjustTokenPrivileges(tok, 0, &tp, 0, std::ptr::null_mut(), std::ptr::null_mut());
            }
            CloseHandle(tok);
        }
    }

    /// Як latencytest.kernel_modules: адреси й назви модулів ядра (EnumDeviceDrivers, з SeDebugPrivilege).
    fn kernel_modules(dmap: &mut DriverMap) {
        enable_debug_privilege();
        let mut arr: Vec<*mut c_void> = vec![std::ptr::null_mut(); 2048];
        let mut need = 0u32;
        let cb = (arr.len() * std::mem::size_of::<*mut c_void>()) as u32;
        // SAFETY: буфер на 2048 покажчиків, розмір у байтах передано
        if unsafe { K32EnumDeviceDrivers(arr.as_mut_ptr(), cb, &mut need) } == 0 {
            return;
        }
        let n = (need as usize / std::mem::size_of::<*mut c_void>()).min(arr.len());
        let mut buf = [0u16; 260];
        for &addr in &arr[..n] {
            if addr.is_null() {
                continue;
            }
            // SAFETY: буфер на 260 символів
            let len = unsafe { K32GetDeviceDriverBaseNameW(addr, buf.as_mut_ptr(), 260) } as usize;
            if len > 0 {
                dmap.add(addr as u64, &String::from_utf16_lossy(&buf[..len.min(260)]), 0);
            }
        }
    }

    fn write_error(out: &str, err: &str, code: Option<u32>) {
        let mut o = Obj::new();
        o.set("kind", V::Str("latency_etw".into())).set("state", V::Str("error".into()));
        o.set("error", V::Str(err.into())).set("engine", V::Str("rust".into()));
        if let Some(c) = code {
            o.set("code", V::Int(c as i64));
        }
        write_atomic(out, &o);
    }

    fn snapshot(out: &str, state: &str, el: f64, seconds: f64, top: usize, extra: &[(&str, V)]) {
        let Some(m) = SHARED.get() else { return };
        let Ok(g) = m.lock() else { return };
        let mut o = g.stats.state(&g.dmap, EVENTS.load(Ordering::Relaxed), state, el, seconds, top);
        drop(g);
        for (k, v) in extra {
            o.set(
                k,
                match v {
                    V::Int(i) => V::Int(*i),
                    V::Str(s) => V::Str(s.clone()),
                    _ => V::Null,
                },
            );
        }
        write_atomic(out, &o);
    }

    struct SendTrace(u64);
    // SAFETY: дескриптор сесії — просто число; ProcessTrace у власному потоці, як у Python-версії
    unsafe impl Send for SendTrace {}

    pub fn run(o: Opts, out: &str) {
        if let Some(pin) = o.pin.filter(|p| *p < 64) {
            // SAFETY: псевдодескриптор поточного процесу; маска з одним бітом
            unsafe {
                SetProcessAffinityMask(GetCurrentProcess(), 1usize << pin);
            }
        }
        let mut freq = 0i64;
        // SAFETY: покажчик на i64
        unsafe {
            QueryPerformanceFrequency(&mut freq);
        }
        let mut stats = ExecStats::new(freq);
        if o.irq {
            stats.own = Some(o.own.unwrap_or("gpu"));
        }
        let mut dmap = DriverMap::default();
        kernel_modules(&mut dmap);
        let _ = SHARED.set(Mutex::new(Shared { stats, dmap }));
        let (sess, guid) = if o.irq { (IRQ_SESSION, IRQ_SESSION_GUID) } else { (SESSION, SESSION_GUID) };
        stop(sess, false); // сесія, яку лишив аварійно завершений тест
        let mut handle = 0u64;
        let mut name = sess;
        let mut kernel = false;
        let n = wide(sess);
        // SAFETY: структура з місцем під назву сесії
        let mut rc = unsafe { StartTraceW(&mut handle, n.as_ptr(), &mut *props(sess, guid, false, o.irq)) };
        if rc == ERROR_ALREADY_EXISTS {
            stop(sess, false);
            // SAFETY: як вище
            rc = unsafe { StartTraceW(&mut handle, n.as_ptr(), &mut *props(sess, guid, false, o.irq)) };
        }
        if rc == ERROR_INVALID_PARAMETER || rc == ERROR_NOT_SUPPORTED {
            // стара збірка Windows без системних сесій — класичний журнал ядра (якщо він не зайнятий іншою програмою).
            // 7.4: лише тоді; «усі місця для сесій зайняті» (1450) та інші відмови — «зайнято», а не єдиний на всю
            // систему журнал ядра, який після аварійного завершення лишився б увімкненим до перезавантаження
            name = KERNEL_SESSION;
            kernel = true;
            let kn = wide(KERNEL_SESSION);
            // SAFETY: як вище
            rc =
                unsafe { StartTraceW(&mut handle, kn.as_ptr(), &mut *props(KERNEL_SESSION, KERNEL_GUID, true, o.irq)) };
        }
        if rc != 0 {
            let err = match rc {
                ERROR_ACCESS_DENIED => "admin".to_string(),
                ERROR_NO_SYSTEM_RESOURCES | ERROR_ALREADY_EXISTS => "busy".to_string(),
                _ => format!("etw:{rc}"),
            };
            write_error(out, &err, Some(rc));
            return;
        }
        // 7.4: зупинка саме нашої сесії — за дескриптором для журналу ядра, за власною назвою для системної
        let end = move || if kernel { stop_handle(handle, true) } else { stop(name, false) };
        // panic = "abort" не викликає Drop, але гачок паніки спрацьовує: сесія не лишається до перезавантаження
        std::panic::set_hook(Box::new(move |info| {
            eprintln!("{info}");
            let _ = end();
        }));
        let mut lname = wide(name);
        // SAFETY: нульова структура — дійсний початковий стан для OpenTraceW (як ctypes LOGFILE())
        let mut lf: EventTraceLogfileW = unsafe { std::mem::zeroed() };
        lf.logger_name = lname.as_mut_ptr();
        lf.process_trace_mode = 0x100 | 0x1000_0000 | 0x1000; // REAL_TIME | EVENT_RECORD | RAW_TIMESTAMP
        lf.event_record_callback = Some(on_event);
        // SAFETY: lf і lname живуть до кінця функції (CloseTrace нижче)
        let th = unsafe { OpenTraceW(&mut lf) };
        if th == INVALID_TRACE {
            let code = std::io::Error::last_os_error().raw_os_error().unwrap_or(0); // до stop(): він змінить код
            end();
            write_error(out, &format!("open:{code}"), None);
            return;
        }
        let tr = SendTrace(th);
        // 7.4: не spawn (паніка = аварійне завершення з увімкненою сесією), а Builder: не вдалося — зупиняємо сесію
        let worker = match std::thread::Builder::new().spawn(move || {
            let t = tr;
            // SAFETY: дійсний дескриптор з OpenTraceW
            unsafe { ProcessTrace(&t.0, 1, std::ptr::null(), std::ptr::null()) }
        }) {
            Ok(w) => w,
            Err(e) => {
                end();
                // SAFETY: дескриптор з OpenTraceW
                unsafe {
                    CloseTrace(th);
                }
                write_error(out, &format!("thread:{e}"), None);
                return;
            }
        };
        let start = Instant::now();
        let stop_file = format!("{out}.stop");
        let state;
        loop {
            std::thread::sleep(Duration::from_millis(250));
            let el = start.elapsed().as_secs_f64();
            let stop_req = Path::new(&stop_file).exists();
            if el >= o.seconds || stop_req || worker.is_finished() {
                state = if el >= o.seconds {
                    "done"
                } else if stop_req {
                    "cancelled"
                } else {
                    "error"
                };
                break;
            }
            snapshot(out, "running", el, o.seconds, 3, &[]);
        }
        // «NT Kernel Logger» один на систему: якщо нашу сесію вже хтось зупинив і ім'я зайняла інша програма, її
        // дескриптор інший — stop_handle її не зачепить (7.4: раніше в стані «error» не зупиняли зовсім)
        let lost = end();
        let t0 = Instant::now();
        while !worker.is_finished() && t0.elapsed() < Duration::from_secs(10) {
            std::thread::sleep(Duration::from_millis(20));
        }
        let proc_rc = if worker.is_finished() { worker.join().ok() } else { None };
        // SAFETY: дескриптор з OpenTraceW
        unsafe {
            CloseTrace(th);
        }
        if let Some(m) = SHARED.get() {
            if let Ok(mut g) = m.lock() {
                g.stats.finish();
            }
        }
        let mut extra: Vec<(&str, V)> = vec![("session", V::Str(if kernel { "kernel" } else { "system" }.into()))];
        if let Some((ev, buf)) = lost {
            extra.push(("events_lost", V::Int(ev as i64)));
            extra.push(("buffers_lost", V::Int(buf as i64)));
        }
        if state == "error" {
            extra.push(("error", V::Str(format!("process:{}", proc_rc.map_or(-1, |r| r as i64)))));
        }
        snapshot(out, state, start.elapsed().as_secs_f64(), o.seconds, etw::TOP_DRIVERS, &extra);
        drop(lname);
    }
}
