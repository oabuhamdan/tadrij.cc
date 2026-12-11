# Tadrij

A learning platform built around illustrated roadmaps: visitors browse, learners follow a path at a chosen depth, trainers curate paths, staff oversee the platform. Used in Arabic and English.

**Tadrij** ("تدريج"):
The product's name as users see it. The design calls the name and colours proposals, so treat the brand string as one configurable value.
_Avoid_: Roadmap (the product), Path (as the product name)

## Language

### Learning content

**Path** (roadmap):
One subject's map of topics, curated by an owner, with a status (live, coming soon) and a review date. Shown as a card on the Roadmaps screen and as a map.
_Avoid_: course (a different thing), track

**Field**:
A subject area (Software development, Mechanical engineering) that groups paths and trainers, with a name in both languages. Admin-managed data, not a fixed list; a path and a trainer each belong to exactly one. The catalogue and the trainers page filter by it.
_Avoid_: category, specialty, track

**Topic** (node, stop):
One stop on a path's map. Has a position, "comes after" links to earlier topics, and up to three levels. The Roadmaps screen counts a path's topics as its "stops on the way".
_Avoid_: lesson, module, station

**Step**:
A place along a path's route. Topics on the same step are alternatives a learner chooses between after a fork ("React or Node.js"); a step with one topic is walked by everyone.
_Avoid_: stage, phase

**Topic page** (the app says "step" to learners):
The page of one topic at `/roadmaps/<path>/<topic>`: every level's details, resources and community contributions. The topic side panel on the path page is only its short summary with an "Open step" action. In code and docs always "topic page", never "step page", because **Step** above already means a place along the route.
_Avoid_: step page, lesson page

**Fork** and **Milestone**:
Special stops on a path's map that are not learnable topics. A fork is where the route splits into alternatives (after Git: front end or back end); a milestone marks the end of a stage. Stored as `topics` rows of that kind, on the step they close at `step_position` 20, and never counted as stops.
_Avoid_: branch node, checkpoint

**Comes after**:
The links that order topics on the map: a topic comes after the topics it lists, and leads to those that list it. Drawn as the trail between nodes; unlocking (later items) follows it.

**Map position**:
Where a node is drawn: distance from the reading start edge and from the top, so one layout mirrors in Arabic and English.

**Appears from** (`from_depth`):
The shallowest depth at which a topic is part of a path's map, 1 (Essentials) by default. At a shallower depth the topic is not drawn, is not counted in the percent and does not block unlocking the next one; the trail connects its predecessors to its successors. Completed work on it is kept if it later hides. An owner sets it per topic, and may also give a topic its own map position at one depth.
_Avoid_: hidden topic, locked topic

**Time per depth**:
The path owner's estimate of the total hours to walk the whole path at a depth (Essentials, Practitioner, Mastery), never smaller at a deeper depth. Shown on the path card.
_Avoid_: duration, length

**Level** and **Depth**:
A topic's levels are Essentials, Practitioner, Mastery, each with a summary, a time estimate, a checklist and resources. A **depth** names the level a learner aims at. A level can be unavailable yet.
_Avoid_: difficulty, tier

**Target depth**:
The depth a learner chose for a path. It changes the progress percentage, the "Continue" suggestion and time estimates, never the levels already completed.
_Avoid_: goal, plan

**Progress**:
The share of levels up to the target depth that a learner has completed, computed by the server. Rings on nodes show completed levels and do not change with the target.
_Avoid_: score

**Unlocking**:
Completing a level (button, or a video at 90% watched plus its checklist done) fills the node, lights the way to the next topic and unlocks it. Undo is available for 8 seconds.
_Avoid_: passing, grading

**Level completion**:
The stored fact that a learner finished one level of a topic. Never derived from the target depth.
_Avoid_: pass, grade

**Branch**:
The alternative a learner chose at a fork. Only the chosen branch counts toward progress; changing it deletes nothing.

**Starter path**:
One of the ready-made launch paths (Data Engineering, SEO Mastery) imported from `backend/app/starter_paths/` with `python -m app.starter_paths`. Owned by the editorial team profile, built only from free videos and articles that exist online. Re-running the import resets them to the shipped content.

**Resource**:
A link, video or article attached to a topic level by the owner or by an accepted contribution.

**Course**:
A trainer-made set of lessons. A course feeds topics of one or more paths ("part of"). Needs admin approval before it is public.
_Avoid_: path

**Lesson**:
One video of a course, in a fixed order, with a duration. Every lesson plays for everyone, signed in or not.
_Avoid_: episode, chapter, module

**Tracking a course**:
A student's saved choice to follow a course. It stores which lessons they finished and the instant the last one was finished. Without it, watching still works but nothing is saved.
_Avoid_: enrolment, subscription, purchase

### People and panels

**Visitor**:
Someone without an account. May open every public page, watch videos and read resources.

