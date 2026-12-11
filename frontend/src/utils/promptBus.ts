/** Lets the centre area put a starting request into the chat box. */
export const PROMPT_EVENT = "workbench:prompt";

export interface PromptRequest {
  text: string;
  quick: boolean;
}

export function suggestPrompt(text: string, quick = false): void {
  window.dispatchEvent(
    new CustomEvent<PromptRequest>(PROMPT_EVENT, { detail: { text, quick } })
  );
}
