# 2026-07-25 website update

Baseline: `e2d220de10faa29c2fa70a113160dfc4778efde0`

## Package layout

- `webroot/`: copy its contents into the website root. Do not copy the `webroot` directory itself as a child directory.
- `database_migrations/`: database administrator files only. Never publish this directory under the website root.
- `SERVER_DELETE_LIST.txt`: obsolete public files to remove after the new version is working.

## Deployment order

1. Back up the production website files and MySQL database.
2. Check the production database and run only the required scripts from `database_migrations/`.
3. Preserve the server-specific `php/config/database.local.php` and environment variables.
4. Copy PHP configuration data and PHP endpoints from `webroot/`.
5. Copy CSS, JavaScript, data, and image files.
6. Copy HTML files last so their cache-version references point to files already online.
7. Verify the site, then remove the paths listed in `SERVER_DELETE_LIST.txt`.

## Required checks

- `php/EnduranceEval.php?action=health` returns `{"success":true}`.
- Forward evaluation returns curve source `uavprop_db`.
- Reverse design returns 12 recommendations.
- Chinese and English navigation work on desktop and mobile widths.
- AI parsing and selection feedback endpoints work.

The runtime no longer reads the UAVProp CSV. If the MySQL curve tables are missing, empty, or unavailable, the API returns HTTP 503 and the forward page displays an error dialog.

