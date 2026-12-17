"""Run Anvil audits and publish their HTML reports as a GitHub Pages site.

``hearth/config.yaml`` lists every audit: an Anvil config plus the processors
that turn its results into reports, filed under a group such as ``finops`` or
``governance``. For each audit this runs the config, runs the processors, and
copies the HTML reports into the site with one index entry per audit, shown
under its group.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from html import escape
from pathlib import Path, PurePosixPath
from string import Template

import yaml

AUDITS_DIR = Path(__file__).resolve().parent
AUDITS_FILE = AUDITS_DIR / "config.yaml"
INDEX_TEMPLATE = AUDITS_DIR / "index.template.html"
AUDIT_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
REPORT_SUFFIXES = {".html", ".htm"}
DEFAULT_GROUP = "other"
DEFAULT_SCHEDULE = "weekly"
META_FILE = "meta.json"
OUTCOMES = {"success": ("Succeeded", "success"), "failure": ("Failed", "failure")}


@dataclass(frozen=True)
class AuditGroup:
    """A heading on the index that audits are filed under."""

    id: str
    title: str
    description: str = ""


@dataclass(frozen=True)
class Audit:
    """One audit entry from ``hearth/config.yaml``."""

    id: str
    title: str
    description: str
    config: Path
    processors: tuple[str, ...]
    report_titles: dict[str, str] = field(default_factory=dict)
    group: str = DEFAULT_GROUP
    schedule: str = DEFAULT_SCHEDULE


def load_groups(registry: Path = AUDITS_FILE) -> list[AuditGroup]:
    """Load the audit groups, in display order.

    Args:
        registry: YAML file with an optional ``groups`` list.

    Returns:
        The declared groups followed by an ``other`` group for audits that name
        no group.

    Raises:
        ValueError: If a group id is invalid or duplicated.
    """
    data = yaml.safe_load(registry.read_text(encoding="utf-8")) or {}
    groups: list[AuditGroup] = []
    seen: set[str] = set()
    for entry in data.get("groups") or ():
        group_id = str(entry.get("id", ""))
        if not AUDIT_ID.fullmatch(group_id) or group_id in seen:
            raise ValueError(
                f"{registry.name}: invalid or duplicate group id {group_id!r}"
            )
        seen.add(group_id)
        groups.append(
            AuditGroup(
                id=group_id,
                title=str(entry.get("title") or group_id),
                description=str(entry.get("description") or ""),
            )
        )
    if DEFAULT_GROUP not in seen:
        groups.append(AuditGroup(id=DEFAULT_GROUP, title="Other"))
    return groups


def load_audits(registry: Path = AUDITS_FILE) -> list[Audit]:
    """Load the audits listed in the central registry file.

    Args:
        registry: YAML file with an ``audits`` list.

    Returns:
        Audits in the order they are listed.

    Raises:
        ValueError: If an entry is invalid, duplicated or points outside the
            repository's yaml/ folder.
    """
    data = yaml.safe_load(registry.read_text(encoding="utf-8")) or {}
    root = registry.resolve().parents[1]
    yaml_dir = (root / "yaml").resolve()
    group_ids = {group.id for group in load_groups(registry)}
    audits: list[Audit] = []
    seen: set[str] = set()
    stems: set[str] = set()
    for entry in data.get("audits") or ():
        audit_id = str(entry.get("id", ""))
        if not AUDIT_ID.fullmatch(audit_id):
            raise ValueError(
                f"{registry.name}: invalid audit id {audit_id!r} (use kebab-case)"
            )
        group = str(entry.get("group") or DEFAULT_GROUP)
        schedule = str(entry.get("schedule") or DEFAULT_SCHEDULE)
        if not AUDIT_ID.fullmatch(schedule):
            raise ValueError(f"{audit_id}: invalid schedule {schedule!r}")
        if group not in group_ids:
            raise ValueError(f"{audit_id}: unknown group {group!r}")
        config = (root / str(entry.get("config", ""))).resolve()
        if not config.is_relative_to(yaml_dir) or not config.is_file():
            raise ValueError(f"{audit_id}: config must be a file inside yaml/")
        # Anvil writes results to results/<config file name>/, so both must be unique.
        if audit_id in seen or config.stem in stems:
            raise ValueError(
                f"{audit_id}: audit ids and config file names must be unique"
            )
        seen.add(audit_id)
        stems.add(config.stem)
        processors = tuple(str(name) for name in entry.get("processors") or ())
        if not processors:
            raise ValueError(f"{audit_id}: at least one processor is required")
        audits.append(
            Audit(
                id=audit_id,
                title=str(entry.get("title") or audit_id),
                description=str(entry.get("description") or ""),
                config=config,
                processors=processors,
                group=group,
                schedule=schedule,
                report_titles={
                    str(key): str(value)
                    for key, value in (entry.get("reports") or {}).items()
                },
            )
        )
    return audits


def _anvil(*args: str) -> int:
    """Run an Anvil CLI command and return its exit code."""
    return subprocess.run(["anvil", *args], check=False).returncode


def run_audit(audit: Audit, log_level: str | None = None) -> tuple[str, Path | None]:
    """Run an audit's config and processors.

    Args:
        audit: Audit to run.
        log_level: Optional Anvil log level for the run.

    Returns:
        The outcome (``success`` or ``failure``) and the run's ``reports``
        directory, or ``None`` if Anvil produced no run.
    """
    outcome = "success"
    run_args = ["run", "--config-file", str(audit.config)]
    if log_level:
        run_args += ["--log-level", log_level]
    code = _anvil(*run_args)
    if code != 0:
        outcome = "failure"
        print(f"::error::{audit.id}: anvil run exited with code {code}")

    # Anvil names the results folder after the config file: results/<stem>/<timestamp>.
    # Process it even after a partial failure; failed targets are reported by
    # the processors as collection errors.
    run_dirs = sorted(Path("results", audit.config.stem).glob("*/summary.json"))
    if not run_dirs:
        found = sorted(str(path) for path in Path("results").glob("**/summary.json"))
        print(
            f"::error::{audit.id}: no run found under results/{audit.config.stem}/; "
            f"summary.json files present: {found or 'none'}"
        )
        return "failure", None
    run_dir = run_dirs[-1].parent
    for processor in audit.processors:
        code = _anvil(
            "results", "--results-dir", str(run_dir), "--processor", processor
        )
        if code:
            outcome = "failure"
            print(f"::error::{audit.id}: processor {processor} exited with code {code}")
    return outcome, run_dir / "reports"


def _title(name: str, audit: Audit) -> str:
    """Return the display title for a report file."""
    if name in audit.report_titles:
        return audit.report_titles[name]
    title = PurePosixPath(name).stem.replace("-", " ").replace("_", " ")
    return title[:1].upper() + title[1:]


def _html_reports(reports_dir: Path | None) -> list[tuple[Path, str]]:
    """Return ``(path, relative label)`` for each HTML file in ``reports_dir``."""
    if reports_dir is None or not reports_dir.is_dir():
        return []
    return sorted(
        (path, path.relative_to(reports_dir).as_posix())
        for path in reports_dir.rglob("*")
        if path.is_file()
        and not path.is_symlink()
        and path.suffix.lower() in REPORT_SUFFIXES
    )


def _group_section(group: AuditGroup, audit_sections: list[str]) -> str:
    """Return the index markup for one group and its audits."""
    description = (
        f'<p class="group-description">{escape(group.description)}</p>'
        if group.description
        else ""
    )
    return (
        f'<section class="audit-group" id="group-{escape(group.id)}">'
        f'<header class="group-header"><h2 class="group-title">{escape(group.title)}</h2>'
        f"{description}</header>" + "\n".join(audit_sections) + "</section>"
    )


def parse_selection(raw: str | None, audits: list[Audit]) -> set[str] | None:
    """Turn the ``--audits`` value into a set of audit ids.

    Args:
        raw: ``all``, an empty value, or a comma-separated list of audit ids.
        audits: Every audit in the registry.

    Returns:
        ``None`` when every audit should run, otherwise the selected ids.

    Raises:
        ValueError: If an id is not in the registry.
    """
    names = {part.strip() for part in (raw or "").split(",") if part.strip()}
    if not names or "all" in names:
        return None
    unknown = names - {audit.id for audit in audits}
    if unknown:
        known = ", ".join(audit.id for audit in audits)
        raise ValueError(
            f"unknown audit id(s): {', '.join(sorted(unknown))} (known: {known})"
        )
    return names


def select_schedule(name: str, audits: list[Audit]) -> set[str]:
    """Return the ids of the audits that use the named schedule.

    Args:
        name: Schedule name from the ``schedule`` field in ``config.yaml``.
        audits: Every audit in the registry.

    Returns:
        The matching audit ids, empty when no audit uses that schedule.
    """
    return {audit.id for audit in audits if audit.schedule == name}


def _read_meta(folder: Path) -> dict[str, str]:
    """Read an audit's saved ``meta.json``, or return an empty dict."""
    try:
        data = json.loads((folder / META_FILE).read_text(encoding="utf-8"))
    except OSError, ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _time_html(generated_at: str | None) -> str:
    """Return a ``<time>`` element for an ISO timestamp, or an empty string."""
    if not generated_at:
        return ""
    try:
        moment = datetime.fromisoformat(generated_at)
    except ValueError:
        return ""
    label = moment.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")
    return (
        '<span class="config-time"><time datetime="'
        f'{escape(generated_at)}">{escape(label)}</time></span>'
    )


