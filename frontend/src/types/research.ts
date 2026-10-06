export interface PaperMetadata {
  id: string;
  title: string;
  authors: string[];
  year?: number;
  venue?: string;
  abstract?: string;
  url?: string;
  citations_count?: number;
  relevance_score?: number;
}

export interface LiteratureSearchResult {
  query: string;
  papers: PaperMetadata[];
  total_found?: number;
}

export interface PaperAnalysisResult {
  paper_id: string;
  title: string;
  summary: string;
  key_findings: string[];
  methodology?: string;
  limitations?: string[];
  evidence_snippets?: string[];
}

export interface LiteratureReviewTheme {
  theme: string;
  description: string;
  supporting_sources: string[];
}

export interface LiteratureReviewResult {
  title: string;
  synthesis: string;
  themes: LiteratureReviewTheme[];
  summary_table?: Record<string, string>[];
}

export interface ResearchGapItem {
  gap_id: string;
  title: string;
  description: string;
  impact_level?: "HIGH" | "MEDIUM" | "LOW" | string;
  reasoning?: string;
  suggested_approaches?: string[];
  supporting_papers?: string[];
}

export interface ResearchOutlineNode {
  id: string;
  title: string;
  description?: string;
  subsections?: ResearchOutlineNode[];
}

export interface AcademicWritingSection {
  id: string;
  title: string;
  content: string;
  citations: string[];
  approved?: boolean;
}

export interface CitationItem {
  id: string;
  citation_key: string;
  raw_text: string;
  source_url?: string;
  paper_title?: string;
  evidence_snippet?: string;
}

export interface EvidenceItem {
  id: string;
  snippet: string;
  source_title: string;
  source_url?: string;
  confidence?: number;
  agent_id?: string;
}

export interface PublicationRecommendation {
  id: string;
  name: string;
  type: "conference" | "journal";
  deadline_or_frequency?: string;
  impact_factor?: string;
  match_rationale: string;
  acceptance_rate?: string;
  fit_score?: number;
}

export interface ReviewScore {
  category: string;
  score: number;
  max_score: number;
}

export interface ReviewerFeedback {
  reviewer_id: string;
  reviewer_role: string;
  overall_verdict: "ACCEPT" | "REVISE" | "REJECT" | string;
  scores: ReviewScore[];
  strengths: string[];
  weaknesses: string[];
  suggestions: string[];
}
