# Call recording and PCI compliance

## Recording
Record voice interactions with CXone recording and set a retention period that matches the customer's policy and local law. Tell callers that calls are recorded, in every supported language, before the conversation starts. Limit who can play recordings with roles and permissions, and keep an audit of playback.

## PCI DSS for card payments
Card numbers and security codes must never be stored in recordings. Pause recording while card details are collected and resume it afterwards, or better, take payments in a secure IVR flow where the caller enters card digits with the keypad (DTMF) so the agent never hears them. Mask DTMF tones in recordings. Never write card data into script variables, logs or CRM notes.

## Personal data
Store only the customer data needed for routing. Mask or remove personal data in logs. Agree with the customer which data may leave the region and which systems may receive it.
