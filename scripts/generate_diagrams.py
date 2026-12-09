"""
Generates high-resolution architectural and process flow diagrams
for the Enterprise Knowledge Navigator documentation matching the light Indigo/Blue UI theme.
"""

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches

DIAGRAM_DIR = Path("docs/diagrams")
DIAGRAM_DIR.mkdir(parents=True, exist_ok=True)

FONT_FAMILY = "sans-serif"
COLOR_PRIMARY = "#7667D8"    # Indigo Primary
COLOR_SECONDARY = "#4F6BED"  # Royal Blue
COLOR_TEXT = "#20243A"       # Deep Charcoal
COLOR_TEAL = "#0D9488"       # Analyst Teal

plt.rcParams["font.family"] = FONT_FAMILY
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Helvetica"]


def create_diagram_overall_architecture():
    """Diagram 1: Overall System Architecture"""
    fig, ax = plt.subplots(figsize=(10, 6.5), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.5)
    ax.axis("off")

    ax.text(5, 6.1, "Enterprise Knowledge Navigator — Overall System Architecture",
            ha="center", va="center", fontsize=14, weight="bold", color=COLOR_TEXT)

    layers = [
        ("Presentation Layer (Single-Page Web Application)\nHTML5 • CSS3 Design System (#F8F9FF / #7667D8) • Vanilla ES6+ JavaScript\nRole-Based Dashboards • D3.js v7 Knowledge Graph • Agent Activity & Evaluation UI", 0.6, 4.8, 8.8, 0.9, "#EEF2FF", "#4F6BED"),
        ("API Gateway & Security Layer (FastAPI + Pydantic v2)\nREST Endpoints (/auth, /navigator, /workspace, /ml, /health)\nJWT Bearer Auth • Salted bcrypt • Document-Level RBAC Enforcement • Audit Logs", 0.6, 3.4, 8.8, 0.9, "#F5F3FF", "#7667D8"),
        ("LangGraph Agentic Orchestration & Neural Retrieval Layer\nDocument Validation Agent (pypdfium2 + Gemini VLM) • Retrieval & Answer Agent\nSentence Transformers (all-MiniLM-L6-v2) • FAISS IndexFlatL2 • Cross-Encoder Reranking • GraphRAG", 0.6, 2.0, 8.8, 0.9, "#F0FDFA", "#0D9488"),
        ("Persistence & Neural Index Layer\nSQLite (SQLAlchemy 2.0 ORM) • FAISS L2 Index (faiss_l2.index)\nSHA-256 Embeddings Cache (embeddings_cache.pkl) • Graph Triples & Raw Docs", 0.6, 0.6, 8.8, 0.9, "#F8FAFC", "#475569"),
    ]

    for title, x, y, w, h, bg, border in layers:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2",
                                      fc=bg, ec=border, lw=1.8)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=9.2, weight="medium", color=COLOR_TEXT, multialignment="center")

    for y in [4.8, 3.4, 2.0]:
        ax.annotate("", xy=(5, y), xytext=(5, y + 0.5),
                    arrowprops=dict(arrowstyle="<->", lw=2, color=COLOR_PRIMARY))

    out_file = DIAGRAM_DIR / "arch_overall.png"
    plt.tight_layout()
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()
    print(f"Generated: {out_file}")


