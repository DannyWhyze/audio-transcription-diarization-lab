from src.utils.search_helper import find_matches, next_match_index


def test_find_matches_case_insensitive():
    assert find_matches("Hello HELLO hello", "hello") == [(0, 5), (6, 11), (12, 17)]


def test_find_matches_empty_query():
    assert find_matches("some text", "") == []


def test_find_matches_empty_text():
    assert find_matches("", "abc") == []


def test_find_matches_no_match():
    assert find_matches("hello world", "xyz") == []


def test_find_matches_multiple_and_adjacent():
    assert find_matches("aaa", "aa") == [(0, 2), (1, 3)]


def test_find_matches_multiline_offsets():
    text = "abc\ndef"
    assert find_matches(text, "de") == [(4, 6)]


def test_find_matches_query_longer_than_text():
    assert find_matches("abc", "abcd") == []


def test_next_match_index_no_matches():
    assert next_match_index(-1, 0, 1) == -1
    assert next_match_index(0, 0, -1) == -1


def test_next_match_index_from_none_active():
    assert next_match_index(-1, 3, 1) == 0
    assert next_match_index(-1, 3, -1) == 2


def test_next_match_index_steps():
    assert next_match_index(1, 3, 1) == 2
    assert next_match_index(1, 3, -1) == 0


def test_next_match_index_wraps_forward():
    assert next_match_index(2, 3, 1) == 0


def test_next_match_index_wraps_backward():
    assert next_match_index(0, 3, -1) == 2


def test_next_match_index_single_match_stays_put():
    assert next_match_index(0, 1, 1) == 0
    assert next_match_index(0, 1, -1) == 0
