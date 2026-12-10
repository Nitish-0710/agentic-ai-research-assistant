import type { FileTreeItem } from "../types/workspace";

export interface SearchMatch {
  id: string;
  relativePath: string;
  lineNumber: number; // 1-indexed
  column: number; // 1-indexed
  lineContent: string;
  matchStart: number; // 0-indexed offset within lineContent
  matchLength: number;
  matchText: string;
}

export interface SearchFileResult {
  relativePath: string;
  matches: SearchMatch[];
}

export interface SearchOptions {
  matchCase: boolean;
  matchWholeWord: boolean;
  useRegex: boolean;
}

export interface SearchExecutionResult {
  fileResults: SearchFileResult[];
  totalMatchesCount: number;
  totalFilesSearched: number;
  unreadableFiles: string[];
  isTruncated: boolean;
}

export const IGNORED_FOLDERS = new Set([
  ".git",
  ".venv",
  "venv",
  ".pytest_cache",
  ".ruff_cache",
  "__pycache__",
  "node_modules",
  ".idea",
  ".vscode",
  ".obsidian",
  "target",
  "dist",
  "build",
  ".local",
]);

// Binary extensions list without text-based SVG or Cargo.lock
export const BINARY_EXTENSIONS = new Set([
  "png",
  "jpg",
  "jpeg",
  "gif",
  "ico",
  "pdf",
  "docx",
  "xlsx",
  "pptx",
  "zip",
  "tar",
  "gz",
  "7z",
  "rar",
  "exe",
  "dll",
  "so",
  "dylib",
  "woff",
  "woff2",
  "ttf",
  "eot",
  "otf",
  "mp4",
  "mp3",
  "wav",
  "bin",
  "pyc",
  "pyo",
  "db",
  "sqlite",
  "sqlite3",
]);

/**
 * Recursively flattens a nested file tree into a list of searchable file items,
 * excluding ignored directory subtrees and binary files.
 */
export function flattenSearchableFiles(items: FileTreeItem[]): FileTreeItem[] {
  const result: FileTreeItem[] = [];

  function walk(nodes: FileTreeItem[]) {
    for (const node of nodes) {
      const segments = node.relative_path.split(/[/\\]/);
      const isIgnored = segments.some((s) => IGNORED_FOLDERS.has(s));
      if (isIgnored) {
        continue;
      }

      if (node.is_dir) {
        if (node.children && Array.isArray(node.children)) {
          walk(node.children);
        }
      } else {
        const ext = node.relative_path.split(".").pop()?.toLowerCase() || "";
        if (!BINARY_EXTENSIONS.has(ext)) {
          result.push(node);
        }
      }
    }
  }

  walk(items);
  return result;
}

/**
 * Builds a validated RegExp object according to matching options.
 * Throws an Error with a readable message if regex syntax is invalid.
 */
export function buildSearchRegex(query: string, options: SearchOptions): RegExp {
  if (!query) {
    throw new Error("Query cannot be empty");
  }

  const { matchCase, matchWholeWord, useRegex } = options;
  const flags = matchCase ? "g" : "gi";

  if (useRegex) {
    try {
      return new RegExp(query, flags);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Invalid regular expression";
      throw new Error(msg, { cause: e });
    }
  }

  const escaped = query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  let patternStr = escaped;

  if (matchWholeWord) {
    const startsWithWordChar = /^\w/.test(query);
    const endsWithWordChar = /\w$/.test(query);

    const prefix = startsWithWordChar ? "\\b" : "";
    const suffix = endsWithWordChar ? "\\b" : "";
    patternStr = `${prefix}${escaped}${suffix}`;
  }

  return new RegExp(patternStr, flags);
}

/**
 * Finds all search matches in text content using the provided RegExp.
 */
export function findMatchesInContent(
  relativePath: string,
  content: string,
  regexPattern: RegExp,
  maxMatches: number = 10000
): SearchMatch[] {
  if (!content) return [];

  const lines = content.split(/\r?\n/);
  const fileMatches: SearchMatch[] = [];

  for (let lineIdx = 0; lineIdx < lines.length; lineIdx++) {
    if (fileMatches.length >= maxMatches) break;

    const line = lines[lineIdx];
    regexPattern.lastIndex = 0;

    let match: RegExpExecArray | null;
    while ((match = regexPattern.exec(line)) !== null) {
      const matchLength = match[0].length;
      const matchStart = match.index;
      const lineNumber = lineIdx + 1;
      const column = matchStart + 1;

      fileMatches.push({
        id: `${relativePath}:${lineNumber}:${column}`,
        relativePath,
        lineNumber,
        column,
        lineContent: line,
        matchStart,
        matchLength: Math.max(matchLength, 1),
        matchText: match[0],
      });

      if (!regexPattern.global) break;

      // Prevent infinite loop on zero-length matches
      if (matchLength === 0) {
        regexPattern.lastIndex++;
      }

      if (fileMatches.length >= maxMatches) break;
    }
  }

  return fileMatches;
}

