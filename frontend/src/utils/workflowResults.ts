import {
  CitationItem,
  EvidenceItem,
  LiteratureReviewResult,
  PaperAnalysisResult,
  PaperMetadata,
  PublicationRecommendation,
  ResearchGapItem,
  ResearchOutlineNode,
  ReviewerFeedback,
} from "../types/research";
import { AgentResultItem, WorkflowStateRead } from "../types/workflow";

export interface ExtractedWorkflowPanels {
  searchQuery: string;
  papers: PaperMetadata[];
  analyses: PaperAnalysisResult[];
  reviewData: LiteratureReviewResult | null;
  gaps: ResearchGapItem[];
  outline: ResearchOutlineNode[];
  citations: CitationItem[];
  recommendations: PublicationRecommendation[];
  reviews: ReviewerFeedback[];
  evidenceList: EvidenceItem[];
}

function getLatestResult(
  results: AgentResultItem[],
  agentId: string
): AgentResultItem | undefined {
  for (let i = results.length - 1; i >= 0; i--) {
    if (results[i].agent_id === agentId) {
      return results[i];
    }
  }
  return undefined;
}

function asString(value: unknown, fallback = ""): string {
  return typeof value === "string" ? value : fallback;
}

function asStringArray(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value.filter((item): item is string => typeof item === "string");
}

function extractPapers(res?: AgentResultItem): { query: string; papers: PaperMetadata[] } {
  if (!res?.result) return { query: "Academic Research Query", papers: [] };
  const query = asString(res.result.query, "Academic Research Query");
  const rawPapers = Array.isArray(res.result.papers) ? res.result.papers : [];

  const papers: PaperMetadata[] = rawPapers
    .filter((p): p is Record<string, unknown> => Boolean(p && typeof p === "object"))
    .map((p, idx) => ({
      id: asString(p.id || p.paper_id, `paper-${idx + 1}`),
      title: asString(p.title, "Untitled Paper"),
      authors: asStringArray(p.authors),
      year: typeof p.year === "number" ? p.year : undefined,
      venue: asString(p.venue) || undefined,
      abstract: asString(p.abstract) || undefined,
      url: asString(p.url) || undefined,
      citations_count:
        typeof p.citations_count === "number"
          ? p.citations_count
          : typeof p.citationCount === "number"
          ? p.citationCount
          : undefined,
      relevance_score:
        typeof p.relevance_score === "number" ? p.relevance_score : undefined,
    }));

  return { query, papers };
}

function extractAnalyses(res?: AgentResultItem): PaperAnalysisResult[] {
  if (!res?.result) return [];
  if (Array.isArray(res.result.analyses)) {
    return res.result.analyses as PaperAnalysisResult[];
  }
  const analysisText = asString(res.result.analysis);
  if (!analysisText) return [];

  return [
    {
      paper_id: res.execution_id,
      title: asString(res.result.objective, "Paper Analysis Summary"),
      summary: analysisText,
      key_findings: [],
      evidence_snippets: (res.evidence || [])
        .map((e) => (typeof e === "string" ? e : JSON.stringify(e)))
        .slice(0, 5),
    },
  ];
}

function extractReview(res?: AgentResultItem): LiteratureReviewResult | null {
  if (!res?.result) return null;
  if (typeof res.result.synthesis === "string") {
    return {
      title: asString(res.result.title, "Literature Review Synthesis"),
      synthesis: res.result.synthesis,
      themes: Array.isArray(res.result.themes) ? res.result.themes : [],
    };
  }
  const reviewText = asString(res.result.review);
  if (!reviewText) return null;

  return {
    title: asString(res.result.objective, "Literature Review Synthesis"),
    synthesis: reviewText,
    themes: [],
  };
}

function extractGaps(res?: AgentResultItem): ResearchGapItem[] {
  if (!res?.result) return [];
  if (Array.isArray(res.result.gaps)) {
    return res.result.gaps as ResearchGapItem[];
  }
  const gapText = asString(res.result.gap_analysis);
  if (!gapText) return [];

  return [
    {
      gap_id: res.execution_id,
      title: asString(res.result.objective, "Identified Research Gaps"),
      description: gapText,
      impact_level: "MEDIUM",
    },
  ];
}

function extractOutline(res?: AgentResultItem): ResearchOutlineNode[] {
  if (!res?.result) return [];
  if (Array.isArray(res.result.nodes)) {
    return res.result.nodes as ResearchOutlineNode[];
  }
  const outlineText = asString(res.result.outline);
  if (!outlineText) return [];

  const lines = outlineText
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean);

  if (lines.length === 0) return [];

  return lines.map((line, idx) => ({
    id: `${res.execution_id}-node-${idx}`,
    title: line.replace(/^#+\s*/, ""),
  }));
}

