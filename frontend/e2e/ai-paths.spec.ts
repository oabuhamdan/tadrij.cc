/**
 * Journey of the admin page "AI path creation" (roadmap item 28, feature ai-setting): the switch
 * is off, turns on, survives a reload and turns off again. Runs in the `sections-*` projects
 * (one language after the other) because the switch is shared by the whole site.
 */
import type {
  APIRequestContext,
  Page,
  PlaywrightWorkerArgs,
} from "@playwright/test";
import {
  expect,
  expectNoSeriousA11yViolations,
  inLanguage,
  test,
  type Language,
} from "./fixtures";

// The switch is shared by the whole site, so the journeys must not interleave.
test.describe.configure({ mode: "serial" });

const DEMO_PASSWORD =
  process.env.DEMO_ACCOUNT_PASSWORD ?? "tadrij-demo-password";

const COPY = {
  en: {
    title: "AI path creation · Tadrij",
    heading: "AI path creation",
    toggle: "Allow AI path creation",
    on: "AI path creation is now on",
    off: "AI path creation is now off",
    connect: "Connect a model",
    mcp: "MCP server address",
    rest: "REST address",
    copy: "Copy the MCP server address",
    copied: "Copied",
    navItem: "AI path creation",
  },
  ar: {
    title: "إنشاء المسارات بالذكاء الاصطناعي · تدريج",
    heading: "إنشاء المسارات بالذكاء الاصطناعي",
    toggle: "السماح بإنشاء المسارات بالذكاء الاصطناعي",
    on: "أصبح إنشاء المسارات بالذكاء الاصطناعي يعمل",
    off: "أصبح إنشاء المسارات بالذكاء الاصطناعي متوقفاً",
    connect: "اربط نموذجاً",
    mcp: "عنوان خادم MCP",
    rest: "عنوان REST",
    copy: "انسخ عنوان خادم MCP",
    copied: "تم النسخ",
    navItem: "إنشاء المسارات بالذكاء الاصطناعي",
  },
} satisfies Record<Language, Record<string, string>>;

async function signInAdmin(request: APIRequestContext): Promise<void> {
  const csrf = (await (await request.get("/api/csrf")).json()) as {
    token: string;
  };
  const response = await request.post("/api/auth/sign-in", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { email: "muna@tadrij.example", password: DEMO_PASSWORD },
  });
  expect(response.status()).toBe(200);
}

test("admin turns AI path creation on and off and sees the addresses", async ({
  page,
  lang,
  context,
}) => {
  const copy = COPY[lang];
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await signInAdmin(page.request);
  await page.goto(inLanguage("/admin/ai-paths"));
  await expect(page).toHaveTitle(copy.title);
  await expect(
    page.getByRole("heading", { level: 1, name: copy.heading }),
  ).toBeVisible();
  await expect(
    page.getByRole("complementary").getByRole("link", { name: copy.navItem }),
  ).toHaveAttribute("aria-current", "page");

  const toggle = page.getByRole("switch", { name: copy.toggle });
  await expect(toggle).toHaveAttribute("aria-checked", "false");
  await expectNoSeriousA11yViolations(page);

  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-checked", "true");
  await expect(page.getByText(copy.on)).toBeAttached();

  await page.reload();
  await expect(page.getByRole("switch", { name: copy.toggle })).toHaveAttribute(
    "aria-checked",
    "true",
  );

  await expect(
    page.getByRole("heading", { level: 2, name: copy.connect }),
  ).toBeVisible();
  await expect(page.getByRole("textbox", { name: copy.mcp })).toHaveValue(
    /\/api\/mcp$/,
  );
  await expect(page.getByRole("textbox", { name: copy.mcp })).toHaveAttribute(
    "dir",
    "ltr",
  );
  await expect(page.getByRole("textbox", { name: copy.rest })).toHaveValue(
    /\/api\/ai$/,
  );
  await page.getByRole("button", { name: copy.copy }).click();
  await expect(page.getByText(copy.copied)).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await page.getByRole("switch", { name: copy.toggle }).click();
  await expect(page.getByRole("switch", { name: copy.toggle })).toHaveAttribute(
    "aria-checked",
    "false",
  );
  await expect(page.getByText(copy.off)).toBeAttached();
});

