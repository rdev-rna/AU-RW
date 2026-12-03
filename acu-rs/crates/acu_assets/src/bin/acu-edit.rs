//! First writer: change bytes inside one resource and emit a loadable archive.
//!
//! The approach is deliberately minimal so that everything it does not touch is provably
//! untouched: the original file is copied, the edited entry's 20-byte table record
//! (`u64 offset, u64 id, u32 stored_length`) is repointed at an appended new payload, and
//! every other byte of the file stays where it was. No table rebuild, no relocation.
//!
//! The edited entry's frames are re-emitted by `frame_write`, so unchanged blocks keep
//! their exact stored bytes and changed blocks are re-compressed with LZO. An Adler-32
//! over the stored bytes is written for every TOC block, and LZO blocks carry one in
//! default mode too, which is what the reader verifies.
//!
//! Usage:
//!   acu-edit ARCHIVE --entry N --package-offset OFF --hex AABB --out FILE
//!     [--frame K]        which frame to edit (default 1 = the resource payload frame)
//!     [--verify]         after writing, re-open and check every other entry is identical
use acu_assets::{Limits, Result, forge::Forge, frame_write};
use serde_json::json;
use std::fs;

fn adler32(data: &[u8]) -> u32 {
    let (mut a, mut b) = (0u32, 0u32);
    for chunk in data.chunks(5552) {
        for byte in chunk {
            a += u32::from(*byte);
            b += a;
        }
        a %= 65521;
        b %= 65521;
    }
    b << 16 | a
}

