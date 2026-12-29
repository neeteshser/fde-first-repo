# IVR design with CXone Studio

## Points of contact and scripts
Every inbound phone number is a point of contact (POC). Each POC is linked to one Studio script. The script decides what the caller hears and where the call goes. Keep one main script per business line and move shared logic, such as business hours checks, into reusable sub-scripts so changes are made in one place.

## Menus and prompts
Use a Menu action for DTMF choices and keep each menu to four options or fewer, with the most common option first. Always offer a way to reach an agent and repeat the menu once on no input or an invalid key before routing to a default skill. Record prompts for every language you support and store them with a clear naming pattern such as en_main_menu and es_main_menu.

## Multiple languages (bilingual IVR)
Ask for the language at the start ("For English press 1, para español oprima 2") or detect it from the dialled number. Store the choice in a script variable and use it to pick prompts and to route the call to a language skill. Each supported language needs its own prompts, its own agents with that language skill, and test calls in that language.

## Business hours and holidays
Check business hours and holiday lists before queuing a call. Out of hours, play a closed message and offer voicemail or a callback during the next opening period. Keep hours in a shared schedule so every script uses the same calendar.

## Testing and releases
Test scripts with test calls in a non-production POC before go-live. Save a new version for every change, write a short change note, and keep the previous version ready for rollback.
