import { describe, expect, it } from "vitest";
import { editorLink, studentsLink } from "./editorLink";

describe("owner links", () => {
  it("links the editor at a topic and level", () => {
    expect(editorLink("web-development", "javascript", 2)).toBe("/owner/editor?path=web-development&topic=javascript&level=2");
    expect(editorLink("web-development", "javascript")).toBe("/owner/editor?path=web-development&topic=javascript");
  });

  it("links the students page at the risk group or one student", () => {
    expect(studentsLink("web-development", { group: "risk" })).toBe("/owner/students?path=web-development&group=risk");
    expect(studentsLink("web-development", { student: 7 })).toBe("/owner/students?path=web-development&student=7");
  });
});
