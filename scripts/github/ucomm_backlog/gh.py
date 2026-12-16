"""Talk to GitHub through ``gh api`` with an argument array, never a shell string.

Every call has a hard timeout and bounded retries. The pacer keeps writes inside
GitHub's secondary content-creation limit (500 per hour; this tool budgets 450).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

MAX_ATTEMPTS = 5
TIMEOUT_SECONDS = 60.0
BACKOFF_BASE = 60.0
BACKOFF_CAP = 900.0
RATE_LIMIT_HEADROOM = 50
METHODS = ("GET", "POST", "PATCH", "PUT", "DELETE")
TRANSIENT_STATUS = frozenset({429, 500, 502, 503, 504})
REPOSITORY_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*$")
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
ENDPOINT_PATTERN = re.compile(
    r"^(?:repos|orgs)/[A-Za-z0-9][A-Za-z0-9._-]*(?:/[A-Za-z0-9][A-Za-z0-9._-]*)+"
    r"(?:\?[A-Za-z0-9._~=&%-]+)*$"
)
NETWORK_ERROR = re.compile(r"TLS handshake timeout|dial tcp|connection reset|unexpected EOF|i/o timeout|EOF", re.I)
RATE_LIMITED = re.compile(r"rate limit", re.I)

SNAPSHOT_QUERY = """
query($owner: String!, $name: String!, $endCursor: String) {
  repository(owner: $owner, name: $name) {
    hasIssuesEnabled
    issues(first: 100, after: $endCursor, orderBy: {field: CREATED_AT, direction: ASC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        number
        databaseId
        title
        body
        url
        state
        labels(first: 100) { totalCount nodes { name } }
        milestone { number title }
        parent { number }
        blockedBy(first: 100) { totalCount nodes { number } }
      }
    }
  }
}
""".strip()


class GhError(Exception):
    """A ``gh api`` call failed and must not be retried blindly.

    ``outcome_unknown`` is true when the request may have been processed before
    the answer was lost (timeout, connection dropped, 5xx): a create must then be
    resolved from live state, never simply repeated.
    """

    def __init__(self, message, *, status=None, endpoint=None, stderr=None, outcome_unknown=False):
        super().__init__(message)
        self.status = status
        self.endpoint = endpoint
        self.stderr = stderr or ""
        self.outcome_unknown = outcome_unknown


class GhRetryExhausted(GhError):
    """Transient failures persisted through every attempt; the run is safe to repeat."""


@dataclass
class GhResponse:
    status: int
    headers: dict
    data: object


@dataclass
class Snapshot:
    """A read-only picture of the repository's issues, labels and milestones."""

    repository: str
    taken_at: str
    issues: list
    labels: list
    milestones: dict = field(default_factory=dict)  # milestone title → number

    def _marker(self, issue):
        from . import render

        return render.marker_id(issue.get("body"))

    def _title_id(self, issue):
        from . import render

        return render.title_id(issue.get("title"))

    def by_marker(self) -> dict:
        """marker ID → issues carrying it in their first body line."""
        groups = {}
        for issue in self.issues:
            marker = self._marker(issue)
            if marker:
                groups.setdefault(marker, []).append(issue)
        return groups

    def by_title_id(self) -> dict:
        """backlog ID parsed from ``[ID] Title`` → issues, marker or not."""
        groups = {}
        for issue in self.issues:
            rid = self._title_id(issue)
            if rid:
                groups.setdefault(rid, []).append(issue)
        return groups

    def by_title(self) -> dict:
        """exact title → issues."""
        groups = {}
        for issue in self.issues:
            groups.setdefault(issue.get("title"), []).append(issue)
        return groups

    def number_by_id(self) -> dict:
        """marker ID → issue number, for IDs carried by exactly one issue."""
        return {rid: issues[0]["number"] for rid, issues in self.by_marker().items() if len(issues) == 1}


def validate_repo(repository) -> str:
    if not isinstance(repository, str) or not REPOSITORY_PATTERN.match(repository):
        raise ValueError(f"invalid repository {repository!r}: expected \"owner/name\"")
    return repository


def validate_sha256(value) -> str:
    if not isinstance(value, str):
        raise ValueError("a plan hash must be a 64-character sha256 hex string")
    value = value.strip().lower()
    if not SHA256_PATTERN.match(value):
        raise ValueError("a plan hash must be a 64-character sha256 hex string")
    return value


