"""Schema validation: structured LLM outputs must match the JSON schema."""
import jsonschema
import pytest

from agents import Design, Spec

SPEC_SCHEMA = Spec.model_json_schema()
DESIGN_SCHEMA = Design.model_json_schema()

GOOD_SPEC = {"request_type": "question", "objectives": ["explain vector search"],
             "constraints": [], "topics": ["vector search"]}


def valid(schema, data):
    try:
        jsonschema.validate(data, schema)
        return True
    except jsonschema.ValidationError:
        return False


def test_good_spec_passes():
    assert valid(SPEC_SCHEMA, GOOD_SPEC)


@pytest.mark.parametrize("bad, why", [
    ({**GOOD_SPEC, "request_type": "chitchat"}, "request_type not in the allowed list"),
    ({k: v for k, v in GOOD_SPEC.items() if k != "topics"}, "required field missing"),
    ({**GOOD_SPEC, "objectives": "explain vector search"}, "string instead of list"),
])
def test_bad_spec_fails(bad, why):
    assert not valid(SPEC_SCHEMA, bad), why


def test_good_design_passes():
    assert valid(DESIGN_SCHEMA, {"solution": "Use hybrid search (page 6).", "covered": ["x"],
                                 "missing_topics": []})


def test_schema_shaped_reply_fails():
    # the real Groq bug from day 19: the answer comes back wrapped like a schema
    wrapped = {"description": "", "properties": {"solution": "x", "covered": [], "missing_topics": []}}
    assert not valid(DESIGN_SCHEMA, wrapped)


@pytest.mark.live
def test_live_analyst_output_matches_schema():
    from agents import analyst
    out = analyst({"request": "What is vector search?"})
    assert valid(SPEC_SCHEMA, out["spec"])
    assert out["spec"]["request_type"] == "question"