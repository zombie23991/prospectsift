from prospectsift.messaging.parsers import parse_llm_json


def test_parse_llm_json_extracts_object_from_text():
    parsed, error = parse_llm_json('prefix {"first_message":"hello"} suffix')
    assert error is None
    assert parsed == {"first_message": "hello"}
