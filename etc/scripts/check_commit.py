# -*- coding: utf-8 -*-
#
# Copyright (c) nexB Inc. and others. All rights reserved.
# ScanCode is a trademark of nexB Inc.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://github.com/aboutcode-org/scancode-toolit for support or download.
# See https://aboutcode.org for more information about nexB OSS projects.
#

import click
import json
import os
import subprocess
import sys


def load_json(path):
    with open(path, 'r') as file_handler:
        data = json.load(file_handler)
    return data


def write_json(data, path):
    with open(path, 'w') as file_handler:
        json.dump(data, file_handler, indent=2)


class NoNewCommitException(Exception):
    pass


NO_CHANGES_EXIT_CODE = 2
LICENSE_DATA_PATH = "src/licensedcode/data/"


def has_license_changes(scancode_dir, commit_old, commit_new):
    """
    Return True if license data changed between ``commit_old`` and ``commit_new``
    in ``scancode_dir``, or if ``commit_old`` is not present in the clone.
    """
    exists = subprocess.run(
        ["git", "-C", scancode_dir, "cat-file", "-e", f"{commit_old}^{{commit}}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if exists.returncode != 0:
        return True

    diff = subprocess.run(
        [
            "git",
            "-C",
            scancode_dir,
            "diff",
            "--quiet",
            f"{commit_old}..{commit_new}",
            "--",
            LICENSE_DATA_PATH,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return diff.returncode != 0


@click.command()
@click.option('--commit',
              type=click.STRING,
              default=None,
              metavar='FILE',
              )
@click.option('--scancode-dir',
              type=click.Path(exists=True, file_okay=False),
              default=None,
              help='Path to the scancode-toolkit git checkout to check for license changes.',
              )
@click.option('--skip-unchanged',
              is_flag=True,
              default=False,
              help=f'Exit with code {NO_CHANGES_EXIT_CODE} instead of failing when no license update is needed.',
              )
def cli(commit, scancode_dir, skip_unchanged):
    """
    Check if the commit `commit` at which the licensedb was last generated
    has new license-data commits.

    - If there are new license-data commits, write the commit hash to last_commit.json
    - If there are no changes, fail loudly or exit with code 2 when --skip-unchanged is set.
    """
    path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "last_commit.json"
    )

    data_commit_old = load_json(path=path)
    commit_old = data_commit_old["commit_hash"]

    msg = (
        f"There are no new commits in scancode-toolkit develop after {commit_old}."
        "Aborting LicenseDB update."
    )

    if commit == commit_old:
        if skip_unchanged:
            click.secho(msg)
            sys.exit(NO_CHANGES_EXIT_CODE)
        raise NoNewCommitException(msg)

    if scancode_dir and not has_license_changes(scancode_dir, commit_old, commit):
        click.secho(
            f" -> No license data changes in scancode-toolkit develop since {commit_old}. Skipping LicenseDB update."
        )
        if skip_unchanged:
            sys.exit(NO_CHANGES_EXIT_CODE)
        raise NoNewCommitException(msg)

    click.secho(
        f" -> There are new license changes in scancode-toolkit develop, updating last commit to {commit}.")
    data_commit_old["commit_hash"] = commit
    write_json(data=data_commit_old, path=path)


if __name__ == '__main__':
    cli()
