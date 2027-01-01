"""VPX Migration Wizard version.

Ltek's scheme: ``YYYY.MM.DD.BUILD`` (the UTC date the build is made, and a running build number that
never resets; build 17 followed ``1.0.7-ltek.16``).  ``UPSTREAM`` is the sharkusk/vpx109-migrator
release this build is based on.  Kept here, not in ``migrate_vpx109.py``, so upstream merges stay clean.
"""

VERSION = "2027.01.01.109"
UPSTREAM = "1.0.7"