test("the page fits a phone with no sideways scroll", async ({ page }) => {
  await signInAdmin(page.request);
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(inLanguage("/admin/ai-paths"));
  await expect(page.getByRole("switch")).toBeVisible();
  expect(
    await page.evaluate(
      () =>
        document.documentElement.scrollWidth <=
        document.documentElement.clientWidth,
    ),
  ).toBe(true);
});

const TOKEN_COPY = {
  en: {
    toggle: "Allow AI path creation",
    newToken: "New token",
    label: "Label",
    submit: "Create token",
    secretTitle: "Copy your token now",
    secret: "Token",
    copy: "Copy",
    done: "I have copied it",
    copied: "Token copied",
    empty: "No tokens yet",
    revoke: "Revoke the token e2e token",
    confirm: "Revoke token",
    revoked: "Revoked",
    revokedToast: "Token e2e token revoked",
    offHint: "Turn on AI path creation above to issue tokens.",
    labelRequired: "Give the token a label.",
  },
  ar: {
    toggle: "السماح بإنشاء المسارات بالذكاء الاصطناعي",
    newToken: "رمز جديد",
    label: "التسمية",
    submit: "إنشاء الرمز",
    secretTitle: "انسخ رمزك الآن",
    secret: "الرمز",
    copy: "نسخ",
    done: "نسخته",
    copied: "تم نسخ الرمز",
    empty: "لا رموز بعد",
    revoke: "إلغاء الرمز e2e token",
    confirm: "إلغاء الرمز",
    revoked: "ملغى",
    revokedToast: "أُلغي الرمز e2e token",
    offHint: "شغّل إنشاء المسارات بالذكاء الاصطناعي أعلاه لإصدار الرموز.",
    labelRequired: "اكتب تسمية للرمز.",
  },
} satisfies Record<Language, Record<string, string>>;

test("admin issues a token, uses it once, revokes it", async ({
  page,
  lang,
  context,
  playwright,
  baseURL,
}) => {
  const copy = TOKEN_COPY[lang];
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await signInAdmin(page.request);
  await page.goto(inLanguage("/admin/ai-paths"));

  const toggle = page.getByRole("switch", { name: copy.toggle });
  await expect(toggle).toBeVisible();
  if ((await toggle.getAttribute("aria-checked")) === "true")
    await toggle.click();
  await expect(toggle).toHaveAttribute("aria-checked", "false");
  await expect(
    page.getByRole("button", { name: copy.newToken }),
  ).toBeDisabled();
  await expect(page.getByText(copy.offHint)).toBeVisible();
  await toggle.click();
  await expect(page.getByRole("button", { name: copy.newToken })).toBeEnabled();
  await expect(page.getByText(copy.empty)).toBeVisible();

  await page.getByRole("button", { name: copy.newToken }).click();
  await page.getByRole("button", { name: copy.submit }).click();
  await expect(page.getByText(copy.labelRequired)).toBeVisible();
  await page.getByRole("textbox", { name: copy.label }).fill("e2e token");
  await page.getByRole("button", { name: copy.submit }).click();

  const dialog = page.getByRole("dialog", { name: copy.secretTitle });
  await expect(dialog).toBeVisible();
  const field = dialog.getByRole("textbox", { name: copy.secret });
  await expect(field).toHaveAttribute("dir", "ltr");
  await expect(field).toHaveAttribute("readonly", "");
  const secret = await field.inputValue();
  expect(secret.length).toBeGreaterThan(20);
  await dialog.getByRole("button", { name: copy.copy, exact: true }).click();
  await expect(page.getByText(copy.copied)).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
    secret,
  );
  await expectNoSeriousA11yViolations(page);
  await dialog.getByRole("button", { name: copy.done }).click();
  await expect(dialog).toBeHidden();

  await page.reload();
  await expect(page.locator("strong", { hasText: "e2e token" })).toBeVisible();
  await expect(page.locator("body")).not.toContainText(secret);
  await expectNoSeriousA11yViolations(page);

  const model = await playwright.request.newContext({
    baseURL,
    extraHTTPHeaders: { Authorization: `Bearer ${secret}` },
  });
  expect((await model.get("/api/ai/fields")).status()).toBe(200);

  await page.getByRole("button", { name: copy.revoke }).click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: copy.confirm })
    .click();
  await expect(page.getByText(copy.revokedToast)).toBeVisible();
  await expect(page.getByText(copy.revoked, { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: copy.revoke })).toHaveCount(0);
  expect((await model.get("/api/ai/fields")).status()).toBe(401);
  await model.dispose();

  await page.getByRole("switch", { name: copy.toggle }).click();
  await expect(page.getByRole("switch", { name: copy.toggle })).toHaveAttribute(
    "aria-checked",
    "false",
  );
});

