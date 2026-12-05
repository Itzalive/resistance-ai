# Helpers for case scaffolds. A case's scaffold.sh runs with the run's empty
# working directory as its cwd; it sources this file and builds the fixture there.
#   source "$(dirname "$0")/../_lib/fixture.sh"
#   use_fixture notes-service
#   git_init
EVALS="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="$(cd "$EVALS/.." && pwd)"
set -e
export EVALS REPO

# Copy evals/fixtures/<name> into the working directory.
use_fixture() { cp -R "$EVALS/fixtures/$1/." .; }

# Copy a directory from the repository (for example tests/fixtures/...) into the working directory.
use_repo_dir() { cp -R "$REPO/$1/." .; }

# Copy one file from evals/fixtures/<path> to a path in the working directory.
put() { mkdir -p "$(dirname "$2")"; cp "$EVALS/fixtures/$1" "$2"; }

git_init() {
  git init -q -b main
  git config user.name "Sam Owner"
  git config user.email "sam@example.com"
  git config commit.gpgsign false
  git add -A
  git commit -qm "${1:-Initial commit}"
}

commit() { git add -A; git commit -qm "$1"; }