def _positive_int(value, name) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")
    return value


def issue_endpoint(repository, number, suffix="") -> str:
    """``repos/{owner}/{repo}/issues/{number}[/{suffix}]`` built from validated parts."""
    validate_repo(repository)
    _positive_int(number, "issue number")
    owner, name = repository.split("/")
    endpoint = f"repos/{owner}/{name}/issues/{number}"
    if suffix:
        if not re.match(r"^[a-z_]+(?:/[a-z_]+)*$", suffix):
            raise ValueError(f"invalid endpoint suffix {suffix!r}")
        endpoint += f"/{suffix}"
    return endpoint


def parse_include_output(text: str):
    """``gh api --include`` output → ``(status, headers, body)``."""
    for separator in ("\r\n\r\n", "\n\n"):
        position = text.find(separator)
        if position != -1:
            head, body = text[:position], text[position + len(separator):]
            break
    else:
        raise GhError("unexpected gh output: no header/body separator")
    lines = head.splitlines()
    if not lines or not re.match(r"^HTTP/\S+\s+\d{3}", lines[0]):
        raise GhError("unexpected gh output: no HTTP status line")
    headers = {}
    for line in lines[1:]:
        name, _, value = line.partition(":")
        headers[name.strip().lower()] = value.strip()
    return int(lines[0].split()[1]), headers, body


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Pacer:
    """Sliding-window limiter: at most ``budget`` writes per ``window`` seconds and at
    least ``min_interval`` seconds between two writes."""

    def __init__(self, budget=450, window=3600.0, min_interval=8.0, *, clock=time.monotonic, sleeper=time.sleep):
        self.budget = budget
        self.window = window
        self.min_interval = min_interval
        self._clock = clock
        self._sleeper = sleeper
        self._stamps = []

    def delay(self) -> float:
        now = self._clock()
        self._stamps = [stamp for stamp in self._stamps if now - stamp < self.window]
        since_last = now - self._stamps[-1] if self._stamps else None
        spacing = max(0.0, self.min_interval - since_last) if since_last is not None else 0.0
        full = self._stamps[0] + self.window - now if len(self._stamps) >= self.budget else 0.0
        return max(0.0, spacing, full)

    def wait(self) -> float:
        """Block until a write may start; returns the seconds slept."""
        slept = 0.0
        while True:
            delay = self.delay()
            if delay <= 0:
                self._stamps.append(self._clock())
                return slept
            self._sleeper(delay)
            slept += delay