def create_diagram_interaction():
    """Diagram 2: Client, Backend, Agents, and Persistence Interaction"""
    fig, ax = plt.subplots(figsize=(10, 6.2), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    ax.text(5, 5.8, "Client-Server-Agent-Storage Interaction Flow",
            ha="center", va="center", fontsize=14, weight="bold", color=COLOR_TEXT)

    boxes = [
        ("Client Browser (SPA)\nRole Cards & Auth UI\nValidate -> Confirm Upload\nSearch, Ask AI & D3 Graph", 0.5, 2.0, 2.5, 2.5, "#EEF2FF", "#4F6BED"),
        ("FastAPI + LangGraph\nAuth & RBAC Guard\nValidation & Retrieval Agents\nGemini QA/VLM & Cross-Encoder", 3.75, 1.6, 2.5, 3.3, "#F5F3FF", "#7667D8"),
        ("Data & Vector Storage\nknowledge_navigator.db (SQLite)\nfaiss_l2.index (IndexFlatL2)\nembeddings_cache.pkl & Graph", 7.0, 2.0, 2.5, 2.5, "#F0FDFA", "#0D9488"),
    ]

    for text, x, y, w, h, bg, border in boxes:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2",
                                      fc=bg, ec=border, lw=2)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=9.2, weight="medium", color=COLOR_TEXT, multialignment="center")

    ax.annotate("HTTP POST / GET\nBearer JWT", xy=(3.75, 3.6), xytext=(3.0, 3.6),
                arrowprops=dict(arrowstyle="->", lw=1.8, color=COLOR_SECONDARY),
                ha="center", va="bottom", fontsize=8, weight="bold")
    ax.annotate("Verified Citations\n& Agent Traces", xy=(3.0, 2.8), xytext=(3.75, 2.8),
                arrowprops=dict(arrowstyle="->", lw=1.8, color=COLOR_PRIMARY),
                ha="center", va="top", fontsize=8, weight="bold")

    ax.annotate("SQLAlchemy & FAISS\nAuthorized ID Filter", xy=(7.0, 3.6), xytext=(6.25, 3.6),
                arrowprops=dict(arrowstyle="->", lw=1.8, color=COLOR_PRIMARY),
                ha="center", va="bottom", fontsize=8, weight="bold")
    ax.annotate("Chunks, L2 Distances\n& Graph Triples", xy=(6.25, 2.8), xytext=(7.0, 2.8),
                arrowprops=dict(arrowstyle="->", lw=1.8, color=COLOR_TEAL),
                ha="center", va="top", fontsize=8, weight="bold")

    out_file = DIAGRAM_DIR / "arch_interaction.png"
    plt.tight_layout()
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()
    print(f"Generated: {out_file}")


def create_diagram_ingestion():
    """Diagram 3: LangGraph Validation & Neural Indexing Pipeline"""
    fig, ax = plt.subplots(figsize=(10, 5.8), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.8)
    ax.axis("off")

    ax.text(5, 5.3, "LangGraph Document Validation & Neural Indexing Pipeline",
            ha="center", va="center", fontsize=13.5, weight="bold", color=COLOR_TEXT)

    steps = [
        ("1. File Inspection\nPDF, DOCX, TXT\nMagic Bytes & Size", 0.4, 2.2, 1.5, 1.8, "#EEF2FF", "#4F6BED"),
        ("2. Deduplication\nSHA-256 Exact &\nNear-Duplicate", 2.3, 2.2, 1.5, 1.8, "#F5F3FF", "#7667D8"),
        ("3. Parse / VLM\npypdf, docx or\nGemini Multimodal", 4.2, 2.2, 1.5, 1.8, "#FEF7EC", "#B7791F"),
        ("4. Quality Gate\nBlank / Gibberish\nACCEPT or REJECT", 6.1, 2.2, 1.5, 1.8, "#F0FDFA", "#0D9488"),
        ("5. Neural Index\nall-MiniLM-L6-v2\nFAISS L2 + Graph", 8.0, 2.2, 1.6, 1.8, "#E6F6EE", "#16835D"),
    ]

    for text, x, y, w, h, bg, border in steps:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.15",
                                      fc=bg, ec=border, lw=1.8)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=8.3, weight="medium", color=COLOR_TEXT, multialignment="center")

    for i in range(len(steps) - 1):
        x1 = steps[i][1] + steps[i][3]
        x2 = steps[i + 1][1]
        ax.annotate("", xy=(x2, 3.1), xytext=(x1, 3.1),
                    arrowprops=dict(arrowstyle="->", lw=2, color=COLOR_PRIMARY))

    ax.text(8.8, 1.4, "-> FAISS IndexFlatL2 (384-dim Euclidean)\n-> SQLite Chunks + Knowledge Graph",
            ha="center", va="top", fontsize=8.5, weight="bold", color=COLOR_TEAL)

    out_file = DIAGRAM_DIR / "pipeline_ingest.png"
    plt.tight_layout()
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()
    print(f"Generated: {out_file}")


