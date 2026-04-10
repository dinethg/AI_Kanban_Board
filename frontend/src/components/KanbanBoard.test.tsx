import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { vi } from "vitest";
import { KanbanBoard } from "@/components/KanbanBoard";

const mockBoardResponse = {
  id: "board-1",
  columns: [
    {
      id: "col-backlog",
      title: "Backlog",
      position: 0,
      cards: [
        {
          id: "card-1",
          title: "Align roadmap themes",
          details: "Draft quarterly themes with impact statements and metrics.",
          position: 0,
        },
        {
          id: "card-2",
          title: "Gather customer signals",
          details: "Review support tags, sales notes, and churn feedback.",
          position: 1,
        },
      ],
    },
    {
      id: "col-discovery",
      title: "Discovery",
      position: 1,
      cards: [
        {
          id: "card-3",
          title: "Prototype analytics view",
          details: "Sketch initial dashboard layout and key drill-downs.",
          position: 0,
        },
      ],
    },
    {
      id: "col-progress",
      title: "In Progress",
      position: 2,
      cards: [
        {
          id: "card-4",
          title: "Refine status language",
          details: "Standardize column labels and tone across the board.",
          position: 0,
        },
        {
          id: "card-5",
          title: "Design card layout",
          details: "Add hierarchy and spacing for scanning dense lists.",
          position: 1,
        },
      ],
    },
    {
      id: "col-review",
      title: "Review",
      position: 3,
      cards: [
        {
          id: "card-6",
          title: "QA micro-interactions",
          details: "Verify hover, focus, and loading states.",
          position: 0,
        },
      ],
    },
    {
      id: "col-done",
      title: "Done",
      position: 4,
      cards: [
        {
          id: "card-7",
          title: "Ship marketing page",
          details: "Final copy approved and asset pack delivered.",
          position: 0,
        },
        {
          id: "card-8",
          title: "Close onboarding sprint",
          details: "Document release notes and share internally.",
          position: 1,
        },
      ],
    },
  ],
};

const getFirstColumn = () => screen.getAllByTestId(/column-/i)[0];

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn((input, init) => {
    const url = typeof input === "string" ? input : input?.url;
    const method = init?.method ?? "GET";
    if (url?.endsWith("/kanban") && method === "GET") {
      return Promise.resolve({
        ok: true,
        status: 200,
        json: async () => mockBoardResponse,
      });
    }
    return Promise.resolve({ ok: true, status: 200 });
  }));
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("KanbanBoard", () => {
  const waitForBoardLoad = async () => {
    await screen.findAllByTestId(/column-/i);
  };

  it("renders five columns", async () => {
    render(<KanbanBoard />);
    await waitForBoardLoad();
    expect(screen.getAllByTestId(/column-/i)).toHaveLength(5);
  });

  it("renames a column", async () => {
    render(<KanbanBoard />);
    await waitForBoardLoad();
    const column = getFirstColumn();
    const input = within(column).getByLabelText("Column title");
    await userEvent.clear(input);
    await userEvent.type(input, "New Name");
    expect(input).toHaveValue("New Name");
  });

  it("adds and removes a card", async () => {
    render(<KanbanBoard />);
    await waitForBoardLoad();
    const column = getFirstColumn();
    const addButton = within(column).getByRole("button", {
      name: /add a card/i,
    });
    await userEvent.click(addButton);

    const titleInput = within(column).getByPlaceholderText(/card title/i);
    await userEvent.type(titleInput, "New card");
    const detailsInput = within(column).getByPlaceholderText(/details/i);
    await userEvent.type(detailsInput, "Notes");

    await userEvent.click(within(column).getByRole("button", { name: /add card/i }));

    expect(within(column).getByText("New card")).toBeInTheDocument();

    const deleteButton = within(column).getByRole("button", {
      name: /delete new card/i,
    });
    await userEvent.click(deleteButton);

    expect(within(column).queryByText("New card")).not.toBeInTheDocument();
  });
});
