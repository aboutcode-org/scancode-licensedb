#! /bin/bash
# Halt script on error
set -e

# Clear the repository
make clean

# Create a virtualenv and clone scancode
make conf

# Get the latest commit
cd scancode-toolkit
COMMIT_LATEST="$(git log -1 --format=format:'%h' --abbrev-commit)"
cd ../

# Check if scancode develop has new license-data commits
# if yes, update latest commit and continue
# if no, clean up and exit without rebuilding
set +e
venv/bin/python ./etc/scripts/check_commit.py --commit "$COMMIT_LATEST" --scancode-dir ./scancode-toolkit --skip-unchanged
CHECK_STATUS=$?
set -e

if [ "$CHECK_STATUS" -eq 2 ]; then
    rm -rf scancode-toolkit/
    exit 0
fi

if [ "$CHECK_STATUS" -ne 0 ]; then
    exit "$CHECK_STATUS"
fi

# build docs
make licensedb

# delete cloned scancode as only the doc updates should be commited
rm -rf scancode-toolkit/