def create_diagram_neural_rag():
    """Diagram 4: LangGraph Neural Retrieval, Cross-Encoder Reranking & Citation Gate"""
    fig, ax = plt.subplots(figsize=(10, 6.0), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.0)
    ax.axis("off")

    ax.text(5, 5.5, "LangGraph Retrieval, Cross-Encoder Reranking & Citation Gate",
            ha="center", va="center", fontsize=13.5, weight="bold", color=COLOR_TEXT)

    boxes = [
        ("Query + RBAC\nScreening &\nAllowed Doc IDs", 0.4, 2.3, 1.6, 1.6, "#EEF2FF", "#4F6BED"),
        ("Query Embedding\nall-MiniLM-L6-v2\n(384-dim Float32)", 2.3, 2.3, 1.7, 1.6, "#F5F3FF", "#7667D8"),
        ("FAISS IndexFlatL2\nEuclidean Distance\n+ GraphRAG Fetch", 4.3, 2.3, 1.7, 1.6, "#F0FDFA", "#0D9488"),
        ("Cross-Encoder\nms-marco-MiniLM\nPairwise Rerank", 6.3, 2.3, 1.6, 1.6, "#FEF7EC", "#B7791F"),
        ("Gemini / Extractive\n+ 5-Point Citation\nVerification / Abstain", 8.2, 2.2, 1.5, 1.8, "#E6F6EE", "#16835D"),
    ]

    for text, x, y, w, h, bg, border in boxes:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.15",
                                      fc=bg, ec=border, lw=1.8)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=8.2, weight="bold", color=COLOR_TEXT, multialignment="center")

    for i in range(len(boxes) - 1):
        x1 = boxes[i][1] + boxes[i][3]
        x2 = boxes[i + 1][1]
        ax.annotate("", xy=(x2, 3.1), xytext=(x1, 3.1),
                    arrowprops=dict(arrowstyle="->", lw=2, color=COLOR_PRIMARY))

    out_file = DIAGRAM_DIR / "flow_search_rag.png"
    plt.tight_layout()
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()
    print(f"Generated: {out_file}")


def create_diagram_knowledge_graph():
    """Diagram 5: Knowledge Graph Pipeline & RBAC-Filtered GraphRAG Traversal"""
    fig, ax = plt.subplots(figsize=(10, 5.8), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.8)
    ax.axis("off")

    ax.text(5, 5.3, "RBAC-Filtered Knowledge Graph & GraphRAG Subgraph Traversal",
            ha="center", va="center", fontsize=13.5, weight="bold", color=COLOR_TEXT)

    steps = [
        ("Validated Docs\nSegmented Chunks\nwith Page Offsets", 0.5, 2.0, 1.8, 1.8, "#EEF2FF", "#4F6BED"),
        ("Entity & Relation\nExtraction\n5 Typed Classes", 2.8, 2.0, 1.8, 1.8, "#F5F3FF", "#7667D8"),
        ("SQLite Graph Store\nAuthorized Doc ID\nEntity & Edge Filter", 5.1, 2.0, 1.8, 1.8, "#F0FDFA", "#0D9488"),
        ("GraphRAG Expansion\nRelational Triples\nContext Injection", 7.4, 2.0, 2.1, 1.8, "#E6F6EE", "#16835D"),
    ]

    for text, x, y, w, h, bg, border in steps:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.15",
                                      fc=bg, ec=border, lw=1.8)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=8.5, weight="medium", color=COLOR_TEXT, multialignment="center")

    for i in range(len(steps) - 1):
        x1 = steps[i][1] + steps[i][3]
        x2 = steps[i + 1][1]
        ax.annotate("", xy=(x2, 2.9), xytext=(x1, 2.9),
                    arrowprops=dict(arrowstyle="->", lw=2, color=COLOR_PRIMARY))

    out_file = DIAGRAM_DIR / "pipeline_graph.png"
    plt.tight_layout()
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()
    print(f"Generated: {out_file}")


