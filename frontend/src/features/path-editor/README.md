# path-editor (frontend)

The owner's Path editor (O03), roadmap item 15. Backend in `backend/app/path_editor/`; the path list, picker and guard come from `features/owner-panel/`.

## Page frame (feature `editor-shell`)
- Route `/owner/editor` (`routes.tsx`, lazy `PathEditorPage`) inside `OwnerPanelPage` (owner `PanelLayout`, active `editor`, back to `/owner`). A visitor or student sees the shell's panel guard; an owner of no path sees "You do not own a path yet".
- Address state: `?path=<slug>` (owned paths; the picker shows only with two or more) and `?tab=content|links` (default content, replace-style navigation). `?topic=<slug>` is the selected topic (topic map; an unknown slug falls back to the first); `?level` is reserved for the level feature.
- Data: `GET /api/owner/paths/{slug}/editor` through `usePathEditor` (key `["path-editor", slug]`; later features invalidate it after each write); `POST .../publish` through `usePublish` (refetches the overview, toast "Changes published, students see them now").
- Header: `ReadinessRing` (`readiness_percent`), `SaveChip` (`role="status"`: "Unpublished changes" or "Published" plus the last publish date from `last_published_on`), `PublishButton` (disabled with a described hint unless the path is `live`), `EditorStats` (the four real counts; the last two turn amber above zero). "Save as draft" is not built (ADR 0008).
- `EditorTabs`: `role="tablist"` with counts (topics, links), arrow keys switch, `TabPanel` shows the topic map or the links editor.
- States: loading, error with retry on both the path list and the overview.
- Strings: namespace `path-editor` (`editor.*`, `header.*`, `save.*`, `stats.*`, `tabs.*`).
- Journey: `frontend/e2e/path-editor.spec.ts`.