const SCOPE_COPY = {
  en: {
    newToken: "New token",
    label: "Label",
    submit: "Create token",
    legend: "What may this model do?",
    create: "Create draft paths",
    edit: "Edit and delete",
    publish: "Publish (set the status)",
    reach: "Reach every path, not only the ones AI created",
    warning: "Edits by a model are live at once.",
    required: "Choose at least one thing the model may do.",
    secretTitle: "Copy your token now",
    done: "I have copied it",
    sentence:
      "This token may: create draft paths, edit and delete paths, publish paths.",
    tags: {
      create: "Create",
      edit: "Edit",
      publish: "Publish",
      all: "All paths",
    },
  },
  ar: {
    newToken: "رمز جديد",
    label: "التسمية",
    submit: "إنشاء الرمز",
    legend: "ماذا يجوز لهذا النموذج أن يفعل؟",
    create: "إنشاء مسارات مسودّة",
    edit: "التعديل والحذف",
    publish: "النشر (ضبط الحالة)",
    reach: "الوصول إلى كل مسار، لا إلى ما أنشأه الذكاء الاصطناعي فقط",
    warning: "تعديلات النموذج تظهر فوراً.",
    required: "اختر شيئاً واحداً على الأقل يجوز للنموذج فعله.",
    secretTitle: "انسخ رمزك الآن",
    done: "نسخته",
    sentence:
      "يجوز لهذا الرمز: إنشاء مسارات مسودّة، تعديل المسارات وحذفها، نشر المسارات.",
    tags: {
      create: "إنشاء",
      edit: "تعديل",
      publish: "نشر",
      all: "كل المسارات",
    },
  },
} satisfies Record<Language, Record<string, unknown>>;

