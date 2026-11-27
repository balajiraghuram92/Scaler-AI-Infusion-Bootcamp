"""Offline checks on the least-privilege login: database-url, script 09 and the p15 SQL file (DESIGN section 12, item 5).

Split out of test_scripts.py on 28 Nov 2026 to keep each test file under 150 lines.
"""

from pathlib import Path

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"


def read(name: str) -> str:
    return (DEPLOY / name).read_text(encoding="utf-8")


def test_api_connects_as_the_least_privilege_login() -> None:
    # Decided 28 Nov 2026 (DESIGN section 12, item 5): database-url names inventory_app, never the admin login.
    text = read("03-postgres.sh")
    url_line = [line for line in text.splitlines() if line.startswith("kv_set database-url")]
    assert len(url_line) == 1
    assert "postgresql+psycopg://inventory_app:" in url_line[0]
    assert "${PG_ADMIN}" not in url_line[0]
    assert "inventory-app-db-password" in text
    assert "inventory-retention-db-password" in text


def test_least_privilege_script_reads_p15_sql_and_hides_passwords() -> None:
    text = read("09-least-privilege.sh")
    assert "scripts/least_privilege.sql" in text
    assert "\\set app_password" in text and "\\set retention_password" in text
    assert "-v app_password" not in text and "-v retention_password" not in text, "passwords must not go on the psql command line"
    assert "--set ON_ERROR_STOP=1" in text
    assert "inventory-app-db-password" in text and "inventory-retention-db-password" in text


def test_least_privilege_script_checks_the_tables_before_granting() -> None:
    text = read("09-least-privilege.sh")
    assert "'products', 'stock_movements', 'chat_log'" in text
    assert '"$TABLES" != "3"' in text


def test_no_copy_of_the_p15_sql_lives_in_this_project() -> None:
    project = DEPLOY.parents[1]
    assert not list(project.rglob("least_privilege.sql")), "read p15's file through APP_CODE_DIR instead"
