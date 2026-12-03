//! Inverse of `frame::decode`: reproduce an entry's frame bytes exactly.
//!
//! The reader proves the format; this module proves the format can be *written*. It is the
//! first half of a forge writer and the only part that can be verified today without an LZO
//! compressor: a byte-identical round-trip preserves each block's stored bytes verbatim and
//! only has to reproduce the framing, the block table and the checksums.
//!
//! Two block modes exist (ACU-RE-0002), and both are reproduced:
//!   default (`flags & 0x80000000 == 0`): per block `u8 tag, u32 stored[, u32 decoded, u32
//!   checksum]`, where tag 0 is stored raw (no checksum) and tag 1 is LZO (checksum is
//!   Adler-32 over the *stored* bytes).
//!   table-of-contents: `u32 blocks`, a length table (u16 pairs for version 1, u32 pairs
//!   otherwise), then `u32 checksum` + stored bytes per block.
//!
//! `EntryFrames::roundtrip` is the oracle: parse, re-encode, compare. Any difference is a
//! defect in this module, never in the file.

use crate::frame::MAGIC;
use crate::{Limits, Result, invalid, reader::Reader};
use serde::Serialize;

#[derive(Debug, Clone, Serialize)]
#[serde(tag = "mode", rename_all = "lowercase")]
pub enum Block {
    /// Tag 0: stored bytes are the decoded bytes; no checksum is written.
    Raw { stored: Vec<u8> },
    /// Tag 1: `stored` are LZO bytes, `decoded_len` the expansion size, `checksum` over stored.
    Lzo {
        decoded_len: usize,
        checksum: u32,
        stored: Vec<u8>,
    },
}

impl Block {
    pub fn stored(&self) -> &[u8] {
        match self {
            Block::Raw { stored } => stored,
            Block::Lzo { stored, .. } => stored,
        }
    }

    pub fn decoded_len(&self) -> usize {
        match self {
            Block::Raw { stored } => stored.len(),
            Block::Lzo { decoded_len, .. } => *decoded_len,
        }
    }

    pub fn compressed(&self) -> bool {
        matches!(self, Block::Lzo { .. })
    }
}

#[derive(Debug, Clone, Serialize)]
pub struct Frame {
    pub version: u16,
    pub algorithm: u8,
    pub flags: u32,
    /// TOC mode: `flags & 0x80000000 != 0`.
    pub toc: bool,
    pub blocks: Vec<Block>,
}

impl Frame {
    pub fn decoded_length(&self) -> usize {
        self.blocks.iter().map(Block::decoded_len).sum()
    }

    pub fn stored_length(&self) -> usize {
        8 + 2 + 1 + 4
            + if self.toc {
                let width = if self.version == 1 { 4 } else { 8 };
                4 + self.blocks.len() * width +
                    self.blocks.iter().map(|b| 4 + b.stored().len()).sum::<usize>()
            } else {
                self.blocks
                    .iter()
                    .map(|b| {
                        if b.compressed() {
                            1 + 4 + 4 + 4 + b.stored().len()
                        } else {
                            1 + 4 + b.stored().len()
                        }
                    })
                    .sum::<usize>()
            }
    }

    pub fn encode(&self) -> Vec<u8> {
        let mut out = Vec::with_capacity(self.stored_length());
        out.extend_from_slice(&MAGIC.to_le_bytes());
        out.extend_from_slice(&self.version.to_le_bytes());
        out.push(self.algorithm);
        out.extend_from_slice(&self.flags.to_le_bytes());
        if self.toc {
            out.extend_from_slice(&(self.blocks.len() as u32).to_le_bytes());
            for block in &self.blocks {
                if self.version == 1 {
                    out.extend_from_slice(&(block.decoded_len() as u16).to_le_bytes());
                    out.extend_from_slice(&(block.stored().len() as u16).to_le_bytes());
                } else {
                    out.extend_from_slice(&(block.decoded_len() as u32).to_le_bytes());
                    out.extend_from_slice(&(block.stored().len() as u32).to_le_bytes());
                }
            }
            for block in &self.blocks {
                let checksum = match block {
                    Block::Lzo { checksum, .. } => *checksum,
                    // The reader recomputes and compares the checksum for every TOC block,
                    // including stored ones, so it must be written for both modes.
                    Block::Raw { stored } => {
                        let mut a = 0u32;
                        let mut b = 0u32;
                        for byte in stored.chunks(5552) {
                            for value in byte {
                                a += u32::from(*value);
                                b += a;
                            }
                            a %= 65521;
                            b %= 65521;
                        }
                        b << 16 | a
                    }
                };
                out.extend_from_slice(&checksum.to_le_bytes());
                out.extend_from_slice(block.stored());
            }
        } else {
            for block in &self.blocks {
                match block {
                    Block::Raw { stored } => {
                        out.push(0);
                        out.extend_from_slice(&(stored.len() as u32).to_le_bytes());
                        out.extend_from_slice(stored);
                    }
                    Block::Lzo {
                        decoded_len,
                        checksum,
                        stored,
                    } => {
                        out.push(1);
                        out.extend_from_slice(&(stored.len() as u32).to_le_bytes());
                        out.extend_from_slice(&(*decoded_len as u32).to_le_bytes());
                        out.extend_from_slice(&checksum.to_le_bytes());
                        out.extend_from_slice(stored);
                    }
                }
            }
        }
        out
    }
}