def _entry(audit: Audit, label: str) -> str:
    """Return the index list item for one report file."""
    href = escape(Path(audit.id, label).as_posix())
    return (
        f'<li class="report-entry"><a class="report-link" href="{href}">'
        '<span class="file-icon" aria-hidden="true"></span>'
        f'<span class="report-text"><strong>{escape(_title(label, audit))}</strong>'
        f"<span>{escape(label)}</span></span>"
        '<span class="report-arrow" aria-hidden="true">↗</span></a></li>'
    )


def publish(
    *,
    site: Path,
    run_url: str,
    log_level: str | None = None,
    selected: set[str] | None = None,
    previous: Path | None = None,
) -> int:
    """Run the selected audits and write the site.

    Args:
        site: Fresh directory to upload as the Pages artifact.
        run_url: URL of the GitHub Actions run attempt.
        log_level: Optional Anvil log level for the run.
        selected: Audit ids to run, or ``None`` to run every audit. Audits that
            are not selected are carried forward from ``previous``.
        previous: Folder holding the last published site data. Required when
            ``selected`` is set.

    Returns:
        1 if any audit that ran failed, otherwise 0. The index is still written
        when at least one report exists.
    """
    sections_by_group: dict[str, list[str]] = {}
    report_count = 0
    audit_count = 0
    all_ok = True  # every audit on the page, including carried-forward ones
    ran_ok = True  # only the audits that ran in this run

    for audit in load_audits():
        run_now = selected is None or audit.id in selected
        destination_dir = site / audit.id
        if run_now:
            print(f"::group::Audit {audit.id}")
            outcome, reports_dir = run_audit(audit, log_level)
            print("::endgroup::")
            ran_ok &= outcome == "success"
            attempted_at = datetime.now(UTC).isoformat(timespec="seconds")
            generated_at = attempted_at
            labels = []
            for path, label in _html_reports(reports_dir):
                (destination_dir / label).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, destination_dir / label)
                labels.append(label)
            saved = (previous or Path()) / audit.id
            if not labels and saved.is_dir():
                # A failed run must not wipe the last good reports: keep them
                # and their original time, and show the audit as failed.
                shutil.copytree(saved, destination_dir, dirs_exist_ok=True)
                labels = [label for _, label in _html_reports(destination_dir)]
                generated_at = _read_meta(saved).get("generated_at", generated_at)
                print(
                    f"{audit.id} produced no reports; "
                    f"kept {len(labels)} from the last run"
                )
            destination_dir.mkdir(parents=True, exist_ok=True)
            (destination_dir / META_FILE).write_text(
                json.dumps(
                    {
                        "outcome": outcome,
                        "generated_at": generated_at,
                        "attempted_at": attempted_at,
                        "run_url": run_url,
                    }
                ),
                encoding="utf-8",
            )
        else:
            saved = (previous or Path()) / audit.id
            if saved.is_dir():
                shutil.copytree(saved, destination_dir, dirs_exist_ok=True)
            meta = _read_meta(saved)
            outcome = meta.get("outcome", "failure")
            generated_at = meta.get("generated_at")
            labels = [label for _, label in _html_reports(destination_dir)]
            print(f"Carried forward {audit.id} ({len(labels)} reports)")
        all_ok &= outcome == "success"
        report_count += len(labels)

        label, style = OUTCOMES[outcome if outcome in OUTCOMES else "failure"]
        noun = "report" if len(labels) == 1 else "reports"
        description = (
            f'<p class="audit-description">{escape(audit.description)}</p>'
            if audit.description
            else ""
        )
        if labels:
            body = (
                '<ul class="report-list">'
                + "\n".join(_entry(audit, name) for name in labels)
                + "</ul>"
            )
        elif run_now:
            body = '<p class="audit-empty">No reports were produced for this audit.</p>'
        else:
            body = (
                '<p class="audit-empty">No saved reports for this audit yet. '
                "Run it once to publish them.</p>"
            )
        audit_count += 1
        sections_by_group.setdefault(audit.group, []).append(
            '<section class="config-group">'
            f'<header class="config-header"><h3>{escape(audit.title)}</h3>'
            f'<span class="status-pill {style}">{escape(label)}</span>'
            f"{_time_html(generated_at)}"
            f'<span class="config-count">{len(labels)} {noun}</span></header>'
            f"{description}{body}</section>"
        )

    sections = [
        _group_section(group, sections_by_group[group.id])
        for group in load_groups()
        if group.id in sections_by_group
    ]
    if report_count or not audit_count:
        outcome_label, outcome_style = OUTCOMES["success" if all_ok else "failure"]
        template = Template(INDEX_TEMPLATE.read_text(encoding="utf-8"))
        generated = datetime.now(UTC)
        (site / "index.html").write_text(
            template.substitute(
                run_url=escape(run_url),
                outcome_label=escape(outcome_label),
                outcome_style=outcome_style,
                generated_at=generated.isoformat(timespec="seconds"),
                generated_label=generated.strftime("%Y-%m-%d %H:%M UTC"),
                audit_count=audit_count,
                report_count=report_count,
                sections="\n".join(sections),
            ),
            encoding="utf-8",
        )
    else:
        print("No reports found; skipping index.", file=sys.stderr)
    return int(not ran_ok)