test("admin chooses what a token may do and the list shows it", async ({
  page,
  lang,
}) => {
  const copy = SCOPE_COPY[lang];
  await signInAdmin(page.request);
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  expect(
    (
      await page.request.put("/api/admin/ai-paths/setting", {
        headers: { "X-CSRF-Token": csrf.token },
        data: { enabled: true },
      })
    ).status(),
  ).toBe(200);
  await page.goto(inLanguage("/admin/ai-paths"));

  await page.getByRole("button", { name: copy.newToken }).click();
  const form = page.getByRole("dialog");
  const group = form.getByRole("group", { name: copy.legend });
  const create = group.getByRole("checkbox", { name: copy.create });
  const edit = group.getByRole("checkbox", { name: copy.edit });
  const publish = group.getByRole("checkbox", { name: copy.publish });
  const reach = group.getByRole("checkbox", { name: copy.reach });
  await expect(create).toBeChecked();
  await expect(reach).toBeDisabled();
  await expect(form.getByText(copy.warning)).toHaveCount(0);

  await create.uncheck();
  await form
    .getByRole("textbox", { name: copy.label })
    .fill(`scoped none ${lang}`);
  await form.getByRole("button", { name: copy.submit }).click();
  await expect(form.getByText(copy.required)).toBeVisible();

  await edit.check();
  await publish.check();
  await expect(reach).toBeEnabled();
  await reach.check();
  await expect(form.getByText(copy.warning)).toBeVisible();
  await publish.uncheck();
  await edit.uncheck();
  await expect(reach).toBeDisabled();
  await expect(reach).not.toBeChecked();
  await expect(form.getByText(copy.warning)).toHaveCount(0);

  await create.check();
  await edit.check();
  await publish.check();
  await expectNoSeriousA11yViolations(page);
  await form.getByRole("textbox", { name: copy.label }).fill(`scoped ${lang}`);
  await form.getByRole("button", { name: copy.submit }).click();
  const secret = page.getByRole("dialog", { name: copy.secretTitle });
  await expect(secret.getByText(copy.sentence)).toBeVisible();
  await secret.getByRole("button", { name: copy.done }).click();
  const row = page.getByRole("listitem").filter({ hasText: `scoped ${lang}` });
  await expect(row.getByText(copy.tags.create, { exact: true })).toBeVisible();
  await expect(row.getByText(copy.tags.edit, { exact: true })).toBeVisible();
  await expect(row.getByText(copy.tags.publish, { exact: true })).toBeVisible();
  await expect(row.getByText(copy.tags.all, { exact: true })).toHaveCount(0);

  await page.getByRole("button", { name: copy.newToken }).click();
  await page
    .getByRole("dialog")
    .getByRole("textbox", { name: copy.label })
    .fill(`default ${lang}`);
  await page
    .getByRole("dialog")
    .getByRole("button", { name: copy.submit })
    .click();
  await page
    .getByRole("dialog", { name: copy.secretTitle })
    .getByRole("button", { name: copy.done })
    .click();
  const plain = page
    .getByRole("listitem")
    .filter({ hasText: `default ${lang}` });
  await expect(
    plain.getByText(copy.tags.create, { exact: true }),
  ).toBeVisible();
  await expect(plain.getByText(copy.tags.edit, { exact: true })).toHaveCount(0);

  await page.getByRole("button", { name: copy.newToken }).click();
  await page
    .getByRole("dialog")
    .getByRole("textbox", { name: copy.label })
    .fill(`reach ${lang}`);
  await page
    .getByRole("dialog")
    .getByRole("checkbox", { name: copy.edit })
    .check();
  await page
    .getByRole("dialog")
    .getByRole("checkbox", { name: copy.reach })
    .check();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: copy.submit })
    .click();
  await page
    .getByRole("dialog", { name: copy.secretTitle })
    .getByRole("button", { name: copy.done })
    .click();
  await expect(
    page
      .getByRole("listitem")
      .filter({ hasText: `reach ${lang}` })
      .getByText(copy.tags.all, { exact: true }),
  ).toBeVisible();
  await expectNoSeriousA11yViolations(page);
});

test("the token block fits a phone with no sideways scroll", async ({
  page,
}) => {
  await signInAdmin(page.request);
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(inLanguage("/admin/ai-paths"));
  await expect(
    page
      .getByRole("button", { name: TOKEN_COPY.en.newToken })
      .or(page.getByRole("button", { name: TOKEN_COPY.ar.newToken })),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () =>
        document.documentElement.scrollWidth <=
        document.documentElement.clientWidth,
    ),
  ).toBe(true);
});

const CALLS_COPY = {
  en: {
    toggle: "Allow AI path creation",
    heading: "Recent calls",
    created: "Created",
    switchOff: "Switch off",
    tokenLabel: "calls en",
    pathTitle: "Calls journey path",
    pathTitleAr: "مسار رحلة الطلبات",
    token: (label: string) => `Token: ${label}`,
  },
  ar: {
    toggle: "السماح بإنشاء المسارات بالذكاء الاصطناعي",
    heading: "آخر الطلبات",
    created: "تم الإنشاء",
    switchOff: "المفتاح متوقف",
    tokenLabel: "calls ar",
    pathTitle: "Calls journey path ar",
    pathTitleAr: "مسار رحلة الطلبات ع",
    token: (label: string) => `الرمز: ${label}`,
  },
} satisfies Record<Language, Record<string, unknown>>;

