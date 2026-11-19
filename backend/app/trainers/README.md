# trainers

A trainer's public profile: who curates a learning path. It has no account and no email (ADR 0005).
Item 10 (`trainers`) owns this folder and extends it (bio, role, expertise, router); item 4 (`roadmaps`)
added only the model and seed it needs.

- Table `trainers`: `slug` (unique, lower-case words), `name_ar`, `name_en`, `portrait` (`p01`..`p12`),
  `photo` (media key or https URL, turned into a URL only through `media_url`), `created_at`.
- Seed: `layla-haddad` (p01) and `sara-mansour` (p02), upserted on `slug`.
