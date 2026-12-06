# Tests with mocks, fakes and test-only code

Loaded by `writing-plans` step 7 when a task's tests need mocks, test-only methods or partial fakes. A mock stands in for what is slow, external or nondeterministic; the test still checks what the code under test does.

## Assert on the code's behaviour, not the mock's

A test that asserts a mock exists, or that it was called with what the code passes it, passes whenever the mock is wired up and proves nothing about the code. Assert on an output or an effect the real code produces. If the mock is all there is to assert on, unmock it, or write "no test" with the reason (`testing.md` §1).

```typescript
// Passes as long as the mock renders: tests the mock
expect(screen.getByTestId('sidebar-mock')).toBeInTheDocument();

// Tests the page: the real sidebar renders its navigation
expect(screen.getByRole('navigation')).toBeInTheDocument();
```

## Keep test-only methods out of production code

A method only tests call, such as a `destroy()` for cleanup, reads as API, can be called in production, and often puts a lifecycle in a class that doesn't own it. Put it in the tests' helpers, working through the class's real interface.

## Know what a mock removes before adding it

Mocking a method removes its side effects too. If the test depends on one (the config write that makes a second `addServer(config)` a duplicate), the test passes or fails for the wrong reason. Mock the slow or external operation underneath instead. When it isn't clear what the test needs, run it against the real code first and see.

## Make a fake as complete as the real thing

A fake response with only the fields the test reads hides what downstream code uses: the test passes and the integration fails on `response.metadata.requestId`. Copy the real shape, every field, from the API's documentation, a recorded response or its type.

## When the mock outgrows the test

The mock setup is longer than the test, the test breaks when the mock changes, or the mock lacks methods the real object has: use the real component or an in-memory fake instead. An integration test is often simpler than the mocks it replaces.
