//! Integration tests: run the built `ucomm` binary exactly as a user would.

use std::process::{Command, Output};

fn run(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_ucomm"))
        .args(args)
        .output()
        .expect("the ucomm binary starts")
}

fn stdout(output: &Output) -> String {
    String::from_utf8(output.stdout.clone()).expect("stdout is UTF-8")
}

fn stderr(output: &Output) -> String {
    String::from_utf8(output.stderr.clone()).expect("stderr is UTF-8")
}

#[test]
fn version_prints_one_line_and_exits_zero() {
    let output = run(&["--version"]);
    assert!(output.status.success(), "stderr: {}", stderr(&output));
    assert_eq!(stdout(&output), format!("{}\n", ucomm_cli::version_line()));
    assert!(stderr(&output).is_empty());
}

#[test]
fn version_line_names_the_architecture_of_the_process_that_runs_it() {
    // Holds natively on x86_64 and on aarch64: the triple in parentheses
    // starts with the architecture of the process, i.e. of the runner.
    let line = stdout(&run(&["--version"]));
    assert!(
        line.contains(&format!("({}-", std::env::consts::ARCH)),
        "{line}"
    );
}

#[test]
fn help_exits_zero_and_describes_the_command() {
    for flag in ["--help", "-h"] {
        let output = run(&[flag]);
        assert!(output.status.success(), "{flag}: {}", stderr(&output));
        let text = stdout(&output);
        assert!(text.contains("Usage"), "{flag}: {text}");
        assert!(
            text.contains("--version") && text.contains("--help"),
            "{flag}: {text}"
        );
        assert!(stderr(&output).is_empty());
    }
}

#[test]
fn unknown_arguments_and_no_arguments_exit_with_2() {
    let cases: &[&[&str]] = &[
        &[],
        &["--bogus"],
        &["run"],
        &["--version", "extra"],
        &["help"],
    ];
    for args in cases {
        let output = run(args);
        assert_eq!(output.status.code(), Some(2), "{args:?}");
        assert!(stdout(&output).is_empty(), "{args:?}");
        assert!(stderr(&output).contains("Usage"), "{args:?}");
    }
}

#[cfg(unix)]
#[test]
fn an_argument_that_is_not_utf8_is_a_usage_error_not_a_crash() {
    use std::ffi::OsStr;
    use std::os::unix::ffi::OsStrExt;

    let output = Command::new(env!("CARGO_BIN_EXE_ucomm"))
        .arg(OsStr::from_bytes(b"--\xff\xfe"))
        .output()
        .expect("the ucomm binary starts");
    assert_eq!(output.status.code(), Some(2));
    assert!(stderr(&output).contains("Usage"));
}
