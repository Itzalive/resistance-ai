# Privacy and data handling lens

Load when the change handles personal data or user content (names, emails, messages, notes, files, locations, identifiers), changes what is logged, changes how long data is kept or where it is stored, or sends data to a third party (an email provider, analytics, a model provider, another service).

## Questions

- **What data, and whose.** Which fields does the change read, store or pass on? Is any of it personal or content a user wrote?
- **Where it goes.** Follow each field to every place it ends up: storage, logs, metrics, error reports, emails, third-party APIs. A new destination is a new data flow, even when the code change is small.
- **Who sees it.** Does anyone see data they didn't before: another user, a team, an operator reading logs, a provider?
- **How long.** Does the change keep data longer, copy it somewhere with different retention, or make deletion miss a copy?
- **Consent and purpose.** Was the data collected for this use? Would a user be surprised to see it used this way?

## High when

- personal data or user content goes to a new destination, inside or outside the system (a third-party API, a model provider, an email to someone other than its owner);
- logs, metrics or errors start carrying personal data or content;
- retention or residency changes, or a deletion path stops covering a copy.

These are High because a revert stops the flow but doesn't recall what was already sent or logged.

## Ask for

A test that the new destination receives only the fields it needs, and, where logs are touched, a test that the log line doesn't carry the content.
