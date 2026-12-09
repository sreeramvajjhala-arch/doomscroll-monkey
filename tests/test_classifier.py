from doomscroll_dragon.core.classifier import ActivityClassifier
from doomscroll_dragon.core.models import Category, ClassificationRule


def test_browser_keyword_match_discards_raw_title():
    clf = ActivityClassifier()
    rules = [
        ClassificationRule(1, "browser_keyword", "youtube", "YouTube", Category.ENTERTAINMENT, True),
    ]
    res = clf.classify(
        "chrome.exe",
        "Private Playlist - Secret Title - YouTube - Google Chrome",
        rules,
        set(),
        browser_keyword_matching=True,
    )
    assert res.app_label == "YouTube"
    assert res.category == Category.ENTERTAINMENT
    assert "Secret" not in res.app_label


def test_browser_keyword_matching_disabled_uses_process_name():
    clf = ActivityClassifier()
    rules = [
        ClassificationRule(1, "browser_keyword", "youtube", "YouTube", Category.ENTERTAINMENT, True),
    ]
    res = clf.classify(
        "chrome.exe",
        "Lo-Fi - YouTube - Google Chrome",
        rules,
        set(),
        browser_keyword_matching=False,
    )
    assert res.app_label == "chrome.exe"
    assert res.category == Category.UNKNOWN


def test_excluded_process_marked_excluded():
    clf = ActivityClassifier()
    res = clf.classify("KeePass.exe", "Vault", [], {"keepass.exe"}, browser_keyword_matching=True)
    assert res.excluded is True
