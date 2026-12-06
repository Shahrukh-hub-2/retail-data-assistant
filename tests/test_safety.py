from agent.sql_tool import is_safe, is_write_request
from rag.pipeline import chunk_text


def test_select_is_safe():
    assert is_safe("SELECT * FROM sales")


def test_delete_is_blocked():
    assert not is_safe("DELETE FROM sales")


def test_two_statements_are_blocked():
    assert not is_safe("SELECT * FROM sales; DROP TABLE sales")


def test_write_request_is_detected():
    assert is_write_request("Please delete all the sales data")


def test_read_request_is_allowed():
    assert not is_write_request("Which store sold the most units?")


def test_chunks_overlap():
    text = "one two three four five six seven eight nine ten"
    chunks = chunk_text(text, chunk_size=4, overlap=1)
    assert chunks == [
        "one two three four",
        "four five six seven",
        "seven eight nine ten",
    ]