"""Reject rulebooks that the engine cannot evaluate safely."""

from __future__ import annotations

import re

from htma.core.elements import SYMBOLS
from htma.core.expr import find_cycles
from htma.models.expr import AllOf, AnyOf, Band, Expr, LevelCmp, NotOf, RatioCmp
from htma.models.issues import Issue
from htma.models.rulebook import SUPPORTED_SCHEMA, Citation, PatternRule, Rulebook

_PATTERN_ID = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
_HASH = re.compile(r"^sha256:[0-9a-f]{64}$")
_BANNED = re.compile(
    r"\b(you|your|supplement|dosage|dose|diagnose|diagnosis|treat|cure)\b"
    r"|clinical decision support",
    re.IGNORECASE,
)
_NOTE_FRAME = re.compile(r"^(ARL|Wilson|TEI) literature (describes|discusses)\b")
_NOTE_KINDS = frozenset({"association", "approach"})


class RulebookError(Exception):
    """The rulebook failed validation. `issues` lists every problem."""

    def __init__(self, issues: list[Issue]) -> None:
        self.issues = issues
        detail = "; ".join(f"{item.path or '<rulebook>'}: {item.message}" for item in issues)
        super().__init__(detail)


def schema_issue(version: object) -> Issue | None:
    if version == SUPPORTED_SCHEMA:
        return None
    return Issue(
        level="error",
        path="schema_version",
        code="unsupported_schema",
        message=(
            f"Rulebook schema_version {version!r} is not supported by this engine "
            f"(supported: {SUPPORTED_SCHEMA}). Upgrade htma-patterns, or rewrite the "
            "rulebook to schema 1.0."
        ),
    )


def validate_rulebook(rulebook: Rulebook) -> list[Issue]:
    """Return every error. An empty list means the book may be evaluated."""
    issues: list[Issue] = []
    found = schema_issue(rulebook.schema_version)
    if found is not None:
        issues.append(found)
    if not _HASH.match(rulebook.content_hash):
        issues.append(
            Issue(
                level="error",
                path="content_hash",
                code="bad_hash",
                message="content_hash must look like sha256:<64 hex characters>",
            )
        )
    _citations(rulebook, issues)
    _ideals(rulebook, issues)
    _ratios(rulebook, issues)
    _patterns(rulebook, issues)
    return issues


def _citations(rulebook: Rulebook, issues: list[Issue]) -> None:
    seen: set[str] = set()
    for index, citation in enumerate(rulebook.citations):
        path = f"citations[{index}]"
        if citation.id in seen:
            issues.append(
                Issue(level="error", path=path, code="duplicate", message="duplicate citation id")
            )
        seen.add(citation.id)
        if not citation.title.strip():
            issues.append(
                Issue(level="error", path=f"{path}.title", code="missing", message="title is empty")
            )
        if not citation.url and not citation.locator:
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="missing_citation",
                    message="a citation needs a url or a locator",
                )
            )


def _ideals(rulebook: Rulebook, issues: list[Issue]) -> None:
    seen: set[str] = set()
    known = {item.id for item in rulebook.citations}
    for ideal in rulebook.ideals:
        if ideal.symbol in seen:
            issues.append(
                Issue(
                    level="error",
                    path=f"ideals.{ideal.symbol}",
                    code="duplicate",
                    message="duplicate ideal",
                )
            )
        seen.add(ideal.symbol)
        if ideal.symbol not in SYMBOLS:
            issues.append(
                Issue(
                    level="error",
                    path=f"ideals.{ideal.symbol}",
                    code="unknown_element",
                    message=f"unknown element {ideal.symbol}",
                )
            )
        if ideal.citation_id is not None and ideal.citation_id not in known:
            issues.append(
                Issue(
                    level="error",
                    path=f"ideals.{ideal.symbol}.citation",
                    code="unknown_citation",
                    message=f"unknown citation {ideal.citation_id}",
                )
            )


def _ratios(rulebook: Rulebook, issues: list[Issue]) -> None:
    seen: set[str] = set()
    known = {item.id for item in rulebook.citations}
    for spec in rulebook.ratios:
        path = f"ratios.{spec.id}"
        if spec.id in seen:
            issues.append(
                Issue(level="error", path=path, code="duplicate", message="duplicate ratio")
            )
        seen.add(spec.id)
        for symbol, role in ((spec.numerator, "numerator"), (spec.denominator, "denominator")):
            if symbol not in SYMBOLS:
                issues.append(
                    Issue(
                        level="error",
                        path=f"{path}.{role}",
                        code="unknown_element",
                        message=f"unknown element {symbol}",
                    )
                )
        if spec.citation_id is not None and spec.citation_id not in known:
            issues.append(
                Issue(
                    level="error",
                    path=f"{path}.citation",
                    code="unknown_citation",
                    message=f"unknown citation {spec.citation_id}",
                )
            )


