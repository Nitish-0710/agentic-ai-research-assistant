import test from "node:test";
import assert from "node:assert/strict";
import {
  flattenSearchableFiles,
  buildSearchRegex,
  findMatchesInContent,
  replaceSingleOccurrenceInContent,
  replaceAllOccurrencesInContent,
  runConcurrentWorkspaceSearch,
} from "./workspaceSearch.ts";
import type { FileTreeItem } from "../types/workspace.ts";

test("flattenSearchableFiles traverses nested directories recursively, includes SVG and lock files, and excludes ignored/binary items", () => {
  const tree: FileTreeItem[] = [
    {
      name: "root_file.md",
      relative_path: "root_file.md",
      is_dir: false,
      is_file: true,
      size: 10,
      modified_at: 0,
      extension: ".md",
    },
    {
      name: "Cargo.lock",
      relative_path: "Cargo.lock",
      is_dir: false,
      is_file: true,
      size: 200,
      modified_at: 0,
      extension: ".lock",
    },
    {
      name: "icon.svg",
      relative_path: "icon.svg",
      is_dir: false,
      is_file: true,
      size: 300,
      modified_at: 0,
      extension: ".svg",
    },
    {
      name: "src",
      relative_path: "src",
      is_dir: true,
      is_file: false,
      size: 0,
      modified_at: 0,
      extension: "",
      children: [
        {
          name: "nested.ts",
          relative_path: "src/nested.ts",
          is_dir: false,
          is_file: true,
          size: 50,
          modified_at: 0,
          extension: ".ts",
        },
        {
          name: "sub",
          relative_path: "src/sub",
          is_dir: true,
          is_file: false,
          size: 0,
          modified_at: 0,
          extension: "",
          children: [
            {
              name: "deep.py",
              relative_path: "src/sub/deep.py",
              is_dir: false,
              is_file: true,
              size: 20,
              modified_at: 0,
              extension: ".py",
            },
            {
              name: "image.png",
              relative_path: "src/sub/image.png",
              is_dir: false,
              is_file: true,
              size: 500,
              modified_at: 0,
              extension: ".png",
            },
            {
              name: "document.pdf",
              relative_path: "src/sub/document.pdf",
              is_dir: false,
              is_file: true,
              size: 5000,
              modified_at: 0,
              extension: ".pdf",
            },
          ],
        },
      ],
    },
    {
      name: ".git",
      relative_path: ".git",
      is_dir: true,
      is_file: false,
      size: 0,
      modified_at: 0,
      extension: "",
      children: [
        {
          name: "config",
          relative_path: ".git/config",
          is_dir: false,
          is_file: true,
          size: 100,
          modified_at: 0,
          extension: "",
        },
      ],
    },
    {
      name: "node_modules",
      relative_path: "node_modules",
      is_dir: true,
      is_file: false,
      size: 0,
      modified_at: 0,
      extension: "",
      children: [
        {
          name: "pkg.json",
          relative_path: "node_modules/pkg.json",
          is_dir: false,
          is_file: true,
          size: 100,
          modified_at: 0,
          extension: ".json",
        },
      ],
    },
  ];

  const searchable = flattenSearchableFiles(tree);
  const paths = searchable.map((f) => f.relative_path);

  assert.deepEqual(paths, [
    "root_file.md",
    "Cargo.lock",
    "icon.svg",
    "src/nested.ts",
    "src/sub/deep.py",
  ]);
});

test("buildSearchRegex supports Match Case", () => {
  const caseSensitive = buildSearchRegex("workspace", {
    matchCase: true,
    matchWholeWord: false,
    useRegex: false,
  });
  assert.equal(caseSensitive.test("workspace"), true);
  caseSensitive.lastIndex = 0;
  assert.equal(caseSensitive.test("Workspace"), false);

  const caseInsensitive = buildSearchRegex("workspace", {
    matchCase: false,
    matchWholeWord: false,
    useRegex: false,
  });
  assert.equal(caseInsensitive.test("workspace"), true);
  caseInsensitive.lastIndex = 0;
  assert.equal(caseInsensitive.test("Workspace"), true);
});

test("buildSearchRegex supports Match Whole Word", () => {
  const wholeWord = buildSearchRegex("workspace", {
    matchCase: false,
    matchWholeWord: true,
    useRegex: false,
  });

  assert.equal(wholeWord.test("my workspace is good"), true);
  wholeWord.lastIndex = 0;
  assert.equal(wholeWord.test("my_workspace_root"), false);
  wholeWord.lastIndex = 0;
  assert.equal(wholeWord.test("workspaces"), false);

  const partialWord = buildSearchRegex("workspace", {
    matchCase: false,
    matchWholeWord: false,
    useRegex: false,
  });
  assert.equal(partialWord.test("workspaces"), true);
});

test("buildSearchRegex supports and validates Regular Expressions", () => {
  const regex = buildSearchRegex("work[a-z]+", {
    matchCase: true,
    matchWholeWord: false,
    useRegex: true,
  });
  assert.equal(regex.test("workspace"), true);
  regex.lastIndex = 0;
  assert.equal(regex.test("workflow"), true);
  regex.lastIndex = 0;
  assert.equal(regex.test("123"), false);

  assert.throws(
    () => {
      buildSearchRegex("([a-z", {
        matchCase: false,
        matchWholeWord: false,
        useRegex: true,
      });
    },
    /Invalid regular expression/
  );
});

