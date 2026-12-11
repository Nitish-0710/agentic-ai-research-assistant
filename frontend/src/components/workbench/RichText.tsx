import React from "react";

/**
 * The little Markdown the agents write: headings, bold, code, bullets and
 * quoted notes. Builds React elements only, so model text is never parsed as HTML.
 */
type Cite = ((id: string) => void) | undefined;

function inline(text: string, onCite?: Cite): React.ReactNode[] {
  return text.split(/(\*\*[^*\n]+\*\*|`[^`\n]+`|\[[FCPD]\d+\])/).map((part, i) => {
    if (onCite && /^\[[FCPD]\d+\]$/.test(part)) {
      return (
        <button key={i} type="button" className="cite-link" onClick={() => onCite(part.slice(1, -1))}>
          {part}
        </button>
      );
    }
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={i}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return <code key={i}>{part.slice(1, -1)}</code>;
    }
    return part;
  });
}

export const RichText: React.FC<{ text: string; onCite?: Cite }> = ({ text, onCite }) => {
  const blocks: React.ReactNode[] = [];
  let lines: string[] = [];
  let quote: string[] = [];
  let code: string[] | null = null;

  let table: string[] = [];

  const flushTable = () => {
    if (!table.length) return;
    const rows = table
      .filter((row) => !/^\|[\s:|-]+\|$/.test(row))
      .map((row) => row.slice(1, -1).split("|").map((cell) => cell.trim()));
    blocks.push(
      <table key={blocks.length} className="rich-table">
        <tbody>
          {rows.map((cells, r) => (
            <tr key={r}>
              {cells.map((cell, c) =>
                r === 0 ? (
                  <th key={c}>{inline(cell, onCite)}</th>
                ) : (
                  <td key={c}>{inline(cell, onCite)}</td>
                )
              )}
            </tr>
          ))}
        </tbody>
      </table>
    );
    table = [];
  };

  const flush = () => {
    flushTable();
    const prose = lines.join("\n").trim();
    if (prose) {
      blocks.push(
        <div key={blocks.length} className="rich-paragraph">
          {inline(prose, onCite)}
        </div>
      );
    }
    if (quote.length) {
      blocks.push(
        <blockquote key={blocks.length} className="rich-quote">
          {inline(quote.join("\n"), onCite)}
        </blockquote>
      );
    }
    lines = [];
    quote = [];
  };

  const pushCode = (content: string[]) =>
    blocks.push(
      <pre key={blocks.length} className="rich-code">
        {content.join("\n")}
      </pre>
    );

  for (const line of text.split("\n")) {
    if (line.trimStart().startsWith("```")) {
      if (code) {
        pushCode(code);
        code = null;
      } else {
        flush();
        code = [];
      }
      continue;
    }
    if (code) {
      code.push(line);
      continue;
    }

    const row = line.trim();
    if (row.startsWith("|") && row.endsWith("|") && row.length > 2) {
      if (lines.length || quote.length) flush();
      table.push(row);
      continue;
    }
    flushTable();

    const heading = /^#{1,4}\s+(.*)$/.exec(line);
    if (heading) {
      flush();
      blocks.push(
        <div key={blocks.length} className="rich-heading">
          {inline(heading[1], onCite)}
        </div>
      );
    } else if (line.startsWith(">")) {
      if (lines.length) flush();
      quote.push(line.replace(/^>\s?/, ""));
    } else if (!line.trim()) {
      flush();
    } else {
      if (quote.length) flush();
      lines.push(line.replace(/^(\s*)[*-]\s+/, "$1• "));
    }
  }
  flush();
  if (code) pushCode(code);

  return <div className="rich-text">{blocks}</div>;
};
