"""robots.txt policy for fetched pages (course Module 8 etiquette). Parsed with the standard library, once per origin per run.
A 4xx answer for robots.txt means no rules (allow); any other failure means we do not read the site (deny), the safe reading."""
from urllib.robotparser import RobotFileParser

USER_AGENT = "due-diligence-agent/0.2"


class RobotsDisallowed(PermissionError):
    """robots.txt does not allow this URL for our user agent. The request is never sent."""


def parse_robots(text: str) -> RobotFileParser:
    parser = RobotFileParser()
    parser.parse(text.splitlines())
    return parser


def allow_all() -> RobotFileParser:
    parser = RobotFileParser()
    parser.allow_all = True
    return parser


def deny_all() -> RobotFileParser:
    parser = RobotFileParser()
    parser.disallow_all = True
    return parser


def is_allowed(parser: RobotFileParser, url: str) -> bool:
    return parser.can_fetch(USER_AGENT, url)