test("findMatchesInContent returns correct line numbers, columns, and snippets", () => {
  const content = "Line 1: hello world\nLine 2: hello again\nLine 3: nothing";
  const regex = buildSearchRegex("hello", {
    matchCase: false,
    matchWholeWord: false,
    useRegex: false,
  });

  const matches = findMatchesInContent("test.txt", content, regex);
  assert.equal(matches.length, 2);

  assert.equal(matches[0].lineNumber, 1);
  assert.equal(matches[0].column, 9);
  assert.equal(matches[0].matchText, "hello");
  assert.equal(matches[0].matchStart, 8);
  assert.equal(matches[0].lineContent, "Line 1: hello world");

  assert.equal(matches[1].lineNumber, 2);
  assert.equal(matches[1].column, 9);
  assert.equal(matches[1].matchText, "hello");
  assert.equal(matches[1].matchStart, 8);
  assert.equal(matches[1].lineContent, "Line 2: hello again");
});

test("replaceSingleOccurrenceInContent replaces only the target occurrence without affecting identical matches", () => {
  const content = "first target here\nsecond target here\nthird target here";
  const regex = buildSearchRegex("target", {
    matchCase: true,
    matchWholeWord: true,
    useRegex: false,
  });
  const matches = findMatchesInContent("file.txt", content, regex);
  assert.equal(matches.length, 3);

  // Replace ONLY the second occurrence
  const result = replaceSingleOccurrenceInContent(content, matches[1], "REPLACED");
  assert.equal(result.success, true);
  assert.equal(
    result.updatedContent,
    "first target here\nsecond REPLACED here\nthird target here"
  );
});

test("replaceSingleOccurrenceInContent detects stale results when target line is modified", () => {
  const content = "first target here\nsomething completely different\nthird target here";
  const match = {
    id: "file.txt:2:8",
    relativePath: "file.txt",
    lineNumber: 2,
    column: 8,
    lineContent: "second target here",
    matchStart: 7,
    matchLength: 6,
    matchText: "target",
  };

  const result = replaceSingleOccurrenceInContent(content, match, "REPLACED");
  assert.equal(result.success, false);
  assert.equal(result.updatedContent, content);
});

test("replaceAllOccurrencesInContent replaces all matching occurrences accurately", () => {
  const content = "RESEARCH_WORKSPACE_ROOT=./research-workspace\nNAME=workspace";
  const regex = buildSearchRegex("workspace", {
    matchCase: false,
    matchWholeWord: false,
    useRegex: false,
  });

  const result = replaceAllOccurrencesInContent(content, regex, "temporary");
  assert.equal(result.replacedCount, 3);
  assert.equal(
    result.updatedContent,
    "RESEARCH_temporary_ROOT=./research-temporary\nNAME=temporary"
  );
});

test("runConcurrentWorkspaceSearch evaluates all files beyond 1000 matches without premature termination", async () => {
  // Create 10 candidate files, each with 300 occurrences of 'matchme' = 3000 total occurrences
  const candidateFiles: FileTreeItem[] = Array.from({ length: 10 }, (_, i) => ({
    name: `file_${i}.txt`,
    relative_path: `folder/file_${i}.txt`,
    is_dir: false,
    is_file: true,
    size: 1000,
    modified_at: 0,
    extension: ".txt",
  }));

  const fileContent = Array.from({ length: 300 }, (_, line) => `line ${line}: matchme here`).join("\n");
  const regex = buildSearchRegex("matchme", { matchCase: false, matchWholeWord: false, useRegex: false });

  const result = await runConcurrentWorkspaceSearch({
    candidateFiles,
    regexPattern: regex,
    draftContents: {},
    readFile: async () => fileContent,
    concurrencyLimit: 4,
    maxDisplayMatches: 20000,
    isCancelled: () => false,
  });

  // Verify all 10 files were searched and all 3,000 matches were captured (did not abort at 1,000)
  assert.equal(result.fileResults.length, 10);
  assert.equal(result.totalMatchesCount, 3000);
  assert.equal(result.totalFilesSearched, 10);
  assert.equal(result.unreadableFiles.length, 0);
  assert.equal(result.isTruncated, false);
});

test("runConcurrentWorkspaceSearch handles unreadable files gracefully without failing whole search", async () => {
  const candidateFiles: FileTreeItem[] = [
    {
      name: "valid.txt",
      relative_path: "valid.txt",
      is_dir: false,
      is_file: true,
      size: 100,
      modified_at: 0,
      extension: ".txt",
    },
    {
      name: "unreadable.txt",
      relative_path: "unreadable.txt",
      is_dir: false,
      is_file: true,
      size: 100,
      modified_at: 0,
      extension: ".txt",
    },
  ];

  const regex = buildSearchRegex("target", { matchCase: false, matchWholeWord: false, useRegex: false });

  const result = await runConcurrentWorkspaceSearch({
    candidateFiles,
    regexPattern: regex,
    draftContents: {},
    readFile: async (path: string) => {
      if (path === "unreadable.txt") {
        throw new Error("Permission denied");
      }
      return "here is target word";
    },
    concurrencyLimit: 2,
    isCancelled: () => false,
  });

  assert.equal(result.fileResults.length, 1);
  assert.equal(result.fileResults[0].relativePath, "valid.txt");
  assert.equal(result.unreadableFiles.length, 1);
  assert.equal(result.unreadableFiles[0], "unreadable.txt");
});
