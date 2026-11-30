---
name: docs-search
description: Answer questions from the documentation and books indexed by doc2vec: the docs of agentgateway, kagent and llmkube, and books on platform engineering and agentic DevOps ("Agentic AI for Platform Engineering", "Agentic DevOps with Claude Code"). Use whenever the user asks how to configure, use or troubleshoot one of those products, asks what one of those books says, or asks to search the docs or books.
---

# Docs search (doc2vec)

Search the indexed docs with the `doc2vec_query_documentation` MCP tool (served by the MCP gateway, e.g. `mcp__test-mcp__doc2vec_query_documentation`). If the tool is deferred, load it with ToolSearch first.

## Picking the product

productName + version select the collection. version is always `latest`.

| productName | What's in it |
|---|---|
| `agentgateway` | agentgateway docs (Kubernetes) |
| `kagent` | kagent docs |
| `llmkube` | llmkube docs |
| `books-platform` | Books: "Agentic AI for Platform Engineering", "Agentic DevOps with Claude Code" |

Pick the collection the question is about; if it could be several, search each. Docs collections are named after the product, lowercase. Book collections are `books-<type>`, one per subfolder of the NAS folder `rag-book-ingests`. A PDF book is one file, `file:///books/<type>/<file>.pdf`. An EPUB book is a folder of chapter Markdown files, `file:///books/<type>/<book>/<NN-chapter>.md`. Pass `urlPathPrefix` with the PDF's URL or the EPUB folder's URL to search only that book.

When a collection or book is added to doc2vec, add it to this table and to the description.

If the tool returns `Not Found`, that product isn't indexed. Say so and answer from other sources only if the user agrees; don't keep guessing names.

## Querying

- `queryText` for questions: `"Instruct: Given a question, retrieve documentation passages that answer it\nQuery: <question>"`. The embedding model (Qwen3-Embedding) retrieves noticeably worse without this prefix.
- For a bare field, CRD or term lookup, pass the term alone.
- `limit`: 6 for how-to questions, 4 for exact lookups. Results are reranked, so the right page is nearly always in the top 4 (eval on the agentgateway docs: 100% at 4, 87% at 1; there is no eval for the books). Docs sites repeat sections across pages, so results can include duplicates.
- One topic per query; run several queries for multi-part questions.
- If results are mostly general overview pages, search again with the product's own term for the feature (e.g. "failover" rather than "fall back when a provider fails").
- Search can return several chunks of the same page, which are different passages of it, not duplicates. To read more of a page (e.g. a complete YAML example), call `doc2vec_get_chunks` with `filePath` set to the result's URL, plus the same `productName` and `version`. Use `startIndex` and `endIndex` (0-based) to limit long pages. A PDF book is one long page of hundreds of chunks, and an EPUB chapter can be dozens: read only a few chunks around the result's `Chunk: N of M`, never the whole book or chapter.

## Answering

- Treat snippets with the same body as one result, ignoring the `[Topic: ...]` line and headings. Use the highest-scoring copy and reference its URL.
- Base the answer on the best 6 distinct passages at most.
- Answer only from the returned snippets.
- Never put URLs in the body of the answer. Mark each claim with a plain-text numbered reference such as `[Link 1]`, reusing the number when citing the same page again.
- End with a `## References` section that lists each referenced page, one per line, as `[Link 1] [Page name](URL)`.
- For EPUB books, each chapter has its own URL: cite it like a docs page, as `[Link 1] <Book title>, <chapter> (URL)`.
- For PDF books, every passage has the same URL, so number each cited book page instead, using the page from the `[Topic: <book> > Page N]` line, and list it as `[Link 1] <Book title>, p. N (URL)`. Use the PDF page from the Topic line, not the page number printed in the passage text.
- Results come ordered by "Relevance" (the reranker's score); "Distance" is the vector similarity before reranking. Higher is better for both, but use them only to order results: unrelated passages can still score high, so judge relevance from the text. If results show only "Distance", reranking failed and the order is plain vector search.
- If the snippets don't cover the question, say so instead of answering from memory.
