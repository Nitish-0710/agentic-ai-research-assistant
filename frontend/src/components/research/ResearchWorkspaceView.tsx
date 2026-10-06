import React, { useState } from "react";
import { useWorkflow } from "../../context/useWorkflow";
import { WorkflowControlPanel } from "./WorkflowControlPanel";
import { LiteratureSearchPanel } from "./LiteratureSearchPanel";
import { PaperAnalysisPanel } from "./PaperAnalysisPanel";
import { LiteratureReviewPanel } from "./LiteratureReviewPanel";
import { ResearchGapsPanel } from "./ResearchGapsPanel";
import { ResearchOutlinePanel } from "./ResearchOutlinePanel";
import { ResearchEditorPanel } from "./ResearchEditorPanel";
import { CitationPanel } from "./CitationPanel";
import { PublicationRecommendationsPanel } from "./PublicationRecommendationsPanel";
import { ReviewerPanel } from "./ReviewerPanel";
import { EvidencePanel } from "./EvidencePanel";
import {
  PaperMetadata,
  PaperAnalysisResult,
  LiteratureReviewResult,
  LiteratureReviewTheme,
  ResearchGapItem,
  ResearchOutlineNode,
  AcademicWritingSection,
  CitationItem,
  EvidenceItem,
  PublicationRecommendation,
  ReviewScore,
  ReviewerFeedback,
} from "../../types/research";

type ResearchTab =
  | "progress"
  | "search"
  | "analysis"
  | "review"
  | "gaps"
  | "outline"
  | "writing"
  | "citations"
  | "recommendations"
  | "reviewer"
  | "evidence";

