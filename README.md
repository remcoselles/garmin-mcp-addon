# Garmin MCP add-on

Home Assistant-add-on die [Taxuspt/garmin_mcp](https://github.com/Taxuspt/garmin_mcp) draait
(MIT-licentie).

**De server heeft zelf geen inlog.** Laat de poort in Home Assistant leeg en geef alleen toegang
via een Cloudflare-tunnel met Zero Trust ervoor.

## Installeren

1. Voeg in de add-on-winkel deze repository toe (menu rechtsboven, Repositories).
2. Installeer en start **Garmin MCP**.
3. Klik op **Webinterface openen**, log in bij Garmin en vul de code in als Garmin daarom vraagt.
   Bovenaan hoort dan `Verbonden met Garmin.` te staan.
4. Laat de tunnel wijzen naar `http://<hostnaam>:8000`. De hostnaam staat op de pagina van de add-on.

Je wachtwoord wordt niet opgeslagen. De inlogtokens staan in de datamap van de add-on en blijven
bewaard bij een update. Is de inlog verlopen, open dan dezelfde pagina en log opnieuw in.

Zet nooit inloggegevens in deze repository.

## Nieuwere versie van garmin_mcp

1. Zet de nieuwe commit in `garmin-mcp/Dockerfile` (`GARMIN_MCP_COMMIT`).
2. Maak in een checkout van die commit de pakketlijst opnieuw:
   `uv export --frozen --no-dev --no-emit-project -o requirements.txt`
3. Verhoog `version` in `garmin-mcp/config.yaml`. Home Assistant biedt de update dan aan.
