//! Функції Windows, оголошені вручну (без крейта windows — без залежностей). Поза Windows — заглушки: програма
//! збирається й проходить тести на Linux (CI), а пріоритет і прив'язка до ядра там просто не змінюються.

#[cfg(windows)]
mod imp {
    use std::ffi::c_void;
    type Handle = *mut c_void;

    #[link(name = "kernel32")]
    extern "system" {
        fn GetCurrentProcess() -> Handle;
        fn GetCurrentThread() -> Handle;
        fn SetPriorityClass(h: Handle, class: u32) -> i32;
        fn SetThreadPriority(h: Handle, prio: i32) -> i32;
        fn SetThreadAffinityMask(h: Handle, mask: usize) -> usize;
        fn GetActiveProcessorCount(group: u16) -> u32;
    }

    const HIGH_PRIORITY_CLASS: u32 = 0x80; // не REALTIME
    const THREAD_PRIORITY_TIME_CRITICAL: i32 = 15;
    const THREAD_PRIORITY_HIGHEST: i32 = 2;
    const ALL_PROCESSOR_GROUPS: u16 = 0xFFFF;

    /// Як os.cpu_count() у Python на Windows.
    pub fn cpu_count() -> usize {
        // SAFETY: функція без аргументів-покажчиків
        let n = unsafe { GetActiveProcessorCount(ALL_PROCESSOR_GROUPS) };
        if n == 0 {
            1
        } else {
            n as usize
        }
    }

    /// Як stall_child: на 3+ ядрах — процес HIGH і потік TIME_CRITICAL, на двоядерних — лише HIGHEST,
    /// щоб не забрати процесор у решти системи.
    pub fn boost_current_thread(cores: usize) {
        // SAFETY: псевдодескриптори поточного процесу й потоку дійсні завжди
        unsafe {
            if cores > 2 {
                SetPriorityClass(GetCurrentProcess(), HIGH_PRIORITY_CLASS);
                SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_TIME_CRITICAL);
            } else {
                SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);
            }
        }
    }

    pub fn pin_current_thread(core: usize) {
        if core < usize::BITS as usize {
            // SAFETY: псевдодескриптор поточного потоку; маска з одним бітом у межах слова
            unsafe {
                SetThreadAffinityMask(GetCurrentThread(), 1usize << core);
            }
        }
    }
}

#[cfg(not(windows))]
mod imp {
    pub fn cpu_count() -> usize {
        std::thread::available_parallelism().map(|n| n.get()).unwrap_or(1)
    }

    pub fn boost_current_thread(_cores: usize) {}

    pub fn pin_current_thread(_core: usize) {}
}

pub use imp::*;
