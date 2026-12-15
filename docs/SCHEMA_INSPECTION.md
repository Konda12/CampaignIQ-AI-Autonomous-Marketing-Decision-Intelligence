# Official SQLite schema inspection

The pull-request CI downloads the public December 2026 challenge dataset and prints the actual SQLite table names, columns, row counts, and declared foreign keys before running tests. This keeps schema discovery reproducible and avoids guessing source joins. The challenge databases are downloaded only in the CI workspace and are not committed to this repository.