class GhRunner:
    """Run ``gh api`` once per call: list arguments, no shell, bounded time."""

    def __init__(
        self,
        prefix=("gh",),
        *,
        timeout=TIMEOUT_SECONDS,
        max_attempts=MAX_ATTEMPTS,
        sleeper=time.sleep,
        wall=time.time,
        env=None,
    ):
        self.prefix = list(prefix)
        self.timeout = timeout
        self.max_attempts = max_attempts
        self._sleeper = sleeper
        self._wall = wall
        self.env = dict(env) if env else None

    # ---- command construction -------------------------------------------------
    def _command(self, args):
        args = list(args)
        method, endpoint, input_source = "GET", None, None
        position = 0
        while position < len(args):
            arg = args[position]
            if arg == "--method":
                if position + 1 >= len(args):
                    raise ValueError("--method needs a value")
                method = args[position + 1]
                position += 2
                continue
            if arg == "--input":
                if position + 1 >= len(args) or args[position + 1] != "-":
                    raise ValueError("only `--input -` (request body on stdin) is allowed")
                input_source = "-"
                position += 2
                continue
            if not isinstance(arg, str) or arg.startswith("-"):
                raise ValueError(f"unsupported argument {arg!r}")
            if endpoint is not None:
                raise ValueError("exactly one endpoint is allowed")
            endpoint = arg
            position += 1
        if endpoint is None:
            raise ValueError("an endpoint is required")
        if endpoint != "graphql" and not ENDPOINT_PATTERN.match(endpoint):
            raise ValueError(f"invalid endpoint {endpoint!r}")
        if method not in METHODS:
            raise ValueError(f"unsupported method {method!r}")
        command = [*self.prefix, "api", "--include", "--method", method]
        if input_source:
            command += ["--input", "-"]
        command.append(endpoint)
        return command, method, endpoint, input_source

    # ---- execution ------------------------------------------------------------
    def run(self, args, *, input_text=None, idempotent=True) -> GhResponse:
        """One call. ``idempotent=False`` (creates) disables automatic retries:
        a lost answer is then raised with ``outcome_unknown`` so the caller can
        resolve it from live state instead of risking a duplicate."""
        command, method, endpoint, input_source = self._command(args)
        if input_text is not None and input_source != "-":
            raise ValueError("input_text requires `--input -`")
        payload = input_text.encode("utf-8") if input_text is not None else None
        env = {**os.environ, **self.env} if self.env else None
        attempts = self.max_attempts if idempotent else 1
        for attempt in range(1, attempts + 1):
            retryable, unknown = True, False
            headers, stderr = {}, ""
            try:
                proc = subprocess.run(command, input=payload, capture_output=True, timeout=self.timeout, env=env, shell=False)
            except subprocess.TimeoutExpired:
                failure, status, body = f"no response within {self.timeout:g} s", None, ""
                unknown = True  # the request was sent; only the answer is missing
            except OSError as exc:
                raise GhError(f"cannot start {command[0]!r}: {exc}", endpoint=endpoint) from exc
            else:
                stdout = proc.stdout.decode("utf-8", "replace")
                stderr = proc.stderr.decode("utf-8", "replace")
                try:
                    status, headers, body = parse_include_output(stdout)
                except GhError:
                    status, headers, body = None, {}, ""
                if proc.returncode == 0 and status is not None and status < 300:
                    self._respect_primary_limit(headers)
                    return GhResponse(status=status, headers=headers, data=_parse_json(body))
                failure = f"HTTP {status}: {(stderr.strip() or body[:200]).strip()}" if status is not None else f"gh failed: {stderr.strip()[:200]}"
                if status is None:
                    retryable = bool(NETWORK_ERROR.search(stderr))  # unknown local failures are not hammered
                    unknown = retryable  # a dropped connection may follow a processed request
                elif status not in TRANSIENT_STATUS and not (status == 403 and RATE_LIMITED.search(stderr + body)):
                    retryable = False  # a definite answer (404, 422, ...): retrying cannot help
                else:
                    unknown = status >= 500  # a server or proxy error says nothing about the write
            if not retryable or attempt == attempts:
                error_class = GhRetryExhausted if retryable else GhError
                raise error_class(
                    f"{method} {endpoint}: {failure}", status=status, endpoint=endpoint, stderr=stderr.strip(),
                    outcome_unknown=unknown,
                )
            self._sleeper(self._delay(headers, attempt, stderr + body))

    def _delay(self, headers, attempt, text) -> float:
        delay = min(BACKOFF_BASE * 2 ** (attempt - 1), BACKOFF_CAP)
        retry_after = headers.get("retry-after", "")
        if retry_after.strip().isdigit():
            delay = max(delay, min(float(retry_after), BACKOFF_CAP))
        elif RATE_LIMITED.search(text):
            reset = headers.get("x-ratelimit-reset", "")
            if reset.strip().isdigit():
                delay = max(delay, min(float(reset) - self._wall(), BACKOFF_CAP))
        return delay

    def _respect_primary_limit(self, headers) -> None:
        remaining, reset = headers.get("x-ratelimit-remaining", ""), headers.get("x-ratelimit-reset", "")
        if remaining.strip().isdigit() and int(remaining) < RATE_LIMIT_HEADROOM and reset.strip().isdigit():
            wait = min(float(reset) - self._wall(), BACKOFF_CAP)
            if wait > 0:
                self._sleeper(wait)

    # ---- pagination -----------------------------------------------------------
    def paginate(self, endpoint, *, per_page=100, max_pages=50) -> list:
        """Collect every page of a REST list endpoint; the page cap is an error."""
        items = []
        for page in range(1, max_pages + 1):
            separator = "&" if "?" in endpoint else "?"
            response = self.run([f"{endpoint}{separator}per_page={per_page}&page={page}"])
            if not isinstance(response.data, list):
                raise GhError(f"{endpoint}: expected a JSON array", endpoint=endpoint)
            items.extend(response.data)
            if len(response.data) < per_page:
                return items
        raise GhError(f"{endpoint}: stopped after the page cap ({max_pages})", endpoint=endpoint)