/// Parse one frame, keeping each block's stored bytes so it can be written back.
pub fn parse_frame(r: &mut Reader<'_>, limits: Limits) -> Result<Frame> {
    if r.u64()? != MAGIC {
        return invalid("unsupported compressed frame magic");
    }
    let version = r.u16()?;
    let algorithm = r.u8()?;
    let flags = r.u32()?;
    if !matches!(version, 0..=3) || !matches!(algorithm, 0 | 1) {
        return invalid(format!(
            "unsupported frame version={version}, algorithm={algorithm}, flags={flags:08x}"
        ));
    }
    let toc = flags & 0x80000000 != 0;
    let mut blocks = Vec::new();
    if toc {
        let count = r.u32()? as usize;
        let width = if version == 1 { 4 } else { 8 };
        if count > limits.max_resources || count > r.remaining() / width {
            return invalid("invalid frame block count");
        }
        let mut lengths = Vec::with_capacity(count);
        for _ in 0..count {
            let (decoded, stored) = if version == 1 {
                (r.u16()? as usize, r.u16()? as usize)
            } else {
                (r.u32()? as usize, r.u32()? as usize)
            };
            lengths.push((decoded, stored));
        }
        for (decoded, stored) in lengths {
            let checksum = r.u32()?;
            let bytes = r.take(stored)?.to_vec();
            if decoded == stored {
                blocks.push(Block::Raw { stored: bytes });
            } else {
                blocks.push(Block::Lzo {
                    decoded_len: decoded,
                    checksum,
                    stored: bytes,
                });
            }
        }
    } else {
        while r.remaining() > 0 && matches!(r.bytes[r.position], 0 | 1) {
            if blocks.len() >= limits.max_resources {
                return invalid("default frame block limit exceeded");
            }
            let compressed = r.u8()? == 1;
            let stored = r.u32()? as usize;
            if compressed {
                let decoded = r.u32()? as usize;
                let checksum = r.u32()?;
                blocks.push(Block::Lzo {
                    decoded_len: decoded,
                    checksum,
                    stored: r.take(stored)?.to_vec(),
                });
            } else {
                blocks.push(Block::Raw {
                    stored: r.take(stored)?.to_vec(),
                });
            }
        }
        if blocks.is_empty() {
            return invalid("empty/unsupported default frame");
        }
    }
    Ok(Frame {
        version,
        algorithm,
        flags,
        toc,
        blocks,
    })
}

#[derive(Debug, Clone, Serialize)]
pub struct EntryFrames {
    pub frames: Vec<Frame>,
    /// Bytes after the last frame, preserved verbatim.
    pub trailing: Vec<u8>,
}

impl EntryFrames {
    pub fn encode(&self) -> Vec<u8> {
        let mut out = Vec::new();
        for frame in &self.frames {
            out.extend_from_slice(&frame.encode());
        }
        out.extend_from_slice(&self.trailing);
        out
    }

    /// Total decoded length of every frame (the entry's logical content).
    pub fn decoded_length(&self) -> usize {
        self.frames.iter().map(Frame::decoded_length).sum()
    }
}

pub fn parse_entry(raw: &[u8], limits: Limits) -> Result<EntryFrames> {
    let mut r = Reader::new(raw);
    let mut frames = Vec::new();
    while r.remaining() >= 8 && r.bytes[r.position..r.position + 8] == MAGIC.to_le_bytes() {
        frames.push(parse_frame(&mut r, limits)?);
    }
    Ok(EntryFrames {
        frames,
        trailing: raw[r.position..].to_vec(),
    })
}

/// The oracle: parse an entry and write it back; the result must equal the input.
pub fn roundtrip(raw: &[u8], limits: Limits) -> Result<Vec<u8>> {
    Ok(parse_entry(raw, limits)?.encode())
}