**Student** (learner):
A signed-in person. Saves progress, sets a target depth, joins live sessions, contributes.

**Trainer**:
A public profile of someone who teaches on Tadrij: a name in both languages and a photo or illustrated portrait. Shown on cards, courses and the trainers page; it is not an account.
An account with the trainer role may be linked to one profile (`trainers.user_id`), set by accepting a trainer invitation.
_Avoid_: teacher, instructor, user

**Path owner**:
A trainer who owns a path (and may have a backup owner, named by an admin; the backup is informational in v1). Edits only their path, reviews its contributions, schedules its live sessions. Keeps the student panel.
_Avoid_: admin, author

**Publish** (path editor):
The owner's "these changes are ready" action. Edits are live as they are saved (ADR 0008); publishing stamps the path's last-published instant and its review date, and clears the "unpublished changes" chip.
_Avoid_: save as draft, deploy

**Admin**:
Platform staff. Sees everything: users and roles, paths and owners, courses to approve, reported contributions.

**Trainer invitation**:
An admin's emailed, single-use offer (14 days, one email, optionally one trainer profile) to become a trainer. Accepting it grants the trainer role and links the profile to the account that accepted.
_Avoid_: invite code, referral

**Account**:
What a person creates on the sign-up tab: a display name, an email and a password. Every account is a student; roles add more.
_Avoid_: user (in code), profile, member

**Role**:
A stored grant on an account that opens more than the student panel: trainer (may own or back up a path, may be invited) or admin (platform staff). Path owner is not a stored role: an account is a path owner while it owns or backs up a path.
_Avoid_: permission, group

**Email confirmation**:
Proof that an account's address is read by its owner: a signed link, valid three days, sent after sign-up (and on request from the notice). An unconfirmed account keeps full access; the notice stays until it is confirmed. Resetting a password or signing in with Google also confirms the address.
_Avoid_: activation, verification code

**Password reset**:
A signed link, valid one hour and dead once the password changes, sent to the account's address on request. Using it ends every session of the account. The request answers the same whether or not the address has an account.

**Sign-in identity**:
A Google account linked to a Tadrij account (provider and subject). A person who signs in with Google for the first time gets an account with an unusable password. If the same address already has an unconfirmed account, that account loses its password and sessions before the link is made.

**Session**:
One signed-in browser of an account, created by signing up or signing in and ended by signing out or expiry. The viewer is resolved from it.
_Avoid_: login, token (in prose)

**Panel**:
The side-menu area a role works in: student (S), path owner (O), admin (A).

**Viewer**:
Whoever is looking at a page right now: a visitor, or a signed-in person with a display name and the panels they have. The shell (navbar, avatar menu, phone menu, side menu) is drawn from the viewer.
_Avoid_: current user, me (in code)

**Onboarding**:
The three questions a new account answers right after sign-up (goal, experience, depth), ending on a suggested path. The answers are saved when the suggestion is reached; skipping answers the depth as Essentials. Items later read the saved goal and experience; nothing asks again.
_Avoid_: wizard, welcome tour

**Suggested path**:
The live path onboarding proposes: the path the visitor carried in from a try-out, else the path of the chosen goal, else the first live path. It also becomes the learner's target depth for that path.
_Avoid_: recommendation (in code)

### Community

**Contribution**:
A resource a signed-in learner suggests for a topic level. States: in review, accepted, changes requested, duplicate, snoozed, declined (with a reason). Accepted contributions show under "From the community" with the author's name. An admin may hide a reported one.
_Avoid_: submission, suggestion (in code)

**Report**:
One signed-in learner's note, with a reason, that an accepted contribution should not be public. Open until an admin hides the contribution (`hidden`) or keeps it (`kept`); both can be undone. The reporter is never shown to anyone.
_Avoid_: flag, complaint

**Hidden contribution**:
A contribution an admin took out of every public and owner view (`hidden_at`). It keeps its review status; an admin can restore it.
_Avoid_: deleted, removed

**Useful vote**:
A signed-in person's mark that an accepted contribution helped; one per person, never on your own.

**Reviewer note**:
The path owner's text shown with a decision on a contribution (thanks, or why changes or a refusal).

**Snooze**:
The path owner's postponement of a contribution for a week; it returns to the owner's queue by itself and the author still sees "in review".

**Trusted contributor**:
An author with at least 2 accepted contributions and at least 75% accepted of those decided; shown to the owner while reviewing.

**Community link**:
A link the path owner adds to the path (Discord, Telegram, WhatsApp, GitHub, YouTube or any URL); the only place follow-up with students happens. Shown at the top of that path's map.

**Student of a path**:
An account with a saved target depth on the path or at least one completed level on one of its topics. The owner sees such students' display name, join month and progress on their path, never their email (ADR 0009).
_Avoid_: member, learner (when the count is meant)

