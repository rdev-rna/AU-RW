//! Round-trip oracle for the entry frame encoder.
//!
//! Reads entries, re-encodes their frames and compares byte for byte. This is the gate the
//! writer must pass before any edit is attempted: a writer that cannot reproduce bytes it did
//! not change cannot be trusted to change bytes it did.
//!
//! Usage: acu-roundtrip ARCHIVE [--limit N] [--only ENTRY] [--json]
use acu_assets::{Limits, Result, forge::Forge, frame_write};
use serde_json::json;

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let path = args
        .first()
        .ok_or("usage: acu-roundtrip ARCHIVE [--limit N] [--only ENTRY] [--json]")?;
    let mut limit: usize = 200;
    let mut only: Option<usize> = None;
    let mut json_out = false;
    let mut index = 1;
    while index < args.len() {
        match args[index].as_str() {
            "--limit" => {
                limit = args
                    .get(index + 1)
                    .ok_or("--limit needs a value")?
                    .parse()?;
                index += 2;
            }
            "--only" => {
                only = Some(args.get(index + 1).ok_or("--only needs a value")?.parse()?);
                index += 2;
            }
            "--json" => {
                json_out = true;
                index += 1;
            }
            other => return Err(format!("unknown argument {other:?}").into()),
        }
    }

    let limits = Limits::default();
    let mut forge = Forge::open(path, limits)?;
    let entries: Vec<usize> = match only {
        Some(index) => vec![index],
        None => (0..forge.entries.len().min(limit)).collect(),
    };

    let mut checked = 0usize;
    let mut identical = 0usize;
    let mut failures = Vec::new();
    let mut mode_counts = std::collections::BTreeMap::<String, usize>::new();
    let mut total_stored = 0usize;
    let mut total_decoded = 0usize;

    for index in entries {
        let stored = forge.entries[index].stored_length as usize;
        total_stored += stored;
        let raw = match forge.raw(index) {
            Ok(raw) => raw,
            Err(error) => {
                failures.push(json!({"entry": index, "stage": "read", "error": error.to_string()}));
                continue;
            }
        };
        checked += 1;
        match frame_write::parse_entry(&raw, limits) {
            Ok(entry) => {
                total_decoded += entry.decoded_length();
                for frame in &entry.frames {
                    let mode = format!(
                        "{}{}",
                        if frame.toc { "toc" } else { "default" },
                        if frame.blocks.iter().any(|b| b.compressed()) {
                            "+lzo"
                        } else {
                            "+raw"
                        }
                    );
                    *mode_counts.entry(mode).or_default() += 1;
                }
                let rebuilt = entry.encode();
                if rebuilt == raw {
                    identical += 1;
                } else {
                    let first = raw
                        .iter()
                        .zip(rebuilt.iter())
                        .position(|(a, b)| a != b)
                        .unwrap_or_else(|| raw.len().min(rebuilt.len()));
                    failures.push(json!({
                        "entry": index,
                        "stage": "roundtrip",
                        "original_length": raw.len(),
                        "rebuilt_length": rebuilt.len(),
                        "first_difference": first,
                        "original": raw.get(first..first + 8).map(|s| s.iter().map(|b| format!("{b:02x}")).collect::<String>()),
                        "rebuilt": rebuilt.get(first..first + 8).map(|s| s.iter().map(|b| format!("{b:02x}")).collect::<String>()),
                    }));
                }
            }
            Err(error) => {
                failures.push(json!({"entry": index, "stage": "parse", "error": error.to_string()}));
            }
        }
    }

    let report = json!({
        "archive": path,
        "entries": forge.entries.len(),
        "checked": checked,
        "byte_identical": identical,
        "failures": failures.len(),
        "failure_sample": failures.iter().take(10).collect::<Vec<_>>(),
        "frame_modes": mode_counts,
        "stored_bytes": total_stored,
        "decoded_bytes": total_decoded,
    });
    if json_out {
        println!("{}", serde_json::to_string_pretty(&report)?);
    } else {
        println!(
            "{}: checked {} of {} entries, byte-identical {} ({:.1}%), failures {}",
            path,
            checked,
            forge.entries.len(),
            identical,
            if checked > 0 {
                100.0 * identical as f64 / checked as f64
            } else {
                0.0
            },
            failures.len()
        );
        if let Some(modes) = report.get("frame_modes") {
            println!("frame modes: {modes}");
        }
        for failure in failures.iter().take(6) {
            println!("  {failure}");
        }
    }
    Ok(())
}
