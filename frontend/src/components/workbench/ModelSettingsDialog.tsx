import { useEffect, useState } from "react";
import { getModelsApi, ModelStatus, saveModelsApi } from "../../api/models";
import { changePasswordApi } from "../../api/auth";
import { useAuth } from "../../auth/useAuth";

/** Which model writes, whether it is running, and the account password. */
export function ModelSettingsDialog({ onClose }: { onClose: () => void }) {
  const { token } = useAuth();
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [provider, setProvider] = useState("ollama");
  const [writer, setWriter] = useState("");
  const [coordinator, setCoordinator] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [passwords, setPasswords] = useState({ current: "", next: "" });
  const [note, setNote] = useState("");

  const show = (found: ModelStatus) => {
    setStatus(found);
    setProvider(found.provider);
    setWriter(found.writer_model);
    setCoordinator(found.coordinator_model);
  };

  const explain = (err: unknown) => setNote(err instanceof Error ? err.message : "It failed.");

  useEffect(() => {
    if (token) getModelsApi(token).then(show).catch(explain);
  }, [token]);

  const save = async () => {
    if (!token) return;
    setNote("Checking...");
    try {
      show(
        await saveModelsApi(token, {
          provider,
          writer_model: writer,
          coordinator_model: coordinator,
          api_key: apiKey,
        })
      );
      setApiKey("");
      setNote("Saved.");
    } catch (err: unknown) {
      explain(err);
    }
  };

  const changePassword = async () => {
    if (!token) return;
    try {
      await changePasswordApi(token, passwords.current, passwords.next);
      setPasswords({ current: "", next: "" });
      setNote("Password changed.");
    } catch (err: unknown) {
      explain(err);
    }
  };

  const local = provider === "ollama";

  return (
    <div className="settings-dialog" role="dialog" aria-label="Settings">
      <strong>Model</strong>
      <div className={status?.ready ? "settings-ready" : "settings-problem"} role="status">
        {status ? status.message : "Checking the model..."}
      </div>
      <label>
        Provider
        <select
          value={provider}
          onChange={(e) => {
            setProvider(e.target.value);
            setWriter("");
            setCoordinator("");
          }}
        >
          <option value="ollama">Ollama (on this computer)</option>
          <option value="openai">OpenAI</option>
          <option value="anthropic">Anthropic</option>
        </select>
      </label>
      <label>
        Writing model
        <input value={writer} onChange={(e) => setWriter(e.target.value)} list="installed-models" />
      </label>
      {local && (
        <label>
          Planning model
          <input
            value={coordinator}
            onChange={(e) => setCoordinator(e.target.value)}
            list="installed-models"
          />
        </label>
      )}
      <datalist id="installed-models">
        {local && status?.installed_models.map((name) => <option key={name} value={name} />)}
      </datalist>
      {!local && (
        <label>
          API key {status?.has_api_key ? "(saved; leave empty to keep it)" : ""}
          <input
            type="password"
            autoComplete="off"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
          />
          <small>Kept in a file on this computer. Your text is sent to the provider.</small>
        </label>
      )}
      <div className="assistant-card-actions">
        <button type="button" className="button-primary-compact" onClick={() => void save()}>
          Save and check
        </button>
        <button type="button" className="button-secondary-compact" onClick={onClose}>
          Close
        </button>
      </div>

      <strong>Account password</strong>
      <label>
        Current
        <input
          type="password"
          autoComplete="current-password"
          value={passwords.current}
          onChange={(e) => setPasswords({ ...passwords, current: e.target.value })}
        />
      </label>
      <label>
        New (8 characters or more)
        <input
          type="password"
          autoComplete="new-password"
          value={passwords.next}
          onChange={(e) => setPasswords({ ...passwords, next: e.target.value })}
        />
      </label>
      <div className="assistant-card-actions">
        <button
          type="button"
          className="button-secondary-compact"
          disabled={!passwords.current || passwords.next.length < 8}
          onClick={() => void changePassword()}
        >
          Change password
        </button>
      </div>
      {note && <div role="status">{note}</div>}
    </div>
  );
}
