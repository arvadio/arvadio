import { useEffect, useRef, useState } from "react";
import { Button } from "./components/ui/button";
import type { Chat } from "./api";
export type Edit = { chat: Chat; mode: "rename" | "delete" };
export function ChatDialog({
  edit,
  close,
  submit,
}: {
  edit: Edit;
  close: () => void;
  submit: (title?: string) => Promise<void>;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const rename = edit.mode === "rename";
  const [value, set] = useState(edit.chat.title);
  const [saving, wait] = useState(false);
  useEffect(() => {
    ref.current?.showModal();
    ref.current?.querySelector("input")?.select();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-labelledby="dialog-title"
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          if (saving) return;
          wait(true);
          await submit(rename ? value.trim() : undefined);
          close();
        }}
      >
        <h2 id="dialog-title">{rename ? "Rename chat" : "Delete chat?"}</h2>
        {rename ? (
          <input
            aria-label="Conversation title"
            required
            maxLength={120}
            value={value}
            onChange={(e) => set(e.target.value)}
          />
        ) : (
          <p>
            Remove <strong>{edit.chat.title}</strong> from this sidebar? Graph
            checkpoints are kept separately.
          </p>
        )}
        <div className="flex gap-2 justify-end">
          <Button variant="ghost" type="button" onClick={close}>
            Cancel
          </Button>
          <Button
            className={rename ? "save" : "danger"}
            disabled={saving || (rename && !value.trim())}
          >
            {rename ? "Save" : "Delete"}
          </Button>
        </div>
      </form>
    </dialog>
  );
}
