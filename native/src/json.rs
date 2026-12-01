//! Мінімальний JSON для стану тесту (без serde — без залежностей) і запис «через тимчасовий файл»,
//! як hwtests._write: читач ніколи не бачить напівзаписаний файл.

use std::fmt::Write as _;
use std::fs;
use std::io::Write as _;

pub enum V {
    Null,
    Bool(bool),
    Int(i64),
    Num(f64, usize), // значення і кількість знаків після коми (як round(x, n) у Python)
    Str(String),
    Arr(Vec<V>),
    Obj(Obj),
}

pub struct Obj(Vec<(String, V)>);

impl Obj {
    pub fn new() -> Self {
        Obj(Vec::new())
    }

    pub fn set(&mut self, k: &str, v: V) -> &mut Self {
        if let Some(e) = self.0.iter_mut().find(|(n, _)| n == k) {
            e.1 = v;
        } else {
            self.0.push((k.to_string(), v));
        }
        self
    }

    pub fn render(&self) -> String {
        let mut s = String::new();
        obj_into(&mut s, self);
        s
    }
}

impl Default for Obj {
    fn default() -> Self {
        Obj::new()
    }
}

fn obj_into(s: &mut String, o: &Obj) {
    s.push('{');
    for (i, (k, v)) in o.0.iter().enumerate() {
        if i > 0 {
            s.push_str(", ");
        }
        str_into(s, k);
        s.push_str(": ");
        val_into(s, v);
    }
    s.push('}');
}

/// round(x, n) у Python для показу: Rust форматує точно за десятковим значенням, тож результат той самий з точністю
/// до останнього знака (на рідкісних «рівно .5» — сусіднє значення, для мікросекунд це неважливо).
pub fn num(x: f64, n: usize) -> V {
    V::Num(x, n)
}

fn val_into(s: &mut String, v: &V) {
    match v {
        V::Null => s.push_str("null"),
        V::Bool(b) => s.push_str(if *b { "true" } else { "false" }),
        V::Int(i) => {
            let _ = write!(s, "{i}");
        }
        V::Num(x, n) => {
            if x.is_finite() {
                let _ = write!(s, "{:.*}", *n, x);
            } else {
                s.push_str("null");
            }
        }
        V::Str(t) => str_into(s, t),
        V::Arr(a) => {
            s.push('[');
            for (i, x) in a.iter().enumerate() {
                if i > 0 {
                    s.push_str(", ");
                }
                val_into(s, x);
            }
            s.push(']');
        }
        V::Obj(o) => obj_into(s, o),
    }
}

fn str_into(s: &mut String, t: &str) {
    s.push('"');
    for c in t.chars() {
        match c {
            '"' => s.push_str("\\\""),
            '\\' => s.push_str("\\\\"),
            '\n' => s.push_str("\\n"),
            '\r' => s.push_str("\\r"),
            '\t' => s.push_str("\\t"),
            c if (c as u32) < 0x20 => {
                let _ = write!(s, "\\u{:04x}", c as u32);
            }
            c => s.push(c),
        }
    }
    s.push('"');
}

/// Як hwtests._write: помилка запису не зупиняє тест (програма покаже «процес зник без підсумку»).
/// 7.3: на Windows заміна не вдається, поки OptimaX саме читає файл, — тоді ще раз (підсумок — до ~2 с), інакше
/// «done» губився б, а тест виглядав як збій.
pub fn write_atomic(path: &str, obj: &Obj) {
    let tmp = format!("{path}.tmp");
    let text = obj.render();
    let ok = fs::File::create(&tmp).and_then(|mut f| f.write_all(text.as_bytes()));
    if ok.is_err() {
        return;
    }
    let tries = if text.contains("\"state\": \"running\"") { 3 } else { 100 };
    for _ in 0..tries {
        if fs::rename(&tmp, path).is_ok() {
            return;
        }
        std::thread::sleep(std::time::Duration::from_millis(20));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn renders_like_json() {
        let mut o = Obj::new();
        o.set("a", V::Int(1)).set("b", num(1.25, 1)).set("c", V::Str("x\"y\\\n".into()));
        o.set("d", V::Arr(vec![V::Null, V::Bool(true), num(f64::NAN, 1)])).set("a", V::Int(2));
        assert_eq!(o.render(), r#"{"a": 2, "b": 1.2, "c": "x\"y\\\n", "d": [null, true, null]}"#);
    }
}