def create_diagram_user_journey():
    """Diagram 6: End-to-End User Journey"""
    fig, ax = plt.subplots(figsize=(10, 6.2), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    ax.text(5, 5.7, "Complete End-to-End User Journey Workflow",
            ha="center", va="center", fontsize=14, weight="bold", color=COLOR_TEXT)

    nodes = [
        ("Step 1: Public Portal\nLanding Overview\nSelect Role Card &\nSign In / Register", 0.5, 3.2, 2.7, 1.6, "#EEF2FF", "#4F6BED"),
        ("Step 2: RBAC Auth\nJWT Verification\nRole-Scoped Console\n(Admin/Worker/Analyst)", 3.65, 3.2, 2.7, 1.6, "#F5F3FF", "#7667D8"),
        ("Step 3: Agent 1 Ingest\nValidate Document\nVLM Check & Confirm\nFAISS L2 + Graph Index", 6.8, 3.2, 2.7, 1.6, "#F0FDFA", "#0D9488"),
        ("Step 6: Audit & Eval\nAgent Activity Logs\n10-Scenario Evaluation\nTamper Audit Trail", 6.8, 0.8, 2.7, 1.6, "#E6F6EE", "#16835D"),
        ("Step 5: Citation Gate\n5-Point Verification\nPage Preview Modal\nSafe Abstention Gate", 3.65, 0.8, 2.7, 1.6, "#FEF7EC", "#B7791F"),
        ("Step 4: Agent 2 Search\nSentenceTransformer\nFAISS L2 + Cross-Encoder\nGemini / Grounded Q&A", 0.5, 0.8, 2.7, 1.6, "#FAF5FF", "#7C3AED"),
    ]

    for text, x, y, w, h, bg, border in nodes:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.15",
                                      fc=bg, ec=border, lw=1.8)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=8.3, weight="medium", color=COLOR_TEXT, multialignment="center")

    ax.annotate("", xy=(3.65, 4.0), xytext=(3.2, 4.0), arrowprops=dict(arrowstyle="->", lw=2, color=COLOR_PRIMARY))
    ax.annotate("", xy=(6.8, 4.0), xytext=(6.35, 4.0), arrowprops=dict(arrowstyle="->", lw=2, color=COLOR_PRIMARY))
    ax.annotate("", xy=(8.15, 2.4), xytext=(8.15, 3.2), arrowprops=dict(arrowstyle="->", lw=2, color=COLOR_PRIMARY))
    ax.annotate("", xy=(6.35, 1.6), xytext=(6.8, 1.6), arrowprops=dict(arrowstyle="<-", lw=2, color=COLOR_PRIMARY))
    ax.annotate("", xy=(3.2, 1.6), xytext=(3.65, 1.6), arrowprops=dict(arrowstyle="<-", lw=2, color=COLOR_PRIMARY))

    out_file = DIAGRAM_DIR / "user_journey.png"
    plt.tight_layout()
    plt.savefig(out_file, bbox_inches="tight")
    plt.close()
    print(f"Generated: {out_file}")


def generate_all_diagrams():
    print("Generating up-to-date neural & LangGraph architectural diagrams...")
    create_diagram_overall_architecture()
    create_diagram_interaction()
    create_diagram_ingestion()
    create_diagram_neural_rag()
    create_diagram_knowledge_graph()
    create_diagram_user_journey()
    print("All 6 diagrams regenerated successfully!")


if __name__ == "__main__":
    generate_all_diagrams()
