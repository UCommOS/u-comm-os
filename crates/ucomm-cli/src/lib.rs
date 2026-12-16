//! Starter library of the `ucomm` command-line interface.
//!
//! The crate is deliberately dependency-free (M0, story S00.02.01). Its only
//! contract, consumed by CI and later by the `ucomm doctor` command, is the
//! version line: `ucomm <version> (<target triple>)`.

/// The crate version, taken from `Cargo.toml` at compile time.
pub const VERSION: &str = env!("CARGO_PKG_VERSION");

/// The target triple the binary was built for (set by `build.rs`).
pub const TARGET_TRIPLE: &str = env!("UCOMM_TARGET_TRIPLE");

/// The target triple the binary was built for, e.g. `x86_64-unknown-linux-gnu`.
pub fn target_triple() -> &'static str {
    TARGET_TRIPLE
}

/// One line: `ucomm <version> (<target triple>)`.
pub fn version_line() -> String {
    format!("ucomm {VERSION} ({TARGET_TRIPLE})")
}

/// Usage text shown by `--help` and on a usage error.
pub const USAGE: &str = "\
ucomm - the UCommOS command-line interface

Usage:
  ucomm --version    Print the version and the target triple, then exit 0
  ucomm --help       Show this help, then exit 0

Any other argument is a usage error: the usage text goes to stderr and the
exit code is 2. This is the starter command of a pre-alpha project; it does
nothing else yet.";

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn version_line_has_the_contracted_shape() {
        assert_eq!(
            version_line(),
            format!("ucomm {VERSION} ({})", target_triple())
        );
    }

    #[test]
    fn version_line_is_a_single_line() {
        let line = version_line();
        assert!(line.starts_with("ucomm "), "{line}");
        assert!(!line.contains('\n'), "{line:?}");
        assert!(line.ends_with(')'), "{line}");
    }

    #[test]
    fn target_triple_names_architecture_os_and_environment() {
        let parts: Vec<&str> = target_triple().split('-').collect();
        assert!(parts.len() >= 3, "not a target triple: {}", target_triple());
        assert!(
            !parts.iter().any(|part| part.is_empty()),
            "{}",
            target_triple()
        );
    }

    #[test]
    fn target_triple_is_never_empty() {
        assert!(!target_triple().is_empty());
    }

    #[test]
    fn usage_describes_both_flags() {
        assert!(USAGE.contains("--version"));
        assert!(USAGE.contains("--help"));
    }
}
