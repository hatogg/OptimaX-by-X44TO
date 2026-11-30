//! optimax-native — швидкі фонові процеси OptimaX на Rust. Той самий інтерфейс, що й у Python-версії
//! (OptimaX.exe --hw-test=<тест> --out=<json> …), тож програма лише вибирає, який exe запустити, а якщо цього немає
//! чи він не пройшов самоперевірку — працює Python-версія, як раніше.
//!
//!   optimax-native --self-test                                  — {"ok": true, "version": …, "tests": […]}
//!   optimax-native --hw-test=latency_stall --out=<json> --seconds=60

mod json;
mod stall;
mod win;

use json::{write_atomic, Obj, V};
use std::collections::HashMap;
use std::time::Instant;

pub const VERSION: &str = env!("CARGO_PKG_VERSION");
const TESTS: [&str; 1] = ["latency_stall"];

fn args() -> HashMap<String, String> {
    let mut out = HashMap::new();
    for a in std::env::args().skip(1) {
        if let Some(rest) = a.strip_prefix("--") {
            match rest.split_once('=') {
                Some((k, v)) => out.insert(k.to_string(), v.to_string()),
                None => out.insert(rest.to_string(), String::new()),
            };
        }
    }
    out
}

/// Самоперевірка: лічильник часу йде вперед і має субмікросекундну роздільність; відповідь — один рядок JSON.
fn self_test() -> i32 {
    let a = Instant::now();
    let mut b = Instant::now();
    let mut spins = 0u32;
    while b == a && spins < 1_000_000 {
        b = Instant::now();
        spins += 1;
    }
    let step_ns = b.duration_since(a).as_nanos() as i64;
    let ok = b > a && step_ns < 1000;
    let mut o = Obj::new();
    o.set("ok", V::Bool(ok))
        .set("version", V::Str(VERSION.into()))
        .set("tests", V::Arr(TESTS.iter().map(|t| V::Str((*t).into())).collect()))
        .set("timer_step_ns", V::Int(step_ns));
    println!("{}", o.render());
    if ok {
        0
    } else {
        1
    }
}

fn error(out: &str, msg: &str) {
    let mut o = Obj::new();
    o.set("state", V::Str("error".into())).set("error", V::Str(msg.chars().take(400).collect()));
    write_atomic(out, &o);
}

fn main() {
    let a = args();
    if a.contains_key("self-test") {
        std::process::exit(self_test());
    }
    let kind = a.get("hw-test").cloned().unwrap_or_default();
    let out = match a.get("out") {
        Some(p) if !p.is_empty() => p.clone(),
        _ => std::env::temp_dir().join("optimax-hwtest.json").to_string_lossy().into_owned(),
    };
    match kind.as_str() {
        "latency_stall" => {
            let seconds = a.get("seconds").and_then(|s| s.parse::<f64>().ok()).filter(|s| *s > 0.0).unwrap_or(60.0);
            stall::run(seconds, &out);
        }
        _ => {
            error(&out, &format!("unknown test {kind}"));
            std::process::exit(2);
        }
    }
}