function extractCitations(res?: AgentResultItem): CitationItem[] {
  if (!res?.result) return [];
  const entries = asStringArray(res.result.reference_entries);
  if (entries.length > 0) {
    return entries.map((entry, idx) => ({
      id: `${res.execution_id}-cit-${idx}`,
      citation_key: `REF-${idx + 1}`,
      raw_text: entry,
    }));
  }
  const formatted = asString(res.result.formatted_citations || res.result.formatted_text);
  if (!formatted) return [];

  return [
    {
      id: res.execution_id,
      citation_key: asString(res.result.style, "CIT"),
      raw_text: formatted,
    },
  ];
}

function extractRecommendations(
  confRes?: AgentResultItem,
  jourRes?: AgentResultItem
): PublicationRecommendation[] {
  const items: PublicationRecommendation[] = [];

  const pushVenues = (
    res: AgentResultItem | undefined,
    key: string,
    type: "conference" | "journal"
  ) => {
    if (!res?.result) return;
    const venues = res.result[key];
    if (!Array.isArray(venues)) return;
    venues.forEach((v, idx) => {
      if (typeof v === "string") {
        items.push({
          id: `${type}-${idx}`,
          name: v,
          type,
          match_rationale: asString(res.result?.recommendation_explanation, "Matched to research topic"),
        });
      } else if (v && typeof v === "object") {
        const obj = v as Record<string, unknown>;
        items.push({
          id: asString(obj.id, `${type}-${idx}`),
          name: asString(obj.name || obj.title, "Recommended Venue"),
          type,
          deadline_or_frequency: asString(obj.deadline || obj.frequency) || undefined,
          impact_factor: asString(obj.impact_factor) || undefined,
          match_rationale: asString(
            obj.rationale || obj.match_rationale || res.result?.recommendation_explanation,
            "Matched to research topic"
          ),
          fit_score: typeof obj.score === "number" ? obj.score : undefined,
        });
      }
    });
  };

  pushVenues(confRes, "recommended_conferences", "conference");
  pushVenues(jourRes, "recommended_journals", "journal");
  return items;
}

function extractReviews(res?: AgentResultItem): ReviewerFeedback[] {
  if (!res?.result) return [];
  const comments = asString(res.result.reviewer_comments);
  const suggestions = asStringArray(res.result.improvement_suggestions);
  const overall = asString(res.result.overall_assessment, "REVISE");

  if (!comments && suggestions.length === 0) return [];

  return [
    {
      reviewer_id: res.execution_id,
      reviewer_role: "Simulated Peer Reviewer",
      overall_verdict: overall.toUpperCase().includes("ACCEPT") ? "ACCEPT" : "REVISE",
      scores: [],
      strengths: comments ? [comments] : [],
      weaknesses: [],
      suggestions,
    },
  ];
}

function extractEvidence(results: AgentResultItem[]): EvidenceItem[] {
  const items: EvidenceItem[] = [];
  results.forEach((res) => {
    const evList = Array.isArray(res.evidence) ? res.evidence : [];
    evList.forEach((ev, idx) => {
      if (typeof ev === "string") {
        items.push({
          id: `${res.execution_id}-ev-${idx}`,
          snippet: ev,
          source_title: res.agent_id,
          confidence: res.confidence,
          agent_id: res.agent_id,
        });
      } else if (ev && typeof ev === "object") {
        const obj = ev as Record<string, unknown>;
        items.push({
          id: `${res.execution_id}-ev-${idx}`,
          snippet: asString(obj.abstract || obj.snippet || obj.content, JSON.stringify(obj)),
          source_title: asString(obj.title || obj.source, res.agent_id),
          source_url: asString(obj.url) || undefined,
          confidence: res.confidence,
          agent_id: res.agent_id,
        });
      }
    });
  });
  return items;
}

export function extractWorkflowPanels(
  workflow: WorkflowStateRead | null
): ExtractedWorkflowPanels {
  const results = workflow?.agent_results ?? [];
  const { query, papers } = extractPapers(
    getLatestResult(results, "literature_search_agent")
  );

  return {
    searchQuery: query,
    papers,
    analyses: extractAnalyses(getLatestResult(results, "paper_analysis_agent")),
    reviewData: extractReview(getLatestResult(results, "literature_review_agent")),
    gaps: extractGaps(getLatestResult(results, "research_gap_agent")),
    outline: extractOutline(getLatestResult(results, "outline_agent")),
    citations: extractCitations(getLatestResult(results, "citation_agent")),
    recommendations: extractRecommendations(
      getLatestResult(results, "conference_agent"),
      getLatestResult(results, "journal_agent")
    ),
    reviews: extractReviews(getLatestResult(results, "reviewer_agent")),
    evidenceList: extractEvidence(results),
  };
}
