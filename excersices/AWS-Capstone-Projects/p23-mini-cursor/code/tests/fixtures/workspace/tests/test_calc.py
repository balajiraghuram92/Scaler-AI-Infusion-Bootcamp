"""Fictional tests for the Mini Cursor fixture. Not real code. test_add fails on purpose."""

from calc import add, multiply


def test_add_adds_two_numbers():
    assert add(2, 3) == 5


def test_multiply_multiplies_two_numbers():
    assert multiply(2, 3) == 6