test("a model's calls show in Recent calls with a link to the draft", async ({
  page,
  lang,
  playwright,
  baseURL,
}) => {
  const copy = CALLS_COPY[lang];
  await signInAdmin(page.request);
  await page.goto(inLanguage("/admin/ai-paths"));
  const toggle = page.getByRole("switch", { name: copy.toggle });
  await expect(toggle).toBeVisible();
  if ((await toggle.getAttribute("aria-checked")) !== "true")
    await toggle.click();
  await expect(toggle).toHaveAttribute("aria-checked", "true");

  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  const issued = await page.request.post("/api/admin/ai-paths/tokens", {
    headers: { "X-CSRF-Token": csrf.token },
    data: { label: copy.tokenLabel, expires_in_days: 7 },
  });
  expect(issued.status()).toBe(201);
  const { secret } = (await issued.json()) as { secret: string };
  const model = await playwright.request.newContext({
    baseURL,
    extraHTTPHeaders: { Authorization: `Bearer ${secret}` },
  });
  const fields = (await (await model.get("/api/ai/fields")).json()) as {
    items: { slug: string }[];
  };
  const title = (text: string) => ({ ar: copy.pathTitleAr, en: text });
  const created = await model.post("/api/ai/paths", {
    data: {
      title: title(copy.pathTitle),
      summary: { ar: "ملخص", en: "Summary" },
      field: fields.items[0]?.slug,
      topics: [
        {
          ref: "a",
          title: { ar: "موضوع", en: "Topic" },
          comes_after: null,
          levels: [{ summary: { ar: "ملخص", en: "Summary" }, hours: 3 }],
        },
      ],
    },
  });
  expect(created.status()).toBe(201);

  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-checked", "false");
  expect((await model.get("/api/ai/fields")).status()).toBe(403);
  await model.dispose();

  await page.reload();
  const block = page.getByRole("region", { name: copy.heading });
  await expect(block).toBeVisible();
  const createdRow = block
    .getByRole("listitem")
    .filter({
      hasText: copy.created,
      has: page.getByRole("link", {
        name: lang === "ar" ? copy.pathTitleAr : copy.pathTitle,
      }),
    });
  await expect(createdRow).toHaveCount(1);
  await expect(createdRow).toContainText(copy.token(copy.tokenLabel));
  const offRow = block
    .getByRole("listitem")
    .filter({ hasText: copy.switchOff })
    .filter({ hasText: copy.token(copy.tokenLabel) });
  await expect(offRow).toHaveCount(1);
  await expectNoSeriousA11yViolations(page);

  await createdRow.getByRole("link").click();
  await expect(page).toHaveURL(/\/owner\/editor\?path=/);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
});

test("the calls block fits a phone with no sideways scroll", async ({
  page,
}) => {
  await signInAdmin(page.request);
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(inLanguage("/admin/ai-paths"));
  await expect(
    page
      .getByRole("region", { name: CALLS_COPY.en.heading })
      .or(page.getByRole("region", { name: CALLS_COPY.ar.heading })),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () =>
        document.documentElement.scrollWidth <=
        document.documentElement.clientWidth,
    ),
  ).toBe(true);
});

const HOSTILE_LABEL = "<img src=x onerror=alert(1)>";

