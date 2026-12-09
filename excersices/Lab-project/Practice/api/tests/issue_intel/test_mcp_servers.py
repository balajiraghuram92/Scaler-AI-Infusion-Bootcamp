"""Read-only MCP tool logic over the synthetic Jira and Slack fixtures (no server process started)."""

import asyncio

from bots.issue_intel.mcp_servers import jira_server, slack_server


def test_jira_search_finds_acme_123_by_summary_and_component():
    keys = {h["key"] for h in jira_server.search_issues("off by a cent")}
    assert "ACME-123" in keys
    assert {h["key"] for h in jira_server.search_issues("billing")} >= {"ACME-123", "ACME-101", "ACME-105"}
    assert jira_server.search_issues("   ") == []


def test_jira_get_issue_returns_record_or_none():
    issue = jira_server.get_issue("ACME-123")
    assert issue is not None
    assert issue["affected_versions"] == ["2021.3", "2022.3"]
    assert issue["fix_versions"] == ["main"]
    assert jira_server.get_issue("ACME-999") is None


def test_slack_search_returns_messages_with_thread_ids():
    hits = slack_server.search_messages("ACME-123")
    assert {h["thread_id"] for h in hits} == {"T-1001"}
    assert all({"thread_id", "channel", "user", "ts", "text"} <= set(h) for h in hits)
    assert slack_server.search_messages("") == []


def test_slack_get_thread_returns_all_messages_or_none():
    thread = slack_server.get_thread("T-1001")
    assert thread is not None and thread["channel"] == "support-escalations"
    assert len(thread["messages"]) == 3
    assert slack_server.get_thread("T-9999") is None


def test_servers_expose_only_read_tools():
    jira_tools = {t.name for t in asyncio.run(jira_server.mcp.list_tools())}
    slack_tools = {t.name for t in asyncio.run(slack_server.mcp.list_tools())}
    assert jira_tools == {"search_issues", "get_issue"}
    assert slack_tools == {"search_messages", "get_thread"}
