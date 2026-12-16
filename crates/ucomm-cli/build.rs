//! Exposes the target triple to the crate at compile time without a dependency.
//!
//! Cargo sets `TARGET` for build scripts only; `cargo:rustc-env` hands it to the
//! crate, where `ucomm_cli::target_triple()` returns it.

fn main() {
    let target = std::env::var("TARGET").expect("cargo always sets TARGET for a build script");
    println!("cargo:rustc-env=UCOMM_TARGET_TRIPLE={target}");
    println!("cargo:rerun-if-changed=build.rs");
}
