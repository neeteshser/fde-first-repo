from dotenv import load_dotenv
from langfuse import get_client

load_dotenv()
langfuse = get_client()          # reads the 3 LANGFUSE_ values from .env

print("auth ok:", langfuse.auth_check())

with langfuse.start_as_current_span(name="hello-langfuse", input={"msg": "hi"}) as span:
    span.update(output={"msg": "tracing works"})
    langfuse.update_current_trace(tags=["setup"])
    trace_id = langfuse.get_current_trace_id()

langfuse.flush()                 # traces are sent in the background; push them now
print("trace:", langfuse.get_trace_url(trace_id=trace_id))