import { AgentResultItem } from "../types/workflow";

export const AGENT_LABELS: Record<string, string> = {
  codebase_analysis_agent: "Codebase Analysis",
  workspace_execution_tool: "Command Output",
  literature_search_agent: "Literature Search",
  paper_analysis_agent: "Paper Analysis",
  literature_review_agent: "Literature Review",
  research_gap_agent: "Research Gaps",
  outline_agent: "Outline",
  writing_agent: "Draft",
  citation_agent: "Citations",
  reviewer_agent: "Peer Review",
  conference_agent: "Conference Recommendations",
  journal_agent: "Journal Recommendations",
};

export function paperHeading(p: Record<string, unknown>): string {
  const title = typeof p.title === "string" ? p.title : "Untitled Paper";
  const year = p.year ? ` (${p.year})` : "";
  const authors = Array.isArray(p.authors) ? p.authors.slice(0, 3).join(", ") : "";
  return `${title}${year}${authors ? ` — ${authors}` : ""}`;
}

export function formatAgentOutput(item: AgentResultItem): string {
  if (item.error) {
    return `Error: ${item.error}`;
  }

  const res = item.result || {};

  if (item.agent_id === "literature_search_agent" && Array.isArray(res.papers)) {
    const papers = res.papers as Array<Record<string, unknown>>;
    if (papers.length === 0) {
      return "No papers were found for this query.";
    }
    return papers
      .map((p, idx) => {
        const abstract =
          typeof p.abstract === "string" ? `\n   ${p.abstract}` : "";
        return `${idx + 1}. ${paperHeading(p)}${abstract}`;
      })
      .join("\n\n");
  }

  const textCandidates = [
    res.written_text,
    res.content,
    res.draft,
    res.text,
    res.review,
    res.synthesis,
    res.analysis,
    res.gap_analysis,
    res.outline,
    res.formatted_citations,
    res.formatted_text,
    res.reviewer_comments,
    res.recommendation_explanation,
  ];

  for (const candidate of textCandidates) {
    if (typeof candidate === "string" && candidate.trim()) {
      return candidate.trim();
    }
  }

  if (typeof res.command === "string" && res.command.trim()) {
    const exitCode = res.exit_code !== undefined ? ` (exit ${String(res.exit_code)})` : "";
    const stdout = typeof res.stdout === "string" && res.stdout.trim() ? `\n\n${res.stdout.trim()}` : "";
    const stderr = typeof res.stderr === "string" && res.stderr.trim() ? `\n\n[stderr]\n${res.stderr.trim()}` : "";
    return `$ ${res.command}${exitCode}${stdout}${stderr}`;
  }

  if (Array.isArray(res.reference_entries) && res.reference_entries.length > 0) {
    return res.reference_entries.join("\n");
  }

  return "Completed.";
}
