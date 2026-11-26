// Initialisation de Swagger UI (fichier externe : compatible CSP « script-src 'self' », sans script inline).
// Swagger UI est servi en local (app/static/swagger, licence Apache-2.0) : aucun CDN.
window.ui = SwaggerUIBundle({
  url: "/openapi.json",
  dom_id: "#swagger-ui",
  deepLinking: true,
  presets: [SwaggerUIBundle.presets.apis],
  layout: "BaseLayout",
});
