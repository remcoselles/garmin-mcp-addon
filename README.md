# Garmin MCP add-on

Home Assistant-add-on die [Taxuspt/garmin_mcp](https://github.com/Taxuspt/garmin_mcp) draait
(MIT-licentie).

**De server heeft zelf geen inlog.** Laat de poort in Home Assistant leeg en geef alleen toegang
via een Cloudflare-tunnel met Zero Trust ervoor.

## Installeren

1. Voeg in de add-on-winkel deze repository toe (menu rechtsboven, Repositories).
2. Installeer **Garmin MCP** en vul bij Configuratie je Garmin-inlog in.
3. Start de add-on. In het logboek hoort `Garmin Connect client initialized successfully.` te staan.
4. Laat de tunnel wijzen naar `http://<hostnaam>:8000`. De hostnaam staat op de pagina van de add-on.

De inlogtokens staan in de datamap van de add-on en blijven bewaard bij een update. Zijn ze
verlopen, dan logt een herstart opnieuw in. Een Garmin-account met verificatie in twee stappen
werkt niet: de add-on kan niet om de code vragen.

Zet nooit inloggegevens in deze repository.

## Nieuwere versie van garmin_mcp

1. Zet de nieuwe commit in `garmin-mcp/Dockerfile` (`GARMIN_MCP_COMMIT`).
2. Maak in een checkout van die commit de pakketlijst opnieuw:
   `uv export --frozen --no-dev --no-emit-project -o requirements.txt`
3. Verhoog `version` in `garmin-mcp/config.yaml`. Home Assistant biedt de update dan aan.
