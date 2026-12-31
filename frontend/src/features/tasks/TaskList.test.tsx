import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { DndContext } from "@dnd-kit/core";
import { SortableContext } from "@dnd-kit/sortable";
import { describe, expect, it, vi } from "vitest";
import { TaskRow } from "./TaskList";
import type { Task } from "../../types";

function makeTask(overrides: Partial<Task> = {}): Task {
  return {
    id: 1,
    title: "Take out the recycling",
    assigned_to: null,
    is_completed: false,
    completed_at: null,
    reminder_at: null,
    recurrence: "none",
    created_at: "2026-12-01T09:00:00Z",
    member: null,
    ...overrides,
  };
}

// TaskRow uses useSortable, so it needs the same DnD context it gets on the Tasks page
function renderRow(task: Task) {
  const handlers = { onToggle: vi.fn(), onEdit: vi.fn(), onDelete: vi.fn() };
  render(
    <DndContext>
      <SortableContext items={[task.id]}>
        <TaskRow task={task} {...handlers} />
      </SortableContext>
    </DndContext>,
  );
  return handlers;
}

describe("TaskRow", () => {
  it("ticks off an open task from the check circle", async () => {
    const user = userEvent.setup();
    const { onToggle, onEdit, onDelete } = renderRow(makeTask());

    const check = screen.getByRole("button", { name: "Mark Take out the recycling as done" });
    expect(check).toHaveAttribute("aria-pressed", "false");

    await user.click(check);

    expect(onToggle).toHaveBeenCalledTimes(1);
    expect(onEdit).not.toHaveBeenCalled();
    expect(onDelete).not.toHaveBeenCalled();
  });

  it("toggles when the title is tapped", async () => {
    const user = userEvent.setup();
    const { onToggle } = renderRow(makeTask());

    await user.click(screen.getByText("Take out the recycling"));

    expect(onToggle).toHaveBeenCalledTimes(1);
  });

  it("shows a completed task struck through and offers to reopen it", () => {
    renderRow(makeTask({ is_completed: true, completed_at: "2026-12-01T10:00:00Z" }));

    expect(screen.getByText("Take out the recycling")).toHaveClass("line-through");
    expect(
      screen.getByRole("button", { name: "Mark Take out the recycling as not done" }),
    ).toHaveAttribute("aria-pressed", "true");
  });

  it("deletes from the bin button", async () => {
    const user = userEvent.setup();
    const { onToggle, onDelete } = renderRow(makeTask());

    await user.click(screen.getByRole("button", { name: "Delete Take out the recycling" }));

    expect(onDelete).toHaveBeenCalledTimes(1);
    expect(onToggle).not.toHaveBeenCalled();
  });
});
