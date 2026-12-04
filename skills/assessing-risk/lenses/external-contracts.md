# External contracts lens

Load when the change alters something code or people outside this repo depend on: a public or client-facing API (routes, fields, types, status codes, error text that clients match), webhooks, events or messages on a queue, file or export formats, a CLI's flags or output, or an email or notification sent to people.

## Questions

- **Who depends on it.** Which clients, services, scripts or people read this, and can they be updated at the same time? If you can't see them from the repo, say so.
- **Compatible or breaking.** Adding an optional field is usually compatible; removing or renaming a field, changing a type, a status code, an ordering clients rely on, or error text clients match on is breaking.
- **What has gone out.** For messages, emails and webhooks: once sent, they can't be recalled. What does the receiver do with a wrong one?
- **Versioning.** Does the repo version this contract? Does the change need a new version, a deprecation period, or a changelog entry?

## High when

- the change breaks a contract a client outside the repo depends on;
- a message, email or webhook goes to people or systems outside the repo with new content, new recipients or new timing.

A change only to user-visible wording or ordering inside the product, with no client matching on it, is usually Medium.

## Ask for

A test pinning the contract's shape (a fixture or a snapshot of the response or message), and for anything sent, a test of the exact recipients and content.
