"""
Install a validated documentation site in one directory move.

The caller builds and checks a fresh staging directory. This module replaces the live site
with that directory in one move, so a failed build or check leaves the previous site in place.
The previous directory is moved aside rather than deleted, so a failed promotion can put it
back. Cancellation is handled like an error because an interrupt can arrive after the
move-aside and before the staged tree lands. The handler decides what happened from the
filesystem, not from a flag, and restores the previous tree. When the restore itself fails,
the error names the retained backup.

``tools.build_docs`` installs one site this way. ``docs/poly.py`` assembles the versioned site
from its per-ref builds and installs it through the same contract.

Once the new site is in place, removing the previous copy is best effort. A failure leaves
that copy behind and reports its path on stderr, because the promotion already succeeded.
"""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path


def install(staging: Path, destination: Path) -> None:
    """Replace ``destination`` with ``staging``, restoring the previous site on failure.

    Args:
        staging: Validated site to install. It must sit on the same filesystem as the
            destination, because the final step is a directory rename.
        destination: Directory the site is installed into.
    """
    if not destination.exists():
        staging.rename(destination)
        return
    backup = Path(tempfile.mkdtemp(dir=destination.parent, prefix=f".{destination.name}.previous-"))
    backup.rmdir()
    try:
        destination.rename(backup)
        staging.rename(destination)
    except BaseException as error:
        if not backup.exists():
            # The move-aside never happened, so the destination is untouched.
            raise
        if destination.exists() and not staging.exists():
            # The staged tree is installed; the retained copy has served its purpose.
            shutil.rmtree(backup, ignore_errors=True)
            raise
        try:
            backup.rename(destination)
        except BaseException as restore_error:
            if not backup.exists():
                # The restore moved the backup into place, so the previous site is back.
                # The exception raised by the restore is the one that propagates.
                raise
            raise RuntimeError(
                f"could not install {destination}: {error!r}. The previous site is at {backup}, "
                f"and restoring it to {destination} failed: {restore_error!r}."
            ) from error
        raise
    try:
        shutil.rmtree(backup)
    except OSError as error:
        print(
            f"could not remove the previous site at {backup}: {error!r}. The new site is installed.",
            file=sys.stderr,
        )
