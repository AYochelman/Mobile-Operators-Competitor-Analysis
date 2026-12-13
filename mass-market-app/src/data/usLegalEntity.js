// Operator identity of usplancompare.com (the US site), stamped into
// us-site/public/{privacy,terms}.html at build time by scripts/stamp-us-legal.mjs
// (run from vite.us.config.js). Separate from legalEntity.js: the US site is
// operated by its own company, not by MOCA.
//
// null = not known yet. Null fields are omitted, never shown as placeholders:
// until legalName is set the pages name only the brand.
//   legalName    registered company name, e.g. "Example Media LLC"
//   entityType   e.g. "limited liability company"
//   state        state (or country) of formation, e.g. "Delaware"
//   address      mailing address for legal notices
export const US_LEGAL_ENTITY = {
  brand: 'US Plan Compare',
  legalName: null,
  entityType: null,
  state: null,
  address: null,
  email: 'privacy@usplancompare.com',
}