**Stalled student**:
A student of a path who finished at least one level, whose last completion was 10 or more calendar days ago (Amman) and whose progress is under 100%. Shown to the owner as "may stop soon".
_Avoid_: dropout, churned

**Path health**:
Per stop, the share of the students who started it that finished each level. A level needs an update when at least 3 students reached it and under half continue. Bands: 70% and over good, 50 to 69 watch, under 50 needs action.

### Support

**Contact message**:
What a person writes on Contact Us: their name, a reply address, a subject (a question about a path or course, becoming a trainer, a technical problem, a suggestion) and the text. It is emailed to the team's inbox and replied to by email; Tadrij keeps no inbox of these.
_Avoid_: ticket, inquiry, submission

### Live

**Live session**:
A scheduled live training on a topic and level, with a trainer, a date and later a recording. Appears on Live Training, Our Calendar and the student's live sessions.

**Countdown**:
Over 24 h: date and "in N days"; under 24 h: hours and minutes; under 10 minutes: "Starting soon" and Join is primary; live: "Live now"; ended: recording.

**Live registration**:
A student's saved place in a live session. A "missed recording" is a registration whose session has ended and has a recording.

**Weekly goal**:
The hours per week a student aims to learn: 2, 4 or 6 (6 until chosen). Learned time is derived, not tracked: the hours of levels completed plus the durations of lessons finished in the Saturday-to-Friday week (Amman).

### Media

**Media**:
Any image or video shown in the product. Never stored by Tadrij: a media key or `https` URL pointing at a third-party host (CDN or video provider).
_Avoid_: upload, asset (in code)

### Time

**App clock**:
The single source of "now", owned by the backend and served to the frontend; it can be frozen (`APP_NOW`) for tests. Times display in the viewer's time zone, Amman by default.
_Avoid_: system clock, Date.now

### Visibility

**Public page**:
A page a visitor, a search engine or a link preview can open without an account: home, roadmaps and a path (with a topic), trainers and a trainer, courses and a course, live and a session, contact, privacy, terms, and a shared progress card. The API composes its HTML with the real content (ADR 0011). Panels and auth pages are not public pages.

**Language prefix**:
`/en` in front of a public address means English; no prefix means Arabic (ADR 0011).
_Avoid_: locale route

**Share preview**:
The image and title a chat app or social site shows for a link to a path, topic, trainer or progress card. Drawn by the API from live data, never fetched from a third party.

**Progress card**:
A public, opt-in page that says "<first name> reached <level> in <path>" (or the percent so far). Created by the learner for one path, shows only the first name, path and level, and is revoked by deleting it; the link then stops working.
_Avoid_: certificate, badge

**Visit**:
One page view measured by Google Analytics 4 after the visitor accepted the consent banner; we hold no visit data ourselves (ADR 0013).
_Avoid_: session, user, hit (in prose)

**Consent banner**:
The Arabic and English notice on the public pages where a visitor accepts or declines analytics; analytics stays off until accepted and the choice is remembered in the browser.

**Campaign tag**:
The `utm_source`, `utm_medium` and `utm_campaign` parameters of an incoming link, read by Google Analytics from the address the visitor lands on.

**Missing in Arabic**:
The public list of resources marked English only (each resource has a language), shown so the community can write or record an Arabic version. Only topics of live paths appear.
_Avoid_: translation queue

**Sponsor page**:
`/sponsors`: why backing the platform matters, what a sponsorship pays for, and how to write to the team. It says that everything is free today and that some features may become paid later; it never promises free forever.

**Public section**:
One of the parts of the public site an admin can switch on or off: Roadmaps, Courses, Live sessions, Calendar, Trainers, Contact and Community (the contribute entry points). Roadmaps and the home page can never be hidden. A hidden section is gone for visitors everywhere (menus, home blocks, links, pages, API, sitemap) but its panels keep working and admins can still open its pages (ADR 0015).
_Avoid_: module, feature, tab

**AI path token**:
A secret an admin issues so an AI model can create paths for them through the REST endpoint or the MCP server. Shown once, stored only as a hash, scoped, expiring, revocable, attributed to the issuing admin and valid only while that account is an admin. The "AI path creation" switch in the admin settings must be on for it to work (ADR 0017).
_Avoid_: API key, password

**AI-created path**:
A path made through an AI path token. Always a draft owned by the issuing admin's trainer profile; a human reviews it and publishes it from the admin path screen. Never live on creation.
_Avoid_: generated path, bot path

**AI token scope**:
What an AI path token may do, chosen by the admin at issue: `paths:create` (drafts), `paths:edit` (edit and delete content and path fields), `paths:publish` (set the status) and `paths:all` (reach every path, not only AI-created ones). Reads need any scope. A scope never grants another (ADR 0018).
_Avoid_: permission, role

**Path reach**:
Which paths an AI token may read or change: AI-created paths only, or every path with `paths:all`. A path outside it answers as if it did not exist (ADR 0018).