export const ResearchWorkspaceView: React.FC = () => {
  const { activeWorkflow } = useWorkflow();
  const [activeTab, setActiveTab] = useState<ResearchTab>("progress");

  // Helper parsers extracting domain data from agent_results and context
  const parseLiteratureSearchPapers = (): PaperMetadata[] => {
    if (!activeWorkflow) return [];
    const papers: PaperMetadata[] = [];
    const results = activeWorkflow.agent_results || [];

    let paperIndex = 0;
    for (const res of results) {
      if (res.result && typeof res.result === "object") {
        const resObj = res.result as Record<string, unknown>;
        if (Array.isArray(resObj.papers)) {
          for (const p of resObj.papers) {
            paperIndex++;
            if (p && typeof p === "object") {
              const paperObj = p as Record<string, unknown>;
              papers.push({
                id: String(paperObj.paper_id || paperObj.id || `paper_${paperIndex}`),
                title: String(paperObj.title || "Academic Research Paper"),
                authors: Array.isArray(paperObj.authors)
                  ? paperObj.authors.map(String)
                  : ["Research Author"],
                year: Number(paperObj.year) || 2024,
                venue: String(paperObj.venue || paperObj.journal || "Conference/Journal"),
                abstract: String(paperObj.abstract || paperObj.summary || ""),
                url: String(paperObj.url || paperObj.link || ""),
              });
            }
          }
        }
      }
    }
    return papers;
  };

  const parsePaperAnalyses = (): PaperAnalysisResult[] => {
    if (!activeWorkflow) return [];
    const analyses: PaperAnalysisResult[] = [];
    const results = activeWorkflow.agent_results || [];

    for (const res of results) {
      if (res.agent_id && res.agent_id.toLowerCase().includes("analysis")) {
        const resObj = (res.result || {}) as Record<string, unknown>;
        analyses.push({
          paper_id: String(resObj.paper_id || res.execution_id),
          title: String(resObj.title || "Analyzed Paper Title"),
          summary: String(resObj.summary || resObj.output || "Analysis completed."),
          key_findings: Array.isArray(resObj.key_findings)
            ? resObj.key_findings.map(String)
            : ["Deep methodology and contribution analysis."],
          methodology: String(resObj.methodology || "Empirical & Experimental Study"),
        });
      }
    }
    return analyses;
  };

  const parseLiteratureReview = (): LiteratureReviewResult | null => {
    if (!activeWorkflow) return null;
    const results = activeWorkflow.agent_results || [];

    for (const res of results) {
      if (res.agent_id && res.agent_id.toLowerCase().includes("review")) {
        const resObj = (res.result || {}) as Record<string, unknown>;
        return {
          title: String(resObj.title || "Synthesized Literature Review"),
          synthesis: String(
            resObj.synthesis || resObj.summary || "Literature review synthesis."
          ),
          themes: Array.isArray(resObj.themes)
            ? (resObj.themes as LiteratureReviewTheme[])
            : [
                {
                  theme: "Methodological Foundations",
                  description: "Core algorithms and theoretical formulations.",
                  supporting_sources: ["Paper A", "Paper B"],
                },
              ],
        };
      }
    }
    return null;
  };

  const parseResearchGaps = (): ResearchGapItem[] => {
    if (!activeWorkflow) return [];
    const gaps: ResearchGapItem[] = [];
    const results = activeWorkflow.agent_results || [];

    let gapIndex = 0;
    for (const res of results) {
      if (res.agent_id && res.agent_id.toLowerCase().includes("gap")) {
        const resObj = (res.result || {}) as Record<string, unknown>;
        if (Array.isArray(resObj.gaps)) {
          for (const g of resObj.gaps) {
            gapIndex++;
            if (g && typeof g === "object") {
              const gapObj = g as Record<string, unknown>;
              gaps.push({
                gap_id: String(gapObj.gap_id || `gap_${gapIndex}`),
                title: String(gapObj.title || "Unexplored Research Question"),
                description: String(gapObj.description || ""),
                impact_level: String(gapObj.impact_level || "HIGH"),
                reasoning: String(gapObj.reasoning || ""),
              });
            }
          }
        }
      }
    }
    return gaps;
  };

  const parseOutline = (): ResearchOutlineNode[] => {
    if (!activeWorkflow) return [];
    const results = activeWorkflow.agent_results || [];

    for (const res of results) {
      if (res.agent_id && res.agent_id.toLowerCase().includes("outline")) {
        const resObj = (res.result || {}) as Record<string, unknown>;
        if (Array.isArray(resObj.outline)) {
          return resObj.outline as ResearchOutlineNode[];
        }
      }
    }

    // Default structure if agent result is not yet available
    return [
      {
        id: "sec_1",
        title: "1. Introduction & Background",
        description: "Overview of research domain, problem statement, and scope.",
        subsections: [
          { id: "sec_1_1", title: "1.1 Research Context & Motivation" },
          { id: "sec_1_2", title: "1.2 Problem Formulation & Objectives" },
        ],
      },
      {
        id: "sec_2",
        title: "2. Literature Review & Related Work",
        description: "Synthesis of prior studies, methodologies, and benchmarks.",
      },
      {
        id: "sec_3",
        title: "3. Methodology & Framework Architecture",
        description: "Detailed system design, mathematical formulation, and algorithms.",
      },
      {
        id: "sec_4",
        title: "4. Experimental Evaluation & Results",
        description: "Empirical findings, performance benchmarks, and comparative analysis.",
      },
      {
        id: "sec_5",
        title: "5. Discussion & Future Directions",
        description: "Limitations, implications, and open research questions.",
      },
    ];
  };

  const parseWritingSections = (): AcademicWritingSection[] => {
    if (!activeWorkflow) return [];
    const sections: AcademicWritingSection[] = [];
    const results = activeWorkflow.agent_results || [];

    for (const res of results) {
      if (res.agent_id && res.agent_id.toLowerCase().includes("writ")) {
        const resObj = (res.result || {}) as Record<string, unknown>;
        sections.push({
          id: String(resObj.section_id || res.execution_id),
          title: String(resObj.title || "Academic Manuscript Section"),
          content: String(resObj.content || resObj.output || "Generated text..."),
          citations: Array.isArray(resObj.citations)
            ? resObj.citations.map(String)
            : ["Ref1"],
        });
      }
    }
    return sections;
  };

  const parseCitations = (): CitationItem[] => {
    if (!activeWorkflow) return [];
    const citations: CitationItem[] = [];
    const results = activeWorkflow.agent_results || [];

    results.forEach((res, resIdx) => {
      if (res.sources && Array.isArray(res.sources)) {
        res.sources.forEach((src, srcIdx) => {
          citations.push({
            id: `cit_${res.execution_id || resIdx}_${srcIdx}`,
            citation_key: typeof src === "string" ? src : "Ref",
            raw_text: typeof src === "string" ? src : JSON.stringify(src),
          });
        });
      }
    });
    return citations;
  };

  const parseRecommendations = (): PublicationRecommendation[] => {
    if (!activeWorkflow) return [];
    const recs: PublicationRecommendation[] = [];
    const results = activeWorkflow.agent_results || [];

    let recIndex = 0;
    for (const res of results) {
      if (
        res.agent_id &&
        (res.agent_id.toLowerCase().includes("pub") ||
          res.agent_id.toLowerCase().includes("recommend"))
      ) {
        const resObj = (res.result || {}) as Record<string, unknown>;
        if (Array.isArray(resObj.recommendations)) {
          for (const r of resObj.recommendations) {
            recIndex++;
            if (r && typeof r === "object") {
              const recObj = r as Record<string, unknown>;
              recs.push({
                id: String(recObj.id || `rec_${recIndex}`),
                name: String(recObj.name || "Target Publication Venue"),
                type: recObj.type === "journal" ? "journal" : "conference",
                deadline_or_frequency: String(recObj.deadline || "Annual"),
                impact_factor: String(recObj.impact_factor || "Top Tier"),
                match_rationale: String(
                  recObj.match_rationale || "High alignment with paper scope."
                ),
              });
            }
          }
        }
      }
    }
    return recs;
  };

  const parseReviewerFeedback = (): ReviewerFeedback[] => {
    if (!activeWorkflow) return [];
    const reviews: ReviewerFeedback[] = [];
    const results = activeWorkflow.agent_results || [];

    for (const res of results) {
      if (res.agent_id && res.agent_id.toLowerCase().includes("review")) {
        const resObj = (res.result || {}) as Record<string, unknown>;
        if (Array.isArray(resObj.reviews)) {
          for (const rev of resObj.reviews) {
            if (rev && typeof rev === "object") {
              const revObj = rev as Record<string, unknown>;
              reviews.push({
                reviewer_id: String(revObj.reviewer_id || "Reviewer 1"),
                reviewer_role: String(revObj.role || "Domain Expert Peer Reviewer"),
                overall_verdict: String(revObj.verdict || "REVISE"),
                scores: Array.isArray(revObj.scores) ? (revObj.scores as ReviewScore[]) : [],
                strengths: Array.isArray(revObj.strengths)
                  ? revObj.strengths.map(String)
                  : ["Novel problem formulation"],
                weaknesses: Array.isArray(revObj.weaknesses)
                  ? revObj.weaknesses.map(String)
                  : ["Needs broader experimental comparison"],
                suggestions: Array.isArray(revObj.suggestions)
                  ? revObj.suggestions.map(String)
                  : ["Include baseline comparisons in Section 4"],
              });
            }
          }
        }
      }
    }
    return reviews;
  };

  const parseAllEvidence = (): EvidenceItem[] => {
    if (!activeWorkflow) return [];
    const evList: EvidenceItem[] = [];
    const results = activeWorkflow.agent_results || [];

    results.forEach((res, resIdx) => {
      if (res.evidence && Array.isArray(res.evidence)) {
        res.evidence.forEach((ev, evIdx) => {
          evList.push({
            id: `ev_${res.execution_id || resIdx}_${evIdx}`,
            snippet: typeof ev === "string" ? ev : JSON.stringify(ev),
            source_title: `Agent Result: ${res.agent_id}`,
            confidence: res.confidence || 0.9,
            agent_id: res.agent_id,
          });
        });
      }
    });
    return evList;
  };

  const papers = parseLiteratureSearchPapers();
  const analyses = parsePaperAnalyses();
  const reviewData = parseLiteratureReview();
  const gaps = parseResearchGaps();
  const outline = parseOutline();
  const writingSections = parseWritingSections();
  const citations = parseCitations();
  const recommendations = parseRecommendations();
  const reviewerFeedback = parseReviewerFeedback();
  const allEvidence = parseAllEvidence();

  return (
    <div className="research-workspace-view">
      {/* Research Workspace Navigation Bar */}
      <nav className="research-subnav">
        <button
          className={`research-tab-btn ${activeTab === "progress" ? "active" : ""}`}
          onClick={() => setActiveTab("progress")}
          type="button"
        >
          📊 Progress & Control
        </button>
        <button
          className={`research-tab-btn ${activeTab === "search" ? "active" : ""}`}
          onClick={() => setActiveTab("search")}
          type="button"
        >
          🔍 Search ({papers.length})
        </button>
        <button
          className={`research-tab-btn ${activeTab === "analysis" ? "active" : ""}`}
          onClick={() => setActiveTab("analysis")}
          type="button"
        >
          📑 Paper Analysis ({analyses.length})
        </button>
        <button
          className={`research-tab-btn ${activeTab === "review" ? "active" : ""}`}
          onClick={() => setActiveTab("review")}
          type="button"
        >
          📚 Literature Review
        </button>
        <button
          className={`research-tab-btn ${activeTab === "gaps" ? "active" : ""}`}
          onClick={() => setActiveTab("gaps")}
          type="button"
        >
          💡 Research Gaps ({gaps.length})
        </button>
        <button
          className={`research-tab-btn ${activeTab === "outline" ? "active" : ""}`}
          onClick={() => setActiveTab("outline")}
          type="button"
        >
          📝 Outline
        </button>
        <button
          className={`research-tab-btn ${activeTab === "writing" ? "active" : ""}`}
          onClick={() => setActiveTab("writing")}
          type="button"
        >
          ✒️ Academic Writing ({writingSections.length})
        </button>
        <button
          className={`research-tab-btn ${activeTab === "citations" ? "active" : ""}`}
          onClick={() => setActiveTab("citations")}
          type="button"
        >
          🔗 Citations ({citations.length})
        </button>
        <button
          className={`research-tab-btn ${activeTab === "recommendations" ? "active" : ""}`}
          onClick={() => setActiveTab("recommendations")}
          type="button"
        >
          🎯 Target Venues ({recommendations.length})
        </button>
        <button
          className={`research-tab-btn ${activeTab === "reviewer" ? "active" : ""}`}
          onClick={() => setActiveTab("reviewer")}
          type="button"
        >
          👩‍⚖️ Reviewer Simulation ({reviewerFeedback.length})
        </button>
        <button
          className={`research-tab-btn ${activeTab === "evidence" ? "active" : ""}`}
          onClick={() => setActiveTab("evidence")}
          type="button"
        >
          🔎 Evidence & Sources ({allEvidence.length})
        </button>
      </nav>

      {/* Main Research Tab Content */}
      <div className="research-tab-content">
        {activeTab === "progress" && <WorkflowControlPanel />}
        {activeTab === "search" && <LiteratureSearchPanel papers={papers} />}
        {activeTab === "analysis" && <PaperAnalysisPanel analyses={analyses} />}
        {activeTab === "review" && <LiteratureReviewPanel reviewData={reviewData} />}
        {activeTab === "gaps" && <ResearchGapsPanel gaps={gaps} />}
        {activeTab === "outline" && <ResearchOutlinePanel outline={outline} />}
        {activeTab === "writing" && <ResearchEditorPanel sections={writingSections} />}
        {activeTab === "citations" && <CitationPanel citations={citations} />}
        {activeTab === "recommendations" && (
          <PublicationRecommendationsPanel recommendations={recommendations} />
        )}
        {activeTab === "reviewer" && <ReviewerPanel reviews={reviewerFeedback} />}
        {activeTab === "evidence" && <EvidencePanel evidenceList={allEvidence} />}
      </div>
    </div>
  );
};
