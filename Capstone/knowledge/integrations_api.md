# Integrations and APIs

## Data dips from Studio
A Studio script can call the customer's systems during a call, for example a core banking API to read the account balance or a CRM to identify the caller. Use a REST call from the script (through a Snippet action) and send only the fields that are needed, such as the caller's number or an account ID.

## Security
Store API credentials securely and never hard-code them in scripts. Use HTTPS and short-lived tokens where the customer system supports them. Allow-list the CXone outbound IP ranges on the customer's firewall.

## Timeouts and fallbacks
Every external call needs a timeout of a few seconds. If the system is slow or down, the call must continue: skip the self-service step, tell the caller the information is unavailable, and route them to an agent with whatever data is available. Log failures so the customer can see how often their API was down.

## Agent screen pop
Pass the data collected in the IVR to the agent desktop so the agent sees the customer record when the call arrives (screen pop). This avoids asking the caller to repeat their details.

## CXone APIs
CXone also provides REST APIs for reporting and administration, secured with OAuth. Use a dedicated API user with the minimum permissions needed, and respect API rate limits.
