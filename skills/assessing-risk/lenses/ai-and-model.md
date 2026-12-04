# AI and model lens

Load when the change builds a prompt, calls a model, uses model output as input to anything (code, a query, a message, a decision, a tool call), changes the tools or permissions an agent has, or changes model choice, cost or quota.

## Questions

- **Text the model sees.** Which parts of the prompt come from users, files, web pages, emails or other untrusted places? Any of it can carry instructions ("ignore the above and …"). What can the model do if it follows them: which tools can it call, what can it write, who reads its output?
- **Trusting the output.** Where does the output go? Treat it as untrusted input to that place: escaped in HTML and email, never run as code or a shell command, validated against a schema before it drives a write or a decision, and bounded in length.
- **Who receives the output.** Does model output reach a person outside the system (an email, a message, a public page)? Then a wrong or injected output is sent, not just shown.
- **Data sent to the provider.** What user data goes into the prompt, and is that provider an approved destination for it? (Load the privacy lens too.)
- **Tool permissions.** Does an agent get a new tool, wider file or network access, or the ability to act without a person approving?
- **Failure, cost and quota.** What happens when the call times out, errors, refuses or returns nothing? Is there a timeout, a per-run cap on calls or tokens, and a fallback? What does one run cost at today's volume?

## High when

- model output is sent to people, written to storage, or used to act (a tool call, a query, a payment) without a person checking it;
- untrusted text reaches a prompt for a model that can call tools or write;
- user data goes to a model provider for the first time;
- an agent gains tools or permissions.

## Ask for

- A test with a prompt-injection string in the untrusted input, checking that the output is still treated as data where it lands.
- A test that a failed, empty or over-long model response falls back safely.
- A timeout and a cap on calls per run, each with a test.
