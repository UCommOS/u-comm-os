name: Bug report
description: Something in this repository does not behave as its issue, test or documentation says.
labels: ["bug"]
body:
  - type: markdown
    attributes:
      value: |
        UCommOS is pre-alpha: nothing is supported yet. A bug is a reproducible
        difference between what a Story, a test or a document promises and what
        the repository does. Security problems are reported privately (SECURITY.md).
  - type: textarea
    id: what-happened
    attributes:
      label: What happened
      description: The wrong behaviour, with the output or log that shows it.
    validations:
      required: true
  - type: textarea
    id: expected
    attributes:
      label: What was expected
      description: The Story, test or document that promises the other behaviour, with a link.
    validations:
      required: true
  - type: textarea
    id: reproduce
    attributes:
      label: How to reproduce
      description: Commands, step by step, from a fresh clone.
    validations:
      required: true
  - type: input
    id: commit
    attributes:
      label: Commit
      description: The commit the problem was observed on.
    validations:
      required: true
  - type: dropdown
    id: architecture
    attributes:
      label: Architecture
      options:
        - x86_64
        - aarch64
        - both
        - not architecture-specific
    validations:
      required: true
  - type: textarea
    id: environment
    attributes:
      label: Environment
      description: Operating system, Rust toolchain (`rustc --version`), Python version, anything unusual.
  - type: input
    id: story
    attributes:
      label: Related Story
      description: The Story ID or issue number, if known.
