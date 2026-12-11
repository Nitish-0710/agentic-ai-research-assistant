import React from "react";

/**
 * The little Markdown the agents write: headings, bold, code, bullets and
 * quoted notes. Builds React elements only, so model text is never parsed as HTML.
 */
function inline(text: string): React.ReactNode[] {
  return text.split(/(\*\*[^*\n]+\*\*|`[^`\n]+`)/).map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={i}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return <code key={i}>{part.slice(1, -1)}</code>;
    }
    return part;
  });
}

export const RichText: React.FC<{ text: string }> = ({ text }) => {
  const blocks: React.ReactNode[] = [];
  let lines: string[] = [];
  let quote: string[] = [];
  let code: string[] | null = null;

  const flush = () => {
    const prose = lines.join("\n").trim();
    if (prose) {
      blocks.push(
        <div key={blocks.length} className="rich-paragraph">
          {inline(prose)}
        </div>
      );
    }
    if (quote.length) {
      blocks.push(
        <blockquote key={blocks.length} className="rich-quote">
          {inline(quote.join("\n"))}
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

    const heading = /^#{1,4}\s+(.*)$/.exec(line);
    if (heading) {
      flush();
      blocks.push(
        <div key={blocks.length} className="rich-heading">
          {inline(heading[1])}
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