def _literature_notes(
    pattern: PatternRule,
    *,
    path: str,
    issues: list[Issue],
    citations: dict[str, Citation],
) -> None:
    for index, note in enumerate(pattern.literature_notes):
        note_path = f"{path}.literature_notes[{index}]"
        if note.kind not in _NOTE_KINDS:
            issues.append(
                Issue(
                    level="error",
                    path=note_path,
                    code="bad_literature_note",
                    message="kind must be association or approach",
                )
            )
        if not note.citation_id:
            issues.append(
                Issue(
                    level="error",
                    path=note_path,
                    code="missing_citation",
                    message="every literature note requires a citation",
                )
            )
            continue
        citation = citations.get(note.citation_id)
        if not isinstance(citation, Citation):
            issues.append(
                Issue(
                    level="error",
                    path=note_path,
                    code="unknown_citation",
                    message=f"unknown citation {note.citation_id}",
                )
            )
            continue
        if not citation.title or not citation.url or citation.accessed is None:
            issues.append(
                Issue(
                    level="error",
                    path=note_path,
                    code="incomplete_citation",
                    message="a literature note citation needs a title, URL, and accessed date",
                )
            )
        if not note.text.strip() or _NOTE_FRAME.match(note.text.strip()) is None:
            issues.append(
                Issue(
                    level="error",
                    path=note_path,
                    code="bad_literature_note",
                    message=(
                        "a literature note must start with "
                        "'ARL literature describes' or the Wilson or TEI form"
                    ),
                )
            )
        if _BANNED.search(note.text):
            issues.append(
                Issue(
                    level="error",
                    path=note_path,
                    code="prohibited_language",
                    message=(
                        "prohibited phrase; notes describe the source, not a person or a protocol"
                    ),
                )
            )


def _patterns(rulebook: Rulebook, issues: list[Issue]) -> None:
    known_citations = {item.id for item in rulebook.citations}
    known_ratios = {item.id for item in rulebook.ratios}
    known_ideals = {item.symbol for item in rulebook.ideals}
    ids = [item.id for item in rulebook.patterns]
    if len(ids) != len(set(ids)):
        issues.append(
            Issue(level="error", path="patterns", code="duplicate", message="duplicate pattern id")
        )
    known_patterns = set(ids)
    pairs: list[tuple[str, Expr]] = []
    for index, pattern in enumerate(rulebook.patterns):
        path = f"patterns[{index}]"
        pairs.append((pattern.id, pattern.when))
        if _PATTERN_ID.match(pattern.id) is None:
            issues.append(
                Issue(
                    level="error",
                    path=f"{path}.id",
                    code="bad_id",
                    message="pattern id must be dot-delimited lowercase, such as oxidation.fast",
                )
            )
        prefix = pattern.id.split(".", 1)[0]
        if prefix != pattern.category:
            issues.append(
                Issue(
                    level="error",
                    path=f"{path}.category",
                    code="bad_category",
                    message="category must match the pattern id prefix",
                )
            )
        if not pattern.citations:
            issues.append(
                Issue(
                    level="error",
                    path=f"{path}.citations",
                    code="missing_citation",
                    message="a pattern requires at least one citation",
                )
            )
        for citation_id in pattern.citations:
            if citation_id not in known_citations:
                issues.append(
                    Issue(
                        level="error",
                        path=f"{path}.citations",
                        code="unknown_citation",
                        message=f"unknown citation {citation_id}",
                    )
                )
        for field in (pattern.description, pattern.severity_basis):
            if _BANNED.search(field):
                issues.append(
                    Issue(
                        level="error",
                        path=path,
                        code="prohibited_language",
                        message="prohibited phrase; describe a measurement, not a person",
                    )
                )
                break
        _literature_notes(
            pattern,
            path=path,
            issues=issues,
            citations={item.id: item for item in rulebook.citations},
        )
        _walk_expr(
            pattern.when,
            path=f"{path}.when",
            issues=issues,
            ratios=known_ratios,
            ideals=known_ideals,
            patterns=known_patterns,
        )
    for cycle in find_cycles(pairs):
        issues.append(
            Issue(
                level="error",
                path="patterns",
                code="cycle",
                message="pattern references form a cycle: " + " -> ".join(cycle),
            )
        )


def _walk_expr(
    expr: Expr,
    *,
    path: str,
    issues: list[Issue],
    ratios: set[str],
    ideals: set[str],
    patterns: set[str],
) -> None:
    if isinstance(expr, (AllOf, AnyOf)):
        if not expr.items:
            issues.append(
                Issue(level="error", path=path, code="empty_group", message="empty group")
            )
        for index, child in enumerate(expr.items):
            _walk_expr(
                child,
                path=f"{path}[{index}]",
                issues=issues,
                ratios=ratios,
                ideals=ideals,
                patterns=patterns,
            )
        return
    if isinstance(expr, NotOf):
        _walk_expr(
            expr.item,
            path=f"{path}.not",
            issues=issues,
            ratios=ratios,
            ideals=ideals,
            patterns=patterns,
        )
        return
    if isinstance(expr, LevelCmp):
        if expr.level not in SYMBOLS:
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="unknown_element",
                    message=f"unknown element {expr.level}",
                )
            )
        if expr.ideal and expr.level not in ideals:
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="missing_ideal",
                    message=f"no ideal is defined for {expr.level}",
                )
            )
        return
    if isinstance(expr, RatioCmp):
        if expr.ratio not in ratios:
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="unknown_ratio",
                    message=f"unknown ratio {expr.ratio}",
                )
            )
        return
    if isinstance(expr, Band):
        if expr.level not in SYMBOLS:
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="unknown_element",
                    message=f"unknown element {expr.level}",
                )
            )
        return
    if expr.pattern not in patterns:
        issues.append(
            Issue(
                level="error",
                path=path,
                code="unknown_pattern",
                message=f"unknown pattern {expr.pattern}",
            )
        )
