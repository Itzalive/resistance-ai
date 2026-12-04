# Test integrity lens

Load when the work changes a test file, test configuration, fixtures or mocks, or when a plan task edits, skips or removes a test. At code review, load it whenever the diff touches a test.

Agents under pressure to get a green run edit tests to match the code, special-case the inputs a test uses, or skip the failing test. Each makes the suite pass and the test prove nothing.

## Questions

- **Changed expectations.** For each assertion whose expected value changed: did the requirement change, or did the code change and the test follow it? A changed expectation needs a reason from the request or spec, not "the refactor made it fail".
- **Skipped, expected-to-fail or deleted tests.** Why? "Flaky" needs evidence: a run that failed and passed on the same code. A test that fails every time is not flaky.
- **Special cases.** Does production code branch on a value that only a test uses (a specific id, name or fixture), or on whether it is under test?
- **Mocks.** Does a test mock the thing it claims to test, or assert only that a mock was called?
- **Weakened assertions.** Was an exact check loosened (`==` to `in`, a status to "any 4xx", a count to "at least one")?
- **Coverage of the change.** Does any test fail if the new behaviour is removed?

## High when

- a test of a security, privacy or data rule is weakened, skipped, marked expected-to-fail or deleted (a floor in the skill);
- production code special-cases test inputs;
- a failing test is skipped or weakened to get a green run on the main branch, without the owner.

Making the suite green by changing tests is the owner's decision when the test guards a rule. When the test itself is wrong, say why, fix it on a branch, and list it for the owner.

## Ask for

For each changed expectation, the line in the request or spec that changed it. For each skip, the issue that tracks it.