/** Signs in as the admin, makes sure the switch is on and issues a token; returns a request client that speaks as the model. */
async function modelWithToken(
  page: Page,
  playwright: PlaywrightWorkerArgs["playwright"],
  baseURL: string | undefined,
  label: string,
) {
  await signInAdmin(page.request);
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  const headers = { "X-CSRF-Token": csrf.token };
  const put = await page.request.put("/api/admin/ai-paths/setting", {
    headers,
    data: { enabled: true },
  });
  expect(put.status()).toBe(200);
  const issued = await page.request.post("/api/admin/ai-paths/tokens", {
    headers,
    data: { label, expires_in_days: 7 },
  });
  expect(issued.status()).toBe(201);
  const { secret } = (await issued.json()) as { secret: string };
  return playwright.request.newContext({
    baseURL,
    extraHTTPHeaders: { Authorization: `Bearer ${secret}` },
  });
}

test("a token label with markup shows as plain text in Recent calls", async ({
  page,
  lang,
  playwright,
  baseURL,
}) => {
  const model = await modelWithToken(page, playwright, baseURL, HOSTILE_LABEL);
  expect((await model.get("/api/ai/fields")).status()).toBe(200);
  await model.dispose();
  page.on("dialog", () => {
    throw new Error("a dialog opened");
  });
  await page.goto(inLanguage("/admin/ai-paths"));
  const block = page.getByRole("region", {
    name: lang === "ar" ? CALLS_COPY.ar.heading : CALLS_COPY.en.heading,
  });
  await expect(
    block.getByRole("listitem").getByText(HOSTILE_LABEL).first(),
  ).toBeVisible();
  await expect(block.locator("img")).toHaveCount(0);
  await expect(page.locator("img[src='x']")).toHaveCount(0);
});

test("Show more adds the rest of the calls and goes away at the end", async ({
  page,
  lang,
  playwright,
  baseURL,
}) => {
  // One token may call 20 times a minute, so 22 calls come from two tokens.
  for (const part of [1, 2]) {
    const model = await modelWithToken(
      page,
      playwright,
      baseURL,
      `paging ${lang} ${part}`,
    );
    for (let call = 0; call < 11; call += 1)
      expect((await model.get("/api/ai/fields?limit=1")).status()).toBe(200);
    await model.dispose();
  }
  const total = (
    (await (
      await page.request.get("/api/admin/ai-paths/calls?limit=1")
    ).json()) as { total: number }
  ).total;
  expect(total).toBeGreaterThan(20);

  await page.goto(inLanguage("/admin/ai-paths"));
  const block = page.getByRole("region", {
    name: lang === "ar" ? CALLS_COPY.ar.heading : CALLS_COPY.en.heading,
  });
  const rows = block.getByRole("listitem");
  await expect(rows).toHaveCount(20);
  const more = block.getByRole("button", {
    name: lang === "ar" ? "عرض المزيد" : "Show more",
  });
  while (await more.isVisible()) {
    const before = await rows.count();
    await more.click();
    await expect(rows).not.toHaveCount(before);
  }
  await expect(rows).toHaveCount(total);
  await expect(more).toHaveCount(0);
});

test("a 60-character label with no spaces does not widen the Tokens or Recent calls blocks on a phone", async ({
  page,
  lang,
  playwright,
  baseURL,
}) => {
  const label =
    "Averyverylongtokenlabelwithnospacesatall0123456789abcdefghijk".slice(
      0,
      60,
    );
  expect(label).toHaveLength(60);
  const model = await modelWithToken(page, playwright, baseURL, label);
  expect((await model.get("/api/ai/fields")).status()).toBe(200);
  await model.dispose();
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(inLanguage("/admin/ai-paths"));
  const calls = page.getByRole("region", { name: CALLS_COPY[lang].heading });
  await expect(
    calls
      .getByRole("listitem")
      .filter({ hasText: CALLS_COPY[lang].token(label) })
      .first(),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: label, exact: false }).first(),
  ).toBeVisible();
  const widths = await page.evaluate(() => ({
    scroll: document.documentElement.scrollWidth,
    client: document.documentElement.clientWidth,
  }));
  expect(widths.scroll).toBe(widths.client);
});

