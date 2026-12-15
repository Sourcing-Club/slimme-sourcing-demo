# SearXNG met onze instellingen erin, voor Azure Container Apps (daar kun je geen los bestand koppelen).
# Docker Compose bouwt hetzelfde image (docker-compose.yml), zodat lokaal en Azure gelijk zijn.
# Geen geheimen in het image: SEARXNG_SECRET komt pas bij het starten uit de omgeving.
FROM searxng/searxng:2026.10.27-b5ed73fcb
COPY settings.yml /etc/searxng/settings.yml