/**
 * Replaces exactly one selected occurrence in the file content.
 * Revalidates that the target line and offset match the expected occurrence.
 */
export function replaceSingleOccurrenceInContent(
  content: string,
  match: SearchMatch,
  replaceText: string
): { updatedContent: string; success: boolean } {
  const isCrlf = content.includes("\r\n");
  const lines = content.split(/\r?\n/);
  const lineIdx = match.lineNumber - 1;

  if (lineIdx < 0 || lineIdx >= lines.length) {
    return { updatedContent: content, success: false };
  }

  const line = lines[lineIdx];
  const actualText = line.substring(match.matchStart, match.matchStart + match.matchLength);

  // Exact validation at the given line and column
  if (actualText !== match.matchText && actualText.toLowerCase() !== match.matchText.toLowerCase()) {
    return { updatedContent: content, success: false };
  }

  const newLine =
    line.substring(0, match.matchStart) +
    replaceText +
    line.substring(match.matchStart + match.matchLength);

  lines[lineIdx] = newLine;
  const newlineSep = isCrlf ? "\r\n" : "\n";
  return {
    updatedContent: lines.join(newlineSep),
    success: true,
  };
}

/**
 * Replaces all occurrences in content using the provided RegExp and replacement string.
 */
export function replaceAllOccurrencesInContent(
  content: string,
  regexPattern: RegExp,
  replaceText: string
): { updatedContent: string; replacedCount: number } {
  let replacedCount = 0;
  regexPattern.lastIndex = 0;

  const updatedContent = content.replace(regexPattern, () => {
    replacedCount++;
    return replaceText;
  });

  return {
    updatedContent,
    replacedCount,
  };
}

/**
 * Executes workspace search across candidate files using a bounded concurrent worker pool.
 * Evaluates all eligible candidate files without premature file-loop termination.
 */
export async function runConcurrentWorkspaceSearch(params: {
  candidateFiles: FileTreeItem[];
  regexPattern: RegExp;
  draftContents: Record<string, string>;
  readFile: (relativePath: string) => Promise<string>;
  concurrencyLimit?: number;
  maxDisplayMatches?: number;
  isCancelled: () => boolean;
}): Promise<SearchExecutionResult> {
  const {
    candidateFiles,
    regexPattern,
    draftContents,
    readFile,
    concurrencyLimit = 16,
    maxDisplayMatches = 20000,
    isCancelled,
  } = params;

  const fileResults: SearchFileResult[] = [];
  const unreadableFiles: string[] = [];
  let totalMatchesCount = 0;
  let totalFilesSearched = 0;
  let isTruncated = false;

  let nextIndex = 0;

  async function worker() {
    while (nextIndex < candidateFiles.length) {
      if (isCancelled()) return;

      const currentIndex = nextIndex++;
      const file = candidateFiles[currentIndex];

      let content: string;
      if (draftContents[file.relative_path] !== undefined) {
        content = draftContents[file.relative_path];
      } else {
        try {
          content = await readFile(file.relative_path);
        } catch {
          unreadableFiles.push(file.relative_path);
          continue;
        }
      }

      if (isCancelled()) return;

      totalFilesSearched++;
      // Search file content using regex
      const matches = findMatchesInContent(file.relative_path, content, regexPattern, 5000);

      if (matches.length > 0) {
        totalMatchesCount += matches.length;

        if (totalMatchesCount > maxDisplayMatches) {
          isTruncated = true;
          const remainingSlots = Math.max(
            0,
            maxDisplayMatches - (totalMatchesCount - matches.length)
          );
          if (remainingSlots > 0) {
            fileResults.push({
              relativePath: file.relative_path,
              matches: matches.slice(0, remainingSlots),
            });
          }
        } else {
          fileResults.push({
            relativePath: file.relative_path,
            matches,
          });
        }
      }
    }
  }

  const workerCount = Math.min(concurrencyLimit, Math.max(1, candidateFiles.length));
  const workers = Array.from({ length: workerCount }, () => worker());

  await Promise.all(workers);

  // Sort file results deterministically by relativePath
  fileResults.sort((a, b) => a.relativePath.localeCompare(b.relativePath));

  return {
    fileResults,
    totalMatchesCount,
    totalFilesSearched,
    unreadableFiles,
    isTruncated,
  };
}
