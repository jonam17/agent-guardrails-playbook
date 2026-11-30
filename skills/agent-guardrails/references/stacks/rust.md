# Rust

## Layer map
| Layer | Tools |
|---|---|
| L1 types/architecture | newtypes, typestate pattern, `#![forbid(unsafe_code)]`, workspace crate boundaries |
| L2 static | Clippy (`-D warnings`, `disallowed_methods`, `disallowed_types`, `disallowed_macros` in `clippy.toml`), `cargo-deny` (dependency bans), `cargo-machete` |
| L3 verification | `cargo test`, proptest/quickcheck, `cargo-fuzz`, Miri, Kani/Prusti (formal), loom (concurrency) |
| Enforcement | CI `cargo clippy --all-targets -- -D warnings && cargo test` |

## Banning APIs
`clippy.toml`: `disallowed-methods = [{ path = "std::thread::sleep", reason = "use the scheduler" }]`.
Crate-level boundaries: split into workspace crates and control the dependency graph in `Cargo.toml`.