const FULL_COPY = {
  en: {
    toggle: "Allow AI path creation",
    heading: "Recent calls",
    newToken: "New token",
    label: "Label",
    submit: "Create token",
    scopeGroup: "What may this model do?",
    edit: "Edit and delete",
    publish: "Publish (set the status)",
    secretTitle: "Copy your token now",
    secret: "Token",
    done: "I have copied it",
    filterOutcome: "Outcome",
    filterTool: "Action",
    filterToken: "Token",
    listed: "Listed",
    setStatus: "Set a path's status",
    draftToLive: "Status: Draft to Live",
    liveToDraft: "Status: Live to Draft",
    actions: {
      created: "Created a path",
      topic: "Created a topic",
      level: "Wrote a level",
      resource: "Added a resource",
      update: "Updated a path",
      read: "Read a path",
    },
    levelTarget: "Level",
  },
  ar: {
    toggle: "السماح بإنشاء المسارات بالذكاء الاصطناعي",
    heading: "آخر الطلبات",
    newToken: "رمز جديد",
    label: "التسمية",
    submit: "إنشاء الرمز",
    scopeGroup: "ماذا يجوز لهذا النموذج أن يفعل؟",
    edit: "التعديل والحذف",
    publish: "النشر (ضبط الحالة)",
    secretTitle: "انسخ رمزك الآن",
    secret: "الرمز",
    done: "نسخته",
    filterOutcome: "النتيجة",
    filterTool: "الإجراء",
    filterToken: "الرمز",
    listed: "تم العرض",
    setStatus: "ضبط حالة مسار",
    draftToLive: "الحالة: مسودة إلى منشور",
    liveToDraft: "الحالة: منشور إلى مسودة",
    actions: {
      created: "إنشاء مسار",
      topic: "إنشاء موضوع",
      level: "كتابة مستوى",
      resource: "إضافة مصدر",
      update: "تحديث مسار",
      read: "قراءة مسار",
    },
    levelTarget: "المستوى",
  },
} satisfies Record<Language, Record<string, unknown>>;

