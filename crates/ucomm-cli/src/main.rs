//! `ucomm`, the UCommOS command-line interface. At M0 it answers `--version`
//! and `--help`; every other invocation is a usage error (exit code 2).

use std::env;
use std::process::ExitCode;

/// The exit code of a usage error (contract: `0` success, `2` usage error).
const USAGE_ERROR: u8 = 2;

fn main() -> ExitCode {
    let owned: Vec<String> = env::args().skip(1).collect();
    let args: Vec<&str> = owned.iter().map(String::as_str).collect();
    match args.as_slice() {
        ["--version"] => {
            println!("{}", ucomm_cli::version_line());
            ExitCode::SUCCESS
        }
        ["--help"] | ["-h"] => {
            println!("{}", ucomm_cli::USAGE);
            ExitCode::SUCCESS
        }
        _ => {
            eprintln!("{}", ucomm_cli::USAGE);
            ExitCode::from(USAGE_ERROR)
        }
    }
}
