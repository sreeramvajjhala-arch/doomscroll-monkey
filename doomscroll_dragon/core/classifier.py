"""Local activity classification using process names and optional in-memory browser keyword rules."""

from __future__ import annotations

from dataclasses import dataclass

from doomscroll_dragon.core.models import Category, ClassificationRule

KNOWN_BROWSERS: frozenset[str] = frozenset(
    {
        "chrome.exe",
        "msedge.exe",
        "firefox.exe",
        "brave.exe",
        "opera.exe",
        "vivaldi.exe",
        "arc.exe",
    }
)


@dataclass(frozen=True)
class ClassificationResult:
    app_label: str
    category: Category
    excluded: bool = False


class ActivityClassifier:
    """Resolves a foreground process and optional window title into a canonical label and category.

    Raw window titles are inspected strictly in memory and never returned or persisted.
    """

    def classify(
        self,
        process_name: str,
        window_title: str | None,
        rules: list[ClassificationRule],
        excluded_apps: set[str],
        browser_keyword_matching: bool = True,
    ) -> ClassificationResult:
        proc_clean = process_name.strip()
        proc_lower = proc_clean.lower()

        excluded_lower = {e.lower() for e in excluded_apps}
        if proc_lower in excluded_lower:
            return ClassificationResult(app_label=proc_clean, category=Category.UNKNOWN, excluded=True)

        if browser_keyword_matching and proc_lower in KNOWN_BROWSERS and window_title:
            title_lower = window_title.lower()
            for rule in rules:
                if rule.match_type == "browser_keyword" and rule.pattern and rule.pattern.lower() in title_lower:
                    if rule.label.lower() in excluded_lower:
                        return ClassificationResult(app_label=rule.label, category=Category.UNKNOWN, excluded=True)
                    return ClassificationResult(app_label=rule.label, category=rule.category)

        for rule in rules:
            if rule.match_type == "process" and rule.pattern.lower() == proc_lower:
                if rule.label.lower() in excluded_lower:
                    return ClassificationResult(app_label=rule.label, category=Category.UNKNOWN, excluded=True)
                return ClassificationResult(app_label=rule.label, category=rule.category)

        return ClassificationResult(app_label=proc_clean, category=Category.UNKNOWN)
