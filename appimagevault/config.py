"""Web addresses the store uses. An empty one turns its feature off."""

# The project's GitHub page. The Contribute buttons say "Coming soon" while this is empty.
PROJECT_URL = "https://github.com/metalmike17/appimage-vault"

# The published app list, built by .github/workflows/update-app-list.yml.
# When empty, "Refresh app list" scans GitHub with the user's own `gh` login, which can take hours.
CATALOG_URL = PROJECT_URL + "/releases/download/app-list/catalog.json.gz"

# Page for new issues. The "Report this listing" button is hidden while this is empty.
REPORT_URL = PROJECT_URL + "/issues/new"

# Where people can leave a tip. The Support section in Settings is hidden while this is empty.
SUPPORT_URL = "https://metalmike17.github.io/appimage-vault/#support"
