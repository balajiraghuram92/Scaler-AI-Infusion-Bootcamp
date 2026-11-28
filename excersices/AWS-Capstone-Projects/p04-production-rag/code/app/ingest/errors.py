"""Ingest errors that retrying cannot fix. PermanentIngestError is a ValueError, so older callers still catch it.

The worker retries every other failure with back-off (the site's behaviour). When fail_fast_permanent is on,
a PermanentIngestError goes straight to the dead-letter state (DESIGN section 12, item 17: a learner decision).
"""


class PermanentIngestError(ValueError):
    pass
