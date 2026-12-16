"""Load and structurally validate the backlog seed (``docs/backlog/backlog.json``).

The seed is the canonical Epic → Feature → Story tree. Every record has a stable
ID; references between records are IDs only, so the seed can be validated without
any network access.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

SCHEMA_VERSION = 1
RISKS = ("R0", "R1", "R2")
PRIORITIES = ("P0", "P1", "P2")
MILESTONES = ("M0", "M1", "M2", "M3", "M4", "M5", "M6")
TYPES = ("epic", "feature", "story")
ID_PATTERNS = {
    "epic": re.compile(r"^E\d{2}$"),
    "feature": re.compile(r"^F\d{2}\.\d{2}$"),
    "story": re.compile(r"^S\d{2}\.\d{2}\.\d{2}$"),
}
ID_PATTERN_ANY = re.compile(r"^[EFS]\d{2}(\.\d{2}){0,2}$")
REPOSITORY_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*$")

# Limits of an issue on GitHub; the importer enforces them before planning.
MAX_TITLE = 256
MAX_BODY = 60000
# The importer's own control text. Seed prose must not contain it.
MANAGED_START = "<!-- ucomm:managed-start -->"
MANAGED_END = "<!-- ucomm:managed-end -->"
MARKER_PREFIX = "<!-- ucomm-id:"
CONTROL_TEXT = (MANAGED_START, MANAGED_END, MARKER_PREFIX)

# Milestone names follow docs/05-roadmap.md.
MILESTONE_TITLES = {
    "M0": "Foundation",
    "M1": "Dual-ISA OS + AI engineering",
    "M2": "Universal runtime core",
    "M3": "Windows compatibility",
    "M4": "macOS compatibility",
    "M5": "Mobile compatibility",
    "M6": "Expansion",
}

REQUIRED_KEYS = (
    "schema_version", "repository", "project_number", "status", "milestone_gates",
    "epics", "features", "stories", "dependency_waves",
)
COMMON_TEXT_FIELDS = ("id", "type", "title", "area")
STORY_TEXT_FIELDS = COMMON_TEXT_FIELDS + (
    "parent", "epic", "milestone", "priority", "risk", "status",
    "objective", "scope", "out_of_scope", "acceptance", "testing", "definition_of_done",
)


class SeedError(ValueError):
    """The seed file cannot be loaded: malformed JSON, wrong shape, unsupported version."""


@dataclass
class Backlog:
    repository: str
    project_number: int | None
    status: str
    milestone_gates: dict
    epics: list
    features: list
    stories: list
    dependency_waves: list
    sha256: str

    def records(self):
        """Every record in creation order: epics, features, stories."""
        return [*self.epics, *self.features, *self.stories]


def from_doc(doc, *, source="seed", sha256="0" * 64) -> Backlog:
    """Build a :class:`Backlog` from a parsed JSON document, checking its shape."""
    if not isinstance(doc, dict):
        raise SeedError(f"{source}: the top level must be a JSON object")
    missing = [key for key in REQUIRED_KEYS if key not in doc]
    if missing:
        raise SeedError(f"{source}: missing key(s): {', '.join(missing)}")
    if doc["schema_version"] != SCHEMA_VERSION:
        raise SeedError(f"{source}: schema_version {doc['schema_version']!r} is not supported (expected {SCHEMA_VERSION})")
    if not isinstance(doc["repository"], str) or not REPOSITORY_PATTERN.match(doc["repository"]):
        raise SeedError(f"{source}: repository must look like \"owner/name\"")
    if doc["project_number"] is not None and not (isinstance(doc["project_number"], int) and not isinstance(doc["project_number"], bool)):
        raise SeedError(f"{source}: project_number must be an integer or null")
    if not isinstance(doc["status"], str):
        raise SeedError(f"{source}: status must be a string")
    if not isinstance(doc["milestone_gates"], dict):
        raise SeedError(f"{source}: milestone_gates must be an object")
    for key in ("epics", "features", "stories"):
        if not isinstance(doc[key], list):
            raise SeedError(f"{source}: {key} must be an array")
        for position, record in enumerate(doc[key]):
            if not isinstance(record, dict):
                raise SeedError(f"{source}: {key}[{position}] must be an object")
    if not isinstance(doc["dependency_waves"], list) or not all(isinstance(wave, list) for wave in doc["dependency_waves"]):
        raise SeedError(f"{source}: dependency_waves must be an array of arrays")
    for position, wave in enumerate(doc["dependency_waves"]):
        if not all(isinstance(sid, str) for sid in wave):
            raise SeedError(f"{source}: dependency_waves[{position}] must contain story ids (strings)")
    return Backlog(
        repository=doc["repository"],
        project_number=doc["project_number"],
        status=doc["status"],
        milestone_gates=dict(doc["milestone_gates"]),
        epics=[dict(record) for record in doc["epics"]],
        features=[dict(record) for record in doc["features"]],
        stories=[dict(record) for record in doc["stories"]],
        dependency_waves=[list(wave) for wave in doc["dependency_waves"]],
        sha256=sha256,
    )


def load(path) -> Backlog:
    """Load and shape-check the seed file at ``path``; ``sha256`` is the file digest."""
    path = Path(path)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise SeedError(f"{path}: cannot read the seed: {exc}") from exc
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SeedError(f"{path}: not valid JSON: {exc}") from exc
    return from_doc(doc, source=str(path), sha256=hashlib.sha256(raw).hexdigest())


def index(backlog: Backlog) -> dict:
    """``id → record`` for every record (after :func:`validate` the IDs are unique)."""
    return {record["id"]: record for record in backlog.records()}


def creation_order(backlog: Backlog) -> list:
    """Records in the order they are created: epics, features, then stories so that
    every story comes after the stories it depends on."""
    ordered = index(backlog)
    return [*backlog.epics, *backlog.features, *(ordered[sid] for sid in topological_story_order(backlog))]


def dependencies_of(story) -> list:
    deps = story.get("dependencies")
    return list(deps) if isinstance(deps, list) else []


def topological_story_order(backlog: Backlog) -> list:
    """Story IDs in import order: wave by wave, sorted by ID inside a wave, so every
    dependency comes before its dependents and issue numbers follow the roadmap.

    Returns ``[]`` when the graph has a cycle; :func:`validate` reports the cycle.
    """
    return [sid for wave in compute_waves(backlog) for sid in wave]


def _kahn_order(backlog: Backlog) -> list:
    """Any valid topological order (Kahn's algorithm, ties broken by ID)."""
    stories = backlog.stories
    known = {story.get("id") for story in stories}
    dependents = {story.get("id"): [] for story in stories}
    pending = {}
    for story in stories:
        deps = {dep for dep in dependencies_of(story) if dep in known and dep != story.get("id")}
        pending[story.get("id")] = deps
        for dep in deps:
            dependents[dep].append(story.get("id"))
    ready = sorted(sid for sid, deps in pending.items() if not deps)
    order = []
    while ready:
        sid = ready.pop(0)
        order.append(sid)
        for dependent in sorted(dependents[sid]):
            pending[dependent].discard(sid)
            if not pending[dependent]:
                ready.append(dependent)
        ready.sort()
    if len(order) != len(stories):
        return []
    return order


def compute_waves(backlog: Backlog) -> list:
    """Topological waves of the stories: a story's wave is 1 + the highest wave of
    its dependencies. Returns ``[]`` when the graph has a cycle."""
    order = _kahn_order(backlog)
    if backlog.stories and not order:
        return []
    stories = {story["id"]: story for story in backlog.stories}
    wave_of = {}
    waves = []
    for sid in order:
        deps = [dep for dep in dependencies_of(stories[sid]) if dep in wave_of]
        level = 1 + max((wave_of[dep] for dep in deps), default=0)
        wave_of[sid] = level
        while len(waves) < level:
            waves.append([])
        waves[level - 1].append(sid)
    return [sorted(wave) for wave in waves]


def _cycle_members(backlog: Backlog) -> list:
    """IDs on a dependency cycle, in cycle order (for the error message)."""
    by_id = {story.get("id"): story for story in backlog.stories}
    colour = {}
    stack = []
    result = []

    def visit(sid):
        colour[sid] = 1
        stack.append(sid)
        for dep in dependencies_of(by_id[sid]):
            if dep not in by_id:
                continue
            if dep not in colour:
                visit(dep)
            elif colour[dep] == 1 and not result:
                result.extend(stack[stack.index(dep):])
        stack.pop()
        colour[sid] = 2

    for sid in by_id:
        if sid not in colour:
            visit(sid)
    return result


def validate(backlog: Backlog) -> list:
    """Structural validation. Returns the list of error strings; empty means valid."""
    errors = []

    def fail(message):
        errors.append(message)

    seen = {}
    groups = (("epics", backlog.epics, "epic"), ("features", backlog.features, "feature"), ("stories", backlog.stories, "story"))
    for name, records, expected_type in groups:
        for position, record in enumerate(records):
            where = f"{name}[{position}]"
            rid = record.get("id")
            if not isinstance(rid, str) or not ID_PATTERNS[expected_type].match(rid):
                fail(f"{where}: malformed {expected_type} id {rid!r}")
                continue
            if rid in seen:
                fail(f"duplicate id {rid} ({seen[rid]} and {where})")
            seen[rid] = where
            if record.get("type") != expected_type:
                fail(f"{rid}: type is {record.get('type')!r}, expected {expected_type!r}")
            for field in COMMON_TEXT_FIELDS:
                if not isinstance(record.get(field), str) or not record[field].strip():
                    fail(f"{rid}: {field} must be a non-empty string")
            if record.get("priority") not in PRIORITIES:
                fail(f"{rid}: priority {record.get('priority')!r} is not one of {', '.join(PRIORITIES)}")
            if record.get("milestone") not in MILESTONES:
                fail(f"{rid}: milestone {record.get('milestone')!r} is not one of {', '.join(MILESTONES)}")
            if len(f"[{rid}] {record['title']}") > MAX_TITLE:
                fail(f"{rid}: title is too long for a GitHub issue (more than {MAX_TITLE} characters with the ID)")
            if any(token in record["title"] for token in CONTROL_TEXT):
                fail(f"{rid}: title contains the importer's control text ({', '.join(CONTROL_TEXT)})")

    # Only well-formed IDs take part in reference checks, so a missing or broken
    # ID produces an error message instead of a traceback.
    epic_ids = {rid for rid in seen if ID_PATTERNS["epic"].match(rid)}
    feature_ids = {rid for rid in seen if ID_PATTERNS["feature"].match(rid)}
    story_ids = {rid for rid in seen if ID_PATTERNS["story"].match(rid)}
    well_formed = epic_ids | feature_ids | story_ids
    gates = backlog.milestone_gates

    for feature in backlog.features:
        rid, parent = feature.get("id"), feature.get("parent")
        if rid not in well_formed:
            continue
        if parent not in epic_ids:
            fail(f"{rid}: unknown parent {parent!r}")
        elif parent[1:3] != rid[1:3]:  # F<epic>.<feature> lives in E<epic>
            fail(f"{rid}: parent {parent} does not share its epic number (prefix mismatch)")

    for story in backlog.stories:
        rid = story.get("id")
        if rid not in well_formed:
            continue
        parent, epic = story.get("parent"), story.get("epic")
        if parent not in feature_ids:
            fail(f"{rid}: unknown parent {parent!r}")
        elif parent[1:5] != rid[1:5]:  # S<epic>.<feature>.<story> lives in F<epic>.<feature>
            fail(f"{rid}: parent {parent} does not share its feature number (prefix mismatch)")
        if epic not in epic_ids:
            fail(f"{rid}: unknown epic {epic!r}")
        elif parent in feature_ids and epic[1:3] != parent[1:3]:
            fail(f"{rid}: epic {epic} is not the epic of parent {parent} (prefix mismatch)")
        for field in ("objective", "scope", "out_of_scope", "acceptance", "testing", "definition_of_done", "status"):
            if not isinstance(story.get(field), str) or not story[field].strip():
                fail(f"{rid}: {field} must be a non-empty string")
        if story.get("risk") not in RISKS:
            fail(f"{rid}: risk {story.get('risk')!r} is not one of {', '.join(RISKS)}")
        for flag in ("required", "research"):
            if not isinstance(story.get(flag), bool):
                fail(f"{rid}: {flag} must be a boolean")
        deps = story.get("dependencies")
        if not isinstance(deps, list) or not all(isinstance(dep, str) for dep in deps):
            fail(f"{rid}: dependencies must be an array of story ids")
        elif len(set(deps)) != len(deps):
            fail(f"{rid}: dependencies contains duplicates")
        else:
            for dep in deps:
                if dep == rid:
                    fail(f"{rid}: self-dependency")
                elif dep not in story_ids:
                    fail(f"{rid}: unknown dependency {dep!r}")
        for field in STORY_TEXT_FIELDS:
            value = story.get(field)
            if isinstance(value, str) and any(token in value for token in CONTROL_TEXT):
                fail(f"{rid}: {field} contains the importer's control text ({', '.join(CONTROL_TEXT)})")

    # Two areas must not collapse into one label (e.g. "Cross ISA" and "Cross-ISA").
    slug_of = {}
    for record in backlog.records():
        if not isinstance(record.get("area"), str) or not record["area"].strip() or record.get("id") not in well_formed:
            continue
        slug = area_slug(record["area"])
        previous = slug_of.setdefault(slug, record["area"])
        if previous != record["area"]:
            fail(f"{record['id']}: area {record['area']!r} and {previous!r} both become the label area:{slug}")

    if backlog.stories and not topological_story_order(backlog):
        fail("dependency cycle: " + " -> ".join(_cycle_members(backlog)))
    else:
        computed = compute_waves(backlog)
        if computed != [sorted(wave) for wave in backlog.dependency_waves]:
            fail(
                "dependency_waves do not equal the computed topological waves "
                f"(declared {len(backlog.dependency_waves)} waves, computed {len(computed)})"
            )

    for milestone, gate in gates.items():
        if milestone not in MILESTONES:
            fail(f"milestone_gates: unknown milestone {milestone!r}")
        elif isinstance(gate, str) and re.match(r"^[EFS]\d", gate) and not ID_PATTERNS["story"].match(gate):
            fail(f"gate {milestone}: {gate!r} is not a well-formed story id")
        elif isinstance(gate, str) and ID_PATTERN_ANY.match(gate) and gate not in story_ids:
            fail(f"gate {milestone}: {gate} is not a story id")
    return errors


def area_slug(area) -> str:
    """The label fragment of an area: lower-case, runs of other characters become dashes."""
    return re.sub(r"[^a-z0-9]+", "-", str(area).lower()).strip("-")


def warnings(backlog: Backlog) -> list:
    """Informational findings that do not block an import (empty when there are none)."""
    notes = []
    if validate(backlog) or not backlog.stories:
        return notes
    stories = {story["id"]: story for story in backlog.stories}
    for milestone in MILESTONES:
        gate = backlog.milestone_gates.get(milestone)
        if gate not in stories:
            continue
        covered = set()
        frontier = [gate]
        while frontier:
            sid = frontier.pop()
            if sid in covered:
                continue
            covered.add(sid)
            frontier.extend(dependencies_of(stories[sid]))
        uncovered = sorted(
            sid for sid, story in stories.items() if story["milestone"] == milestone and story["required"] and sid not in covered
        )
        if uncovered:
            notes.append(
                f"gate {milestone} ({gate}) does not reach required stories of the milestone: {', '.join(uncovered)}"
            )
    return notes
