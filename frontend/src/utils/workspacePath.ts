/**
 * Utility functions for workspace paths and runtime environment detection.
 */

/**
 * Detects whether the frontend application is running inside a Tauri desktop webview.
 */
export function isTauriRuntime(): boolean {
  return (
    typeof window !== "undefined" &&
    Boolean(
      (window as unknown as { __TAURI_INTERNALS__?: unknown }).__TAURI_INTERNALS__ ||
        (window as unknown as { __TAURI__?: unknown }).__TAURI__
    )
  );
}

/**
 * Safely extracts the leaf directory name from an absolute filesystem path.
 * Handles both Windows ('\') and POSIX ('/') separators, trailing slashes, and spaces.
 * Does not modify or normalize the input path itself.
 *
 * @param dirPath The absolute directory path.
 * @returns The final folder name to be used as default workspace name.
 */
export function getWorkspaceNameFromPath(dirPath: string): string {
  const trimmed = dirPath.trim().replace(/[/\\]+$/, "");
  if (!trimmed) {
    return dirPath;
  }
  const parts = trimmed.split(/[/\\]/).filter(Boolean);
  if (parts.length > 0) {
    return parts[parts.length - 1];
  }
  return trimmed;
}

/**
 * Normalizes a filesystem path for safe equality comparison across platforms and formats.
 * Unifies forward/backward slashes, collapses redundant separators, removes trailing slashes,
 * and normalizes case for Windows-style paths.
 */
export function normalizeComparablePath(pathStr: string): string {
  if (!pathStr) return "";
  let normalized = pathStr.trim().replace(/\\/g, "/");
  const isUnc = normalized.startsWith("//");
  normalized = (isUnc ? "//" : "") + normalized.replace(/\/+/g, "/");
  normalized = normalized.replace(/\/+$/, "");
  return normalized.toLowerCase();
}

/**
 * Checks whether two filesystem paths refer to the exact same directory.
 */
export function arePathsEqual(pathA: string, pathB: string): boolean {
  if (!pathA || !pathB) return false;
  return normalizeComparablePath(pathA) === normalizeComparablePath(pathB);
}

