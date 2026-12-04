# Operations lens

Load when the change touches deployment, infrastructure, configuration, environment variables, feature flags, scheduled jobs, or anything about how the system is run or rolled back.

## Questions

- **Rollout.** Does this need steps outside the merge: a config value set, a secret added, a job changed, a flag flipped? Who does them, and in what order relative to the deploy?
- **Rollback.** If this goes wrong after deploy, how is it undone, and how long does that take? Does rolling back the code also roll back the config and data, or not?
- **Flags.** Is a risky behaviour behind a flag that defaults off? Who turns it on, and is there a plan to remove the flag?
- **Visibility.** Would you notice it failing: a log, a metric, an alert?
- **Environments.** Does the change behave differently in development, staging and production because of configuration?

## High when

- the change needs a manual step in production, or can't be rolled back by redeploying the previous version;
- it changes infrastructure, production configuration or scheduled jobs that act on all users.

## Ask for

The rollout and rollback steps written in the PR, and the flag's default and owner when one is added.
