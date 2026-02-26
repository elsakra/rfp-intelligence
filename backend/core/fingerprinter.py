"""
Platform fingerprinting — detects procurement platforms from HTML content.

Goes deeper than html_utils.detect_platform by analyzing script tags,
form actions, CSS classes, iframes, and meta tags.
"""
from __future__ import annotations

from typing import Optional

from bs4 import BeautifulSoup


_PLATFORM_RULES: dict[str, dict] = {
    "coupa": {
        "domains": ["coupa.com", "coupahost.com", "coupalink.com", "coupasupplier.com"],
        "scripts": ["coupa"],
        "meta_hints": ["coupa"],
        "text_hints": ["coupa supplier portal", "powered by coupa"],
    },
    "oracle": {
        "domains": ["oracle.com", "oraclecloud.com"],
        "scripts": ["oracle", "isupplier"],
        "meta_hints": ["oracle isupplier"],
        "text_hints": ["oracle isupplier", "oracle procurement cloud", "oracle supplier portal"],
    },
    "sap_ariba": {
        "domains": ["ariba.com", "sap.com"],
        "scripts": ["ariba"],
        "meta_hints": ["ariba", "sap business network"],
        "text_hints": ["sap ariba", "ariba network", "sap business network", "ariba discovery"],
    },
    "jaggaer": {
        "domains": ["jaggaer.com", "sciquest.com", "pool4tool.com"],
        "scripts": ["jaggaer", "sciquest"],
        "meta_hints": ["jaggaer"],
        "text_hints": ["jaggaer", "sciquest", "pool4tool"],
    },
    "ivalua": {
        "domains": ["ivalua.com"],
        "scripts": ["ivalua"],
        "meta_hints": ["ivalua"],
        "text_hints": ["ivalua", "powered by ivalua"],
    },
    "workday": {
        "domains": ["workday.com", "myworkday.com", "myworkdayjobs.com"],
        "scripts": ["workday"],
        "meta_hints": ["workday"],
        "text_hints": ["workday strategic sourcing", "workday procurement"],
    },
}


def fingerprint_platform(html: str) -> Optional[str]:
    """
    Analyze HTML for procurement platform indicators.
    Returns platform name or None.
    """
    lower = html.lower()
    soup = BeautifulSoup(html, "lxml")

    for platform, rules in _PLATFORM_RULES.items():
        # Check link hrefs and iframe srcs
        for tag in soup.find_all(["a", "iframe", "script", "link"], src=True):
            src = (tag.get("src") or tag.get("href") or "").lower()
            for domain in rules["domains"]:
                if domain in src:
                    return platform

        for a in soup.find_all("a", href=True):
            href = a["href"].lower()
            for domain in rules["domains"]:
                if domain in href:
                    return platform

        # Check script tag contents
        for script in soup.find_all("script"):
            script_text = (script.string or "").lower()
            for hint in rules["scripts"]:
                if hint in script_text:
                    return platform

        # Check form actions
        for form in soup.find_all("form", action=True):
            action = form["action"].lower()
            for domain in rules["domains"]:
                if domain in action:
                    return platform

        # Check visible text
        for hint in rules["text_hints"]:
            if hint in lower:
                return platform

    return None
