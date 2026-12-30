import { describe, expect, it } from "vitest";
import { resolveAccess } from "./access";

describe("resolveAccess", () => {
  it("sem usuário é anon", () => {
    expect(resolveAccess(null, false)).toEqual({ state: "anon" });
    expect(resolveAccess(null, true)).toEqual({ state: "anon" });
  });
  it("usuário sem convite é not_allowed com email", () => {
    expect(resolveAccess({ email: "a@b.com" }, false)).toEqual({
      state: "not_allowed",
      email: "a@b.com",
    });
  });
  it("usuário com convite é allowed com email", () => {
    expect(resolveAccess({ email: "a@b.com" }, true)).toEqual({
      state: "allowed",
      email: "a@b.com",
    });
  });
  it("email ausente vira string vazia", () => {
    expect(resolveAccess({}, true)).toEqual({ state: "allowed", email: "" });
  });
});