def _parse_json(body):
    try:
        return json.loads(body)
    except ValueError:
        return body


class GhClient:
    """The GitHub operations the importer needs, on top of a :class:`GhRunner`."""

    def __init__(self, runner: GhRunner, repository):
        self.runner = runner
        self.repository = validate_repo(repository)
        self.labels = []
        self.milestones = {}
        self._milestones_raw = []

    @property
    def _base(self) -> str:
        owner, name = self.repository.split("/")
        return f"repos/{owner}/{name}"

    def _call(self, method, endpoint, payload=None, idempotent=True):
        args = ["--method", method]
        if payload is not None:
            args += ["--input", "-"]
        args.append(endpoint)
        return self.runner.run(args, input_text=json.dumps(payload) if payload is not None else None, idempotent=idempotent).data

    def _json(self, method, endpoint, payload=None, idempotent=True):
        data = self._call(method, endpoint, payload, idempotent=idempotent)
        if not isinstance(data, dict):
            raise GhError(f"{method} {endpoint}: expected a JSON object", endpoint=endpoint)
        return data

    # ---- reads ----------------------------------------------------------------
    def org_issue_types(self) -> list:
        """Names of the issue types enabled in the owner organisation (``[]`` for a user)."""
        owner = self.repository.split("/")[0]
        try:
            data = self.runner.run([f"orgs/{owner}/issue-types"]).data
        except GhError as exc:
            if exc.status in (403, 404):  # a user account, or no right to list: labels are the fallback
                return []
            raise
        if not isinstance(data, list):
            return []
        return sorted(item["name"] for item in data if item.get("is_enabled", True))

    def project_item_numbers(self, number) -> set:
        """Issue numbers that are items of the organisation Project ``number``.

        Read-only. Needs the ``project`` scope; without it GitHub answers with an
        error and the caller reports the Project part as not applicable.
        """
        _positive_int(number, "project number")
        owner = self.repository.split("/")[0]
        query = (
            "query($owner: String!, $number: Int!, $endCursor: String) {"
            " organization(login: $owner) { projectV2(number: $number) {"
            " items(first: 100, after: $endCursor) { totalCount pageInfo { hasNextPage endCursor }"
            " nodes { content { ... on Issue { number repository { nameWithOwner } } } } }"
            " } } }"
        )
        numbers, cursor = set(), None
        for _ in range(50):
            data = self._json("POST", "graphql", {"query": query, "variables": {"owner": owner, "number": number, "endCursor": cursor}})
            if data.get("errors"):
                raise GhError(f"project #{number}: {data['errors'][0].get('message')}", endpoint="graphql")
            project = ((data.get("data") or {}).get("organization") or {}).get("projectV2")
            if project is None:
                raise GhError(f"project #{number}: not found or not readable", endpoint="graphql")
            items = project["items"]
            numbers |= {
                node["content"]["number"]
                for node in items["nodes"]
                if node.get("content") and node["content"].get("repository", {}).get("nameWithOwner", "").lower() == self.repository.lower()
            }
            if not items["pageInfo"]["hasNextPage"]:
                return numbers
            cursor = items["pageInfo"]["endCursor"]
        raise GhError(f"project #{number}: stopped after the page cap", endpoint="graphql")

    def list_labels(self) -> list:
        self.labels = [label["name"] for label in self.runner.paginate(f"{self._base}/labels")]
        return self.labels

    def list_milestones(self) -> list:
        """The raw milestone list; ``self.milestones`` maps title → number."""
        self._milestones_raw = self.runner.paginate(f"{self._base}/milestones?state=all")
        self.milestones = {milestone["title"]: milestone["number"] for milestone in self._milestones_raw}
        return self._milestones_raw

    def milestone_titles(self) -> list:
        """Milestone titles, duplicates included (GitHub does not deduplicate them)."""
        return [milestone["title"] for milestone in self.list_milestones()]

    def snapshot(self, *, max_pages=50) -> Snapshot:
        labels = list(self.list_labels())
        raw_milestones = self.list_milestones()
        titles = [milestone["title"] for milestone in raw_milestones]
        duplicates = sorted({title for title in titles if titles.count(title) > 1})
        if duplicates:
            raise GhError(f"{self.repository}: duplicate milestone titles {duplicates}", endpoint=f"{self._base}/milestones")
        milestones = dict(self.milestones)
        owner, name = self.repository.split("/")
        issues = []
        cursor = None
        for _ in range(max_pages):
            data = self._json("POST", "graphql", {"query": SNAPSHOT_QUERY, "variables": {"owner": owner, "name": name, "endCursor": cursor}})
            if data.get("errors"):
                raise GhError(f"graphql: {data['errors'][0].get('message')}", endpoint="graphql")
            repository = (data.get("data") or {}).get("repository")
            if repository is None:
                raise GhError(f"{self.repository}: repository not found", endpoint="graphql")
            if not repository.get("hasIssuesEnabled", True):
                raise GhError(f"{self.repository}: issues are disabled", endpoint="graphql")
            page = repository["issues"]
            issues.extend(_issue_from_node(node) for node in page["nodes"])
            if not page["pageInfo"]["hasNextPage"]:
                return Snapshot(self.repository, now_iso(), issues, labels, milestones)
            cursor = page["pageInfo"]["endCursor"]
        raise GhError("graphql: stopped after the issue page cap", endpoint="graphql")

    # ---- writes ---------------------------------------------------------------
    # Creates are not retried by the runner (idempotent=False): GitHub does not
    # deduplicate titles or markers, so a lost answer is resolved by sync.apply
    # from live state before anything is repeated.
    def create_milestone(self, title, description) -> dict:
        data = self._json("POST", f"{self._base}/milestones", {"title": title, "state": "open", "description": description}, idempotent=False)
        self.milestones[title] = data["number"]
        self._milestones_raw.append({"title": title, "number": data["number"]})
        return {"number": data["number"], "id": data["id"]}

    def create_label(self, name, color, description) -> dict:
        data = self._json("POST", f"{self._base}/labels", {"name": name, "color": color, "description": description}, idempotent=False)
        self.labels.append(data["name"])
        return {"name": data["name"]}

    def _milestone_number(self, title) -> int:
        if title not in self.milestones:
            self.list_milestones()
        if title not in self.milestones:
            raise GhError(f"milestone {title!r} does not exist in {self.repository}")
        return self.milestones[title]

    def create_issue(self, title, body, labels, milestone_title=None, type_name=None) -> dict:
        payload = {"title": title, "body": body, "labels": list(labels)}
        if milestone_title is not None:
            payload["milestone"] = self._milestone_number(milestone_title)
        if type_name:
            payload["type"] = type_name
        data = self._json("POST", f"{self._base}/issues", payload, idempotent=False)
        return {"number": data["number"], "id": data["id"], "html_url": data["html_url"]}

    def add_sub_issue(self, parent_number, child_database_id) -> None:
        endpoint = issue_endpoint(self.repository, parent_number, "sub_issues")
        self._call("POST", endpoint, {"sub_issue_id": _positive_int(child_database_id, "issue id")})

    def add_blocked_by(self, issue_number, blocker_database_id) -> None:
        endpoint = issue_endpoint(self.repository, issue_number, "dependencies/blocked_by")
        self._call("POST", endpoint, {"issue_id": _positive_int(blocker_database_id, "issue id")})

    def update_issue(self, number, title=None, body=None, labels=None, milestone_title=None) -> None:
        payload = {}
        if title is not None:
            payload["title"] = title
        if body is not None:
            payload["body"] = body
        if labels is not None:
            payload["labels"] = list(labels)
        if milestone_title is not None:
            payload["milestone"] = self._milestone_number(milestone_title)
        if not payload:
            raise ValueError("update_issue needs at least one field")
        self._json("PATCH", issue_endpoint(self.repository, number), payload)


def _issue_from_node(node) -> dict:
    def connection(name):
        inner = node[name]
        nodes = inner["nodes"]
        if inner["totalCount"] > len(nodes):
            raise GhError(f"issue #{node['number']}: {name} connection truncated ({inner['totalCount']} items)")
        return nodes

    milestone = node.get("milestone")
    return {
        "number": node["number"],
        "id": node["databaseId"],
        "title": node["title"],
        "body": node.get("body") or "",
        "url": node["url"],
        "state": node["state"],
        "labels": [label["name"] for label in connection("labels")],
        "milestone": milestone["title"] if milestone else None,
        "parent": node["parent"]["number"] if node.get("parent") else None,
        "blocked_by": [item["number"] for item in connection("blockedBy")],
    }
