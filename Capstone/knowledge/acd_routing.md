# ACD skills and routing

## Skills
A skill is a queue for one type of work, such as Billing_EN_Voice. Create skills per media type (voice, chat, email) and per language when agents differ. Agents are assigned to skills with a proficiency level; higher proficiency agents get contacts first. Group agents into teams for reporting and permissions.

## Routing a contact
The Studio script routes a call by requesting an agent with a skill (a ReqAgent action). Before that, set variables the agent will need, such as the account number or the reason for calling, so they appear on the agent's screen.

## Priority and VIP routing
Skill priority controls which waiting contacts are answered first. Each contact gets an initial priority that can rise the longer it waits (acceleration) up to a maximum. For VIP customers, identify them early (for example by looking up the caller's number, ANI, in the CRM) and either give the contact a higher initial priority or route it to a dedicated skill staffed by senior agents.

## Overflow and service levels
Define a service level per skill, for example 80% of calls answered within 20 seconds. If no agent is available within a set time, overflow the contact to a secondary skill or offer a callback. Watch service level and abandon rate in real-time dashboards after go-live.
