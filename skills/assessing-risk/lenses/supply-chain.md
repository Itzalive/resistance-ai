# Supply chain lens

Load when the change adds, removes or upgrades a dependency, edits a lockfile, changes a build script, a CI workflow or a container image, or downloads and runs a tool.

## Questions

- **Does it exist.** Check that each new package exists under that exact name in its registry, is the project you mean (not a look-alike), and is maintained. A name a model suggested is unverified until you check.
- **Pinned.** Is the version pinned in the lockfile? Does an upgrade cross a major version?
- **What it can do.** Does it run install scripts? What does it get access to at build or run time?
- **CI and build.** Does the change alter what runs with the repo's secrets, who can trigger it, or what gets published?

## High when

- a new dependency is added, or a dependency moves to a new major version;
- a CI or build change touches secrets, publishing, or who can run it;
- a tool is downloaded and run without a pinned version and checksum.

## Ask for

The registry page or `npm view` / `pip index versions` output for each new package, cited in the log entry, and the lockfile diff reviewed with the code.