test("a token with every scope drives a whole path and Recent calls tells the story", async ({
  page,
  lang,
  playwright,
  baseURL,
}) => {
  const copy = FULL_COPY[lang];
  const tokenLabel = `full control ${lang}`;
  const pair = (en: string) => ({ ar: `نص ${en}`, en });
  await signInAdmin(page.request);
  const csrf = (await (await page.request.get("/api/csrf")).json()) as {
    token: string;
  };
  expect(
    (
      await page.request.put("/api/admin/ai-paths/setting", {
        headers: { "X-CSRF-Token": csrf.token },
        data: { enabled: true },
      })
    ).status(),
  ).toBe(200);

  // The admin issues the token in the UI, with create, edit and publish.
  await page.goto(inLanguage("/admin/ai-paths"));
  await expect(page.getByRole("switch", { name: copy.toggle })).toHaveAttribute(
    "aria-checked",
    "true",
  );
  await page.getByRole("button", { name: copy.newToken }).click();
  const form = page.getByRole("dialog");
  await form.getByRole("textbox", { name: copy.label }).fill(tokenLabel);
  const group = form.getByRole("group", { name: copy.scopeGroup });
  await group.getByRole("checkbox", { name: copy.edit }).check();
  await group.getByRole("checkbox", { name: copy.publish }).check();
  await form.getByRole("button", { name: copy.submit }).click();
  const secretDialog = page.getByRole("dialog", { name: copy.secretTitle });
  const secret = await secretDialog
    .getByRole("textbox", { name: copy.secret })
    .inputValue();
  await secretDialog.getByRole("button", { name: copy.done }).click();

  // The model speaks REST with that token: 3 reads and 7 writes, under the per-token limits.
  const model = await playwright.request.newContext({
    baseURL,
    extraHTTPHeaders: { Authorization: `Bearer ${secret}` },
  });
  const fields = (await (await model.get("/api/ai/fields")).json()) as {
    items: { slug: string }[];
  };
  const created = await model.post("/api/ai/paths", {
    data: {
      title: pair(`Full control path ${lang}`),
      summary: pair("Summary"),
      field: fields.items[0]?.slug,
      audience: "beginner",
      hours: { essentials: 10, practitioner: 20, mastery: 30 },
      topics: [
        { ref: "first", title: pair("First"), comes_after: null, levels: [] },
      ],
    },
  });
  expect(created.status()).toBe(201);
  const made = (await created.json()) as {
    path: { slug: string };
    topics: { slug: string }[];
  };
  const slug = made.path.slug;
  const first = made.topics[0]?.slug;

  const topic = await model.post(`/api/ai/paths/${slug}/topics`, {
    data: { kind: "topic", title: pair("Second"), comes_after: first },
  });
  expect(topic.status()).toBe(201);
  const second = ((await topic.json()) as { slug: string }).slug;
  const levelUrl = `/api/ai/paths/${slug}/topics/${second}/levels/1`;
  expect(
    (
      await model.put(levelUrl, {
        data: { summary: pair("Basics"), hours: 4, checklist: [] },
      })
    ).status(),
  ).toBe(200);
  expect(
    (
      await model.post(`${levelUrl}/resources`, {
        data: {
          kind: "article",
          title: pair("Read me"),
          url: "https://example.com/read",
        },
      })
    ).status(),
  ).toBe(201);
  const edited = await model.patch(`/api/ai/paths/${slug}`, {
    data: {
      title: pair(`Full control path ${lang} edited`),
      summary: pair("Summary edited"),
      audience: "intermediate",
      hours: { essentials: 11, practitioner: 21, mastery: 31 },
    },
  });
  expect(edited.status()).toBe(200);
  // The AI never assigns owners: a body naming one is refused.
  const refused = await model.patch(`/api/ai/paths/${slug}`, {
    data: { owner: "someone" },
  });
  expect(refused.status()).toBe(422);
  const live = await model.put(`/api/ai/paths/${slug}/status`, {
    data: { status: "live" },
  });
  expect(live.status()).toBe(200);
  const read = await model.get(`/api/ai/paths/${slug}`);
  expect(((await read.json()) as { status: string }).status).toBe("live");
  expect(
    (
      await model.put(`/api/ai/paths/${slug}/status`, {
        data: { status: "draft" },
      })
    ).status(),
  ).toBe(200);
  await model.dispose();

  // Recent calls, narrowed to this token, names every action and the status change.
  await page.reload();
  const block = page.getByRole("region", { name: copy.heading });
  await block
    .getByRole("combobox", { name: copy.filterToken })
    .selectOption({ label: tokenLabel });
  const rows = block.getByRole("listitem");
  await expect(rows).toHaveCount(9);
  for (const action of Object.values(copy.actions))
    await expect(rows.filter({ hasText: action })).not.toHaveCount(0);
  const levelRow = rows.filter({ hasText: copy.actions.level });
  await expect(levelRow).toContainText(copy.levelTarget);
  await expect(levelRow.locator("bdi").first()).toHaveText(second ?? "");
  await expect(levelRow.locator("bdi").first()).toHaveAttribute("dir", "ltr");
  await expect(rows.filter({ hasText: copy.draftToLive })).toHaveCount(1);
  await expect(rows.filter({ hasText: copy.liveToDraft })).toHaveCount(1);
  await expectNoSeriousA11yViolations(page);

  // The tool and outcome filters narrow the list; the filtered list is only that token's.
  await block
    .getByRole("combobox", { name: copy.filterTool })
    .selectOption({ label: copy.setStatus });
  await expect(rows).toHaveCount(2);
  await block
    .getByRole("combobox", { name: copy.filterTool })
    .selectOption({ index: 0 });
  await block
    .getByRole("combobox", { name: copy.filterOutcome })
    .selectOption({ label: copy.listed });
  await expect(rows).toHaveCount(2);
  await expect(rows.filter({ hasText: copy.listed })).toHaveCount(2);
});
