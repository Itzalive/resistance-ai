# Deployment and operations lens

Load when the work touches deployment, infrastructure, configuration, environment variables, feature flags, scheduled jobs, actions queued to run later, or anything about how the system is run or rolled back.

## Questions

- **Rollout.** Does this need steps outside the merge: a config value set, a secret added, a job changed, a flag flipped? Who does them, and in what order relative to the deploy?
- **Rollback.** If this goes wrong after deploy, how is it undone, and how long does that take? Does rolling back the code also roll back the config and data, or not?
- **Flags.** Is a risky behaviour behind a flag that defaults off? Who turns it on, and is there a plan to remove the flag?
- **Visibility.** Would you notice it failing: a log, a metric, an alert?
- **Environments.** Does the change behave differently in development, staging and production because of configuration? Are those environments actually separate, or does a shared URL or credential mean a "dev" step reaches production?
- **Deferred actions.** If the work queues something to run later (a job, a scheduled task, an action a model proposed), trace it to what executes it, when, with what permissions, and behind what approval.

## CIA for deployment

- **Confidentiality.** Are secrets in configuration kept out of the repository, logs and build output? Does a new environment variable or config file carry a credential that ends up committed or printed?
- **Integrity.** Can configuration drift between environments, or be changed by someone who shouldn't? Is what gets deployed the reviewed commit?
- **Availability.** Does the rollout need downtime, or a step that fails halfway and leaves the system broken? Is there a health check before traffic moves?

## High when

- the change needs a manual step in production, or can't be rolled back by redeploying the previous version;
- it changes infrastructure, production configuration or scheduled jobs that act on all users;
- a secret is committed, or environments that should be separate share a resource.

## Ask for

The rollout and rollback steps written in the PR, and the flag's default and owner when one is added.