## Path links (feature `path-links`)
- Tab `?tab=links` shows `LinksTab`: add (up to 10), edit, move up or down, and remove community links, with a `LinksPreview` of the top of the visitor's map (first button filled in the kind's colour, label in the current language, "Button without text" when empty) and an empty note.
- Each row is a kind select (Discord, Telegram, WhatsApp, GitHub, YouTube, any link), a label in Arabic and in English (1 to 80 characters each) and an https url (`dir="ltr"`). `linkRules.ts` mirrors the server's rules (https only, no user-info or IP host, 2048 characters, the host must belong to the kind) and is the only place that decides a row is valid.
- Autosave: `useAutosave` (state machine in `autosave.ts`) sends the whole list through `useSaveLinks` (`PUT /api/owner/paths/{slug}/links`) 800 ms after the last change, only when every row is valid, one request at a time; a change still waiting is sent when the tab unmounts. `SaveStatus` is a `role="status"` live region ("Saving...", "Saved", "Could not save, try again", "Not saved yet: fix the marked fields first"). A saved list refreshes the overview so the header chip and counts stay true.
- Errors: a field shows its client error once touched; server `fields` (`links.2.url`) are mapped back to the row and cleared when that row is edited.
- Journey: `frontend/e2e/path-links.spec.ts` (Sara's path, links restored at the end).

## Topic map (feature `topic-map`)
- Tab `content` shows `TopicMapTab`: `EditorMap` (desktop; nodes at their stored places through the visitor map's pure `positionsOf` and `edgePath`, mirrored by reading direction, with a key) or `EditorNodeList` (under 860 px). A node button is named "<title>, <n> of 3 levels" (a fork or milestone by its kind); `Stripes` show the levels written. `?topic=` holds the selection.
- `AddNodeModal` (+ Topic, + Fork, + Milestone): title in both languages and "Comes after" (a fork or milestone only after a topic; "None (first topic)" only for the first node of an empty path); the new node becomes the selection.
- `TopicHeader` (keyed by topic): the title pair autosaves through `useAutosave` when both are 1 to 120 characters; `Comes after` lists every node except itself and what comes after it (`topicRules.ts`, mirrors `topics_service`), "None" only for a topic while no other is first; `DeleteTopicButton` confirms in a `Modal`.
- Writes (`useTopicWrites`: `POST/PATCH/DELETE /api/owner/paths/{slug}/topics...`) invalidate the overview, so header stats and tab counts refresh. Refusals (`topic_has_followers`, `topic_has_progress`, `topic_has_contributions`, `step_full`, `would_cycle`, ...) show as clear text (`topicErrors.ts`, strings `topic.errors.*`) in a `role="alert"`.
- Strings: `map.*`, `topic.*`. Journey: `frontend/e2e/topic-map.spec.ts` (adds, renames, moves and deletes its own topic on Sara's path; afterEach removes it).

## Level editor (feature `level-editor`)
- Under the selected topic (a topic only, not a fork or milestone) `LevelEditor` shows `LevelTabs` (`role="tablist"`, `?level=1|2|3`, stripes, depth name, state chip from the API: Not available, Complete, Needs details; arrow keys follow the reading direction), `OfferSwitch` (`role="switch"`) and `LevelForm`. Data: `GET .../topics/{topic}/editor` through `useTopicEditor` (key `["topic-editor", slug, topic]`); writes refresh it and the overview.
- Switching a level on opens the form without writing; the first valid save (summary in both languages 1 to 300, hours 1 to 500) creates it (`PUT .../levels/{depth}`). Switching on depth d while d-1 is off is refused at once with the order message. Switching an offered level off opens `TurnOffLevel`, which names how many resources go; the server's 409 (`level_order`, `level_has_progress`, `level_has_contributions`) shows as clear text in the dialog (`levelErrors.ts`, strings `level.errors.*`).
- `LevelForm` autosaves the whole level (summary, hours, checklist of up to 10 bilingual lines) through `useAutosave` only while valid; `SaveStatus` is the live region. `levelRules.ts` mirrors the server's limits (Vitest `levelRules.test.ts`).
- Resources of a level: see "Resource editor" below; the turn-off confirm counts them.
- Strings: `level.*`. Journey: `frontend/e2e/level-editor.spec.ts` (Sara writes levels on a topic she creates, removed in afterEach; Layla reads seeded levels in Arabic at 390 px).

## Resource editor (feature `resource-editor`)
- Under an offered (saved) level `ResourceList` shows the level's `ResourceEditorCard`s and "+ Add resource", which appends a new open card (its Arabic title takes focus, a "Not saved" chip shows) up to 20. The row is a button with `aria-expanded` (kind icon, title, duration, `DetailRing` "n/5"); opened, it shows `ResourceForm` and `ResourcePreview`. The draft lives in the card, so the row and the ring follow what is typed.
- `ResourceForm`: kind (video, article, book, project), title and duration in both languages, main link (not for a project, which sends none), about, `ResourceLinksEditor` (up to 5 labelled links), steps as one textarea per language (one step per line, `stepLines.ts` strips a leading `1.` or `1)`; both languages need the same count, at most 10 of 200 characters), done-when and notes. Optional texts are both languages or neither.
- Explicit save: "Save resource" sends nothing while any field is invalid (errors then show on every field). Create is `POST .../levels/{depth}/resources`, edit `PUT .../resources/{id}`, delete (confirm dialog) `DELETE`. `SaveStatus` is the live region. The server's field errors (`invalid_url`, `url_not_allowed`, `both_languages`) show on their field (`resourceRules.serverErrorsOf`) until it is edited.
- Language: a select "Language of the material" (Arabic default, English) above the title, hidden for a project (always Arabic). It is sent as `language`; an English resource shows the "English only" badge in the preview and on the public pages and is listed on `/missing-arabic`. Strings `resource.language.*`.
- User URLs: the form accepts only `https` (`resourceRules.ts`, the server stays the judge); `ResourcePreview` is the visitor's own `ResourceCard` (`roadmap-map`) fed from the draft, so links go through `safeHttpsUrl` and open with `rel="noopener noreferrer"`. All text is rendered as text.
- Pure logic with Vitest: `stepLines.ts`, `detailCount.ts` (same rule as the server's `resource_detail_count`; a complete resource has 4 of 5).
- Additive changes outside the feature: `roadmap-map/ResourceCard` exports `KindIcon` and takes `defaultOpen`.
- Strings: `resource.*`. Journey: `frontend/e2e/resource-editor.spec.ts` (Sara writes resources on a topic she creates, removed in afterEach, in both languages; Layla reads seeded cards at 390 px).

## Depth maps (feature depth-maps)
- `TopicHeader`: "Appears from" select (Essentials, Practitioner, Mastery) for a topic only (`PATCH ... from_depth`).
- `MapDepthSwitch` (radio group "Map shown at": Base layout or a depth, desktop map only) drives `EditorMap`: at a depth the map shows `depthPlacement.placedAt` (hidden topics dropped, that depth's places). A topic is moved by dragging or by the arrow keys when focused (`PUT .../positions/{depth}`); while the map is a computed layout the other topics are written too so the depth becomes a complete layout. `DepthPlacementBar` offers "Reset ... to base position" (`DELETE`) when the selected topic has its own place there.
- Strings: `topic.appearsFrom*`, `depthMap.*`. Journey: `frontend/e2e/depth-maps.spec.ts` (makes its own live path as the admin, sets it back to draft afterwards).
