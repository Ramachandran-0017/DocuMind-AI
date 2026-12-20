import { test, expect, vi, afterEach } from "vitest";
import { cleanup, render, fireEvent, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { Theme, Docs, Categories, Upload } from "../ui";
import { Editor } from "../pages/extract";
afterEach(cleanup);
test("theme persists", () => {
  render(<Theme />);
  fireEvent.click(screen.getByRole("button"));
  expect(localStorage.theme).toBe("dark");
  fireEvent.click(screen.getByRole("button"));
  expect(localStorage.theme).toBe("light");
});
test("no invented uploads", () => {
  render(
    <MemoryRouter>
      <Docs rows={[]} />
    </MemoryRouter>,
  );
  expect(screen.getByText("No documents here yet")).toBeTruthy();
});
test("category filter", () => {
  const set = vi.fn();
  render(<Categories value="" set={set} />);
  fireEvent.change(screen.getByRole("combobox"), {
    target: { value: "Invoice" },
  });
  expect(set).toHaveBeenCalledWith("Invoice");
});
test("upload allows multiple documents", () => {
  render(<Upload />);
  expect(
    screen.getByLabelText("Choose documents").hasAttribute("multiple"),
  ).toBe(true);
});
test("unsaved edits disable export", () => {
  render(<Editor initial={{ vendor_name: null }} id="1" />);
  fireEvent.change(screen.getByRole("textbox"), { target: { value: "Acme" } });
  expect(
    screen.getByRole("button", { name: "CSV" }).hasAttribute("disabled"),
  ).toBe(true);
});
