# Demo results

API: http://localhost:8010

Ready: MCP connected = True, tools = ['search_documents', 'get_checklist'], knowledge sections = 23, model = openai/gpt-oss-20b

## S1: Bank: bilingual IVR, callback, VIP routing, PCI

> Acme Bank wants an English and Spanish IVR. Customers can hear their balance from the core banking API. Offer a callback when the wait is over 5 minutes. VIP customers should go to senior agents. Calls are recorded and card payments must be PCI compliant.

**Status:** complete · turn 1 · 4.44 s · session `ses-1f43fbcea8e2`

Implement a bilingual IVR that retrieves balances via core banking API, offers callbacks after 5 minutes, routes VIPs to senior agents, and records calls with PCI‑compliant handling of card data.

Extracted: channels ['voice'], languages ['English', 'Spanish'], features ['IVR menu', 'balance inquiry', 'callback', 'VIP routing', 'call recording']

1. **Create bilingual IVR script** (IVR menu): Ask for language at start, store choice, and route to the corresponding language skill. [ivr_studio#3]
2. **Configure balance inquiry integration** (balance inquiry): Add a REST call snippet to the Studio script to fetch the account balance using the caller’s number. [integrations_api#1]
3. **Configure callback offer threshold** (callback): Set the estimated wait time threshold to 5 minutes so the system offers a callback when the wait exceeds this value. [queue_callback#1]
4. **Define callback retry policy** (callback): Set 2 retries 5 minutes apart, log each callback result, and define post‑retry actions. [queue_callback#3]
5. **Implement VIP routing** (VIP routing): Identify VIP callers via ANI lookup, assign a higher initial priority or route to a dedicated skill staffed by senior agents. [acd_routing#3]
6. **Configure call recording and PCI compliance** (call recording): Play a recording notice in both languages, set retention, pause recording during card data collection, mask DTMF tones, and ensure card data is never stored. [recording_compliance#1, recording_compliance#2]

**Checklists:** IVR checklist, Routing checklist, Queue callback checklist, Recording and compliance checklist, Integrations checklist

Trace: analyse(in_scope=True) → retrieve(mcp, 8 sources, 5 checklists) → draft(#1, 6 steps) → validate(0 problems) → finalize

## S2: Follow-up in the same session: add web chat

> Also add a web chat channel for the same customers, routed to the same VIP agents.

**Status:** complete · turn 2 · 14.55 s · session `ses-1f43fbcea8e2`

Implement a bilingual IVR that retrieves balances via core banking API, offers callbacks after 5 minutes, routes VIPs to senior agents, records calls with PCI‑compliant handling of card data, and extends the same routing logic to web chat.

Extracted: channels ['voice', 'chat'], languages ['English', 'Spanish'], features ['IVR menu', 'balance inquiry', 'callback', 'VIP routing', 'call recording', 'chat']

1. **Create bilingual IVR script** (IVR menu): Build a Studio script that prompts for language selection and routes to language‑specific prompts and skills. [ivr_studio#3]
2. **Configure balance inquiry integration** (balance inquiry): Add a Snippet action in the IVR to call the core banking API and retrieve the caller’s account balance. [integrations_api#1]
3. **Configure callback offer threshold** (callback): Set the system to offer a callback when the estimated wait time exceeds 5 minutes. [queue_callback#1]
4. **Define callback retry policy** (callback): Configure two retries 5 minutes apart and log each callback result for reporting. [queue_callback#3]
5. **Implement VIP routing** (VIP routing): Identify VIPs via ANI lookup in the CRM and assign a higher initial priority or route to a dedicated skill staffed by senior agents. [acd_routing#3]
6. **Configure call recording and PCI compliance** (call recording): Record calls with a notice in both languages, pause recording during card entry, mask DTMF tones, and ensure card data is never stored in recordings. [recording_compliance#2, recording_compliance#1]

**Risks:**
- Not covered by the knowledge base: chat channel routing to VIP agents.
- Not covered by the knowledge base: identification of VIP customers.
- Not covered by the knowledge base: payment processing system for card payments.
- Not covered by the knowledge base: whether callback is offered automatically after 5 minutes or as an option.

**Checklists:** IVR checklist, Routing checklist, Queue callback checklist, Recording and compliance checklist, Integrations checklist

Trace: analyse(in_scope=True) → retrieve(mcp, 8 sources, 5 checklists) → draft(#1, 6 steps) → validate(0 problems) → finalize

## S3: Retail: holiday peak, callback and go-live

> A retailer is moving its customer service line to CXone before the holiday peak. They need business hours and holiday messages, queue callback when it is busy, and a safe go-live with a rollback plan.

**Status:** fallback · turn 1 · 41.24 s · session `ses-b82da96b4311`

The assistant can't draft a plan right now (the language model is unavailable). Below are the checklists and knowledge-base sections that match your requirement.

Extracted: channels [], languages [], features ['business hours', 'holiday messages', 'queue callback', 'go-live with rollback plan']

**Warnings:**
- draft failed: rate_limit

**Checklists:** IVR checklist, Routing checklist, Queue callback checklist, Go-live checklist

Trace: analyse(in_scope=True) → retrieve(mcp, 7 sources, 4 checklists) → draft(ERROR rate_limit) → finalize

## S4: Insurance: CRM screen pop and API fallback

> An insurer wants the IVR to identify callers from their phone number using the CRM API, show the customer record to the agent, and keep calls working if the CRM is down.

**Status:** complete · turn 1 · 25.96 s · session `ses-0d293d47302a`

Use a Studio script to call the CRM API for caller identification, pass the data to the agent via screen pop, implement a timeout and fallback to keep the call flowing, log failures, and enforce PCI compliance for any card data.

Extracted: channels ['voice'], languages [], features ['IVR caller identification', 'CRM integration', 'agent display', 'fallback mechanism']

1. **Identify Caller via CRM API** (IVR caller identification): Use a Studio script with a Snippet action to call the CRM API, passing the caller's number and retrieving the customer record. [integrations_api#1]
2. **Screen Pop Customer Record to Agent** (agent display): Pass the retrieved customer data to the agent desktop using the screen pop integration so the agent sees the record upon call arrival. [integrations_api#4]
3. **Implement Timeout and Fallback** (fallback mechanism): Set a timeout on the CRM API call; if it fails, skip the self‑service step, inform the caller that information is unavailable, and route them to an agent with whatever data is available. [integrations_api#3]
4. **Log External Call Failures** (fallback mechanism): Record any CRM API failures so that the frequency of downtime can be monitored and addressed. [integrations_api#3]
5. **Ensure PCI Compliance for Card Data** (IVR caller identification): If card numbers are collected, pause recording during entry, mask DTMF tones, and never store card data in logs or CRM notes. [recording_compliance#2]

**Risks:**
- Not covered by the knowledge base: Map every phone number (POC) to a Studio script
- Not covered by the knowledge base: Which CRM system/API is used?
- Not covered by the knowledge base: What fallback mechanism is desired when CRM is down?
- Not covered by the knowledge base: What language(s) should the IVR support?
- Not covered by the knowledge base: What agent display platform is used?

**Checklists:** IVR checklist, Integrations checklist

Trace: analyse(in_scope=True) → retrieve(mcp, 4 sources, 2 checklists) → draft(#1, 5 steps) → validate(0 problems) → finalize

## S5: Out of scope

> Write me a short poem about the sea and the moon.

**Status:** out_of_scope · turn 1 · 15.9 s · session `ses-375d2a941deb`

This assistant only covers CXone contact-centre implementations.

Extracted: channels [], languages [], features []

Trace: analyse(in_scope=False) → finalize

## S6: Failure: language model unavailable (simulated)

> Utility company wants an IVR menu and a callback when the wait is long.

**Status:** fallback · turn 1 · 0.01 s · session `ses-712304657db7`

The assistant can't draft a plan right now (the language model is unavailable). Below are the checklists and knowledge-base sections that match your requirement.

**Warnings:**
- analyse failed: rate_limit

**Checklists:** IVR checklist, Queue callback checklist

Trace: analyse(ERROR rate_limit) → finalize

## S7: Failure: invalid input

> short

HTTP 422: `invalid_input`: requirement: String should have at least 10 characters
