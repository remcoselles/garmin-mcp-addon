# Garmin MCP add-on

Home Assistant add-on that runs [Taxuspt/garmin_mcp](https://github.com/Taxuspt/garmin_mcp)
(MIT license).

**The server has no authentication of its own.** Leave the port empty in Home Assistant and only
expose it through a Cloudflare tunnel with Zero Trust in front.

## Install

1. In the add-on store, add this repository (top-right menu, Repositories).
2. Install and start **Garmin MCP**.
3. Click **Open Web UI**, sign in to Garmin and enter the code if Garmin asks for one.
   The top of the page should then say `Connected to Garmin.`
4. Point the tunnel at `http://<hostname>:8000`. The hostname is on the add-on's page.

Your password is not stored. The login tokens live in the add-on's data folder and survive
updates. If the login has expired, open the same page and sign in again.

Never put credentials in this repository.

## Updating garmin_mcp

1. Put the new commit in `garmin-mcp/Dockerfile` (`GARMIN_MCP_COMMIT`).
2. In a checkout of that commit, regenerate the package list:
   `uv export --frozen --no-dev --no-emit-project -o requirements.txt`
3. Raise `version` in `garmin-mcp/config.yaml`. Home Assistant then offers the update.