def main() -> int:
    """Run the selected audits and write the Pages site."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--run-url", required=True)
    parser.add_argument("--log-level", help="Anvil log level, such as DEBUG")
    which = parser.add_mutually_exclusive_group()
    which.add_argument(
        "--audits",
        default="all",
        help="'all' or a comma-separated list of audit ids to run; the rest are "
        "carried forward from --previous",
    )
    which.add_argument(
        "--schedule",
        help="Run only the audits whose `schedule` in config.yaml has this name "
        "(for example daily); the rest are carried forward from --previous",
    )
    parser.add_argument(
        "--previous",
        type=Path,
        help="Folder with the last published site data (needed unless --audits is all)",
    )
    args = parser.parse_args()
    try:
        audits = load_audits()
        has_previous = bool(args.previous and args.previous.is_dir())
        if args.schedule:
            selected = select_schedule(args.schedule, audits)
            if not selected:
                print(
                    f"::notice::No audit uses schedule {args.schedule!r}; "
                    "nothing to run"
                )
                return 0
        else:
            selected = parse_selection(args.audits, audits)
        if selected is not None and not has_previous:
            raise ValueError(
                "running a subset of audits needs saved data from an earlier run; "
                "run all audits once first"
            )
    except ValueError as error:
        print(f"::error::{error}")
        return 2
    return publish(
        site=args.site,
        run_url=args.run_url,
        log_level=args.log_level,
        selected=selected,
        previous=args.previous if has_previous else None,
    )


if __name__ == "__main__":
    sys.exit(main())