fn hex_bytes(text: &str) -> Result<Vec<u8>> {
    let clean: String = text.chars().filter(|c| !c.is_whitespace()).collect();
    if clean.len() % 2 != 0 {
        return Err("--hex needs an even number of digits".into());
    }
    let mut out = Vec::with_capacity(clean.len() / 2);
    for pair in clean.as_bytes().chunks(2) {
        let text = std::str::from_utf8(pair)?;
        out.push(u8::from_str_radix(text, 16).map_err(|_| format!("bad hex {text:?}"))?);
    }
    Ok(out)
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let path = args.first().ok_or(
        "usage: acu-edit ARCHIVE --entry N --package-offset OFF --hex AABB --out FILE [--frame K] [--verify]",
    )?;
    let mut entry_index: Option<usize> = None;
    let mut offset: Option<usize> = None;
    let mut hex: Option<String> = None;
    let mut out: Option<String> = None;
    let mut frame_index: usize = 1;
    let mut verify = false;
    let mut i = 1;
    while i < args.len() {
        let value = args.get(i + 1);
        match args[i].as_str() {
            "--entry" => entry_index = Some(value.ok_or("--entry needs a value")?.parse()?),
            "--package-offset" | "--payload-offset" => offset = Some(value.ok_or("--package-offset needs a value")?.parse()?),
            "--hex" => hex = Some(value.ok_or("--hex needs a value")?.clone()),
            "--out" => out = Some(value.ok_or("--out needs a value")?.clone()),
            "--frame" => frame_index = value.ok_or("--frame needs a value")?.parse()?,
            "--verify" => {
                verify = true;
                i += 1;
                continue;
            }
            other => return Err(format!("unknown argument {other:?}").into()),
        }
        i += 2;
    }
    let entry_index = entry_index.ok_or("--entry is required")?;
    let offset = offset.ok_or("--payload-offset is required")?;
    let hex = hex.ok_or("--hex is required")?;
    let out = out.ok_or("--out is required")?;
    let patch = hex_bytes(&hex)?;

    let limits = Limits::default();
    let original = fs::read(path)?;
    let mut forge = Forge::open(path, limits)?;
    let record = forge.entries[entry_index].clone();
    let raw = forge.raw(entry_index)?;
    let mut parsed = frame_write::parse_entry(&raw, limits)?;
    if frame_index >= parsed.frames.len() {
        return Err(format!("entry {entry_index} has {} frames", parsed.frames.len()).into());
    }

    // Decode every frame into one buffer - the package's logical content - apply the edit
    // there, then re-split by each frame's decoded length. Editing one frame in isolation
    // is wrong: the resource envelope spans the concatenation, which is how an edit at the
    // wrong offset produced "unsupported resource header flag".
    let mut full = Vec::new();
    for frame in &parsed.frames {
        for block in &frame.blocks {
            match block {
                frame_write::Block::Raw { stored } => full.extend_from_slice(stored),
                frame_write::Block::Lzo { decoded_len, stored, .. } => {
                    let mut buffer = vec![0u8; *decoded_len];
                    let written = lzokay::decompress::decompress(stored, &mut buffer)
                        .map_err(|e| format!("decompress: {e:?}"))?;
                    if written != *decoded_len {
                        return Err("block decode size mismatch".into());
                    }
                    full.extend_from_slice(&buffer);
                }
            }
        }
    }
    if offset + patch.len() > full.len() {
        return Err(format!(
            "edit at {offset}..{} is past the package length {}",
            offset + patch.len(),
            full.len()
        )
        .into());
    }
    let before = full[offset..offset + patch.len()].to_vec();
    full[offset..offset + patch.len()].copy_from_slice(&patch);

    // Re-block: keep block boundaries and unchanged bytes; only changed blocks re-emit.
    let mut cursor = 0usize;
    for frame in parsed.frames.iter_mut() {
        let mut rebuilt = Vec::with_capacity(frame.blocks.len());
        for block in &frame.blocks {
            let length = block.decoded_len();
            let slice = &full[cursor..cursor + length];
            cursor += length;
            let original_slice = match block {
                frame_write::Block::Raw { stored } => stored.clone(),
                frame_write::Block::Lzo { decoded_len, stored, .. } => {
                    let mut buffer = vec![0u8; *decoded_len];
                    lzokay::decompress::decompress(stored, &mut buffer)
                        .map_err(|e| format!("decompress: {e:?}"))?;
                    buffer
                }
            };
            if original_slice == slice {
                rebuilt.push(block.clone());
                continue;
            }
            match lzokay::compress::compress(slice) {
                Ok(stored) if stored.len() < slice.len() => {
                    let checksum = adler32(&stored);
                    rebuilt.push(frame_write::Block::Lzo {
                        decoded_len: slice.len(),
                        checksum,
                        stored,
                    });
                }
                // Incompressible: store raw, which the reader accepts in both modes.
                _ => rebuilt.push(frame_write::Block::Raw {
                    stored: slice.to_vec(),
                }),
            }
        }
        frame.blocks = rebuilt;
    }
    let new_bytes = parsed.encode();

    // Copy the archive, repoint the entry record, append the new payload.
    let mut output = original.clone();
    let new_offset = output.len() as u64;
    let mut record_bytes = Vec::with_capacity(20);
    record_bytes.extend_from_slice(&new_offset.to_le_bytes());
    record_bytes.extend_from_slice(&u64::from_str_radix(&record.file_id, 16)?.to_le_bytes());
    record_bytes.extend_from_slice(&(new_bytes.len() as u32).to_le_bytes());
    let at = record.record_offset as usize;
    if at + 20 > output.len() {
        return Err("entry record offset is outside the file".into());
    }
    output[at..at + 20].copy_from_slice(&record_bytes);
    output.extend_from_slice(&new_bytes);
    fs::write(&out, &output)?;

    let mut report = json!({
        "archive": path,
        "out": out,
        "entry": entry_index,
        "file_id": record.file_id,
        "frame": frame_index,
        "payload_offset": offset,
        "before": before.iter().map(|b| format!("{b:02x}")).collect::<String>(),
        "after": patch.iter().map(|b| format!("{b:02x}")).collect::<String>(),
        "old_stored_length": record.stored_length,
        "new_stored_length": new_bytes.len(),
        "old_offset": record.offset,
        "new_offset": new_offset,
        "file_length": output.len(),
    });

    if verify {
        // The oracle: every other entry must be byte-identical, and the edited entry must
        // decode to content differing only where intended.
        let mut check = Forge::open(&out, limits)?;
        let mut identical = 0usize;
        let mut differing = Vec::new();
        for index in 0..forge.entries.len() {
            let before_raw = forge.raw(index)?;
            let after_raw = check.raw(index)?;
            if before_raw == after_raw {
                identical += 1;
            } else if index != entry_index {
                differing.push(index);
            }
        }
        let reedited = frame_write::parse_entry(&check.raw(entry_index)?, limits)?;
        let mut new_decoded = Vec::new();
        for frame in &reedited.frames {
            for block in &frame.blocks {
                match block {
                    frame_write::Block::Raw { stored } => new_decoded.extend_from_slice(stored),
                    frame_write::Block::Lzo { decoded_len, stored, .. } => {
                        let mut buffer = vec![0u8; *decoded_len];
                        lzokay::decompress::decompress(stored, &mut buffer)
                            .map_err(|e| format!("decompress: {e:?}"))?;
                        new_decoded.extend_from_slice(&buffer);
                    }
                }
            }
        }
        let edits_only_at_offset = new_decoded.len() == full.len()
            && new_decoded
                .iter()
                .zip(full.iter())
                .enumerate()
                .all(|(at, (a, b))| at >= offset && at < offset + patch.len() || a == b);
        report["verify"] = json!({
            "entries": forge.entries.len(),
            "byte_identical": identical,
            "unexpected_differences": differing,
            "edited_entry_decoded_length": new_decoded.len(),
            "difference_is_only_at_the_edit": edits_only_at_offset,
        });
    }
    println!("{}", serde_json::to_string_pretty(&report)?);
    Ok(())
}
