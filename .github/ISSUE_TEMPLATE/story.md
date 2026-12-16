name: Proposed story
description: Propose new work or a regression. A maintainer triages it into the backlog.
labels: ["enhancement"]
body:
  - type: markdown
    attributes:
      value: |
        The backlog in `docs/backlog/` is the plan of record and GitHub Issues
        are the live ledger. A proposal becomes a Story only after triage: it is
        deduplicated, given a stable ID, acceptance criteria and dependencies,
        and added to the seed through a pull request. Do not widen an existing
        Story with a new proposal; file a new one.
  - type: textarea
    id: problem
    attributes:
      label: Problem
      description: What is missing or wrong today, and for whom.
    validations:
      required: true
  - type: textarea
    id: scope
    attributes:
      label: Proposed scope
      description: The smallest change that solves the problem.
    validations:
      required: true
  - type: textarea
    id: acceptance
    attributes:
      label: Acceptance criteria
      description: What must be observably true when the work is done.
    validations:
      required: true
  - type: textarea
    id: out-of-scope
    attributes:
      label: Out of scope
  - type: textarea
    id: dependencies
    attributes:
      label: Dependencies and related work
      description: Story IDs or issues this depends on, duplicates or supersedes.
  - type: textarea
    id: evidence
    attributes:
      label: Evidence
      description: Links to documents, upstream sources, measurements or logs that support the proposal.
