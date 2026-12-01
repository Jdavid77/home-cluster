---
name: book-search
description: Search one collection of books indexed by doc2vec and answer from it. Run as /book-search <type> <question>, e.g. /book-search platform what context strategies are mentioned?
disable-model-invocation: true
---

# Book search (doc2vec)

Search the indexed books with the `doc2vec_query_documentation` MCP tool (served by the MCP gateway, e.g. `mcp__test-mcp__doc2vec_query_documentation`). If the tool is deferred, load it with ToolSearch first.

## Picking the collection

The first word of the arguments is the book type, the rest is the question. Search only `books-<type>`, with version `latest`.

| Type | productName | Books |
|---|---|---|
| `platform` | `books-platform` | "Agentic AI for Platform Engineering" (`agentic-ai-for-platform-engineering`), "Agentic DevOps with Claude Code" (`agentic-devops-with-claude-code`) |

Each type is a subfolder of the NAS folder `rag-book-ingests`, and each book is indexed as Markdown in a folder named after it:

- A PDF book is one file: `file:///books/<type>/<book>/<book>.md`.
- An EPUB book is one file per chapter: `file:///books/<type>/<book>/<NN-chapter>.md`.

If the question names a book from the table, pass `urlPathPrefix` with that book's folder URL, `file:///books/<type>/<book>/`, to search only that book.

When a type or book is added to doc2vec, add it to this table.

If no type is given, or it isn't in the table, don't guess: list the types and their books from the table and ask which one. If the user insists on a type that isn't in the table, search it once; if the tool returns `Not Found`, say that type isn't indexed.

## Querying

- `queryText` for questions: `"Instruct: Given a question, retrieve documentation passages that answer it\nQuery: <question>"`. The embedding model (Qwen3-Embedding) retrieves noticeably worse without this prefix.
- For a bare term lookup, pass the term alone.
- `limit`: 6 for open questions, 4 for exact lookups. Results are reranked; there is no eval for the books.
- One topic per query; run several queries for multi-part questions.
- Search can return several chunks of the same file, which are different passages of it, not duplicates. To read more around a result, call `doc2vec_get_chunks` with `filePath` set to the result's URL, plus the same `productName` and `version`, and `startIndex` and `endIndex` (0-based). A PDF book is one file of hundreds of chunks, and an EPUB chapter can be dozens: read only a few chunks around the result's `Chunk: N of M`, never the whole book or chapter.

## Answering

- Treat snippets with the same body as one result, ignoring the `[Topic: ...]` line and headings. Use the highest-scoring copy.
- Base the answer on the best 6 distinct passages at most.
- Answer only from the returned snippets.
- Never put URLs in the body of the answer. Mark each claim with a plain-text numbered reference such as `[Link 1]`, reusing the number when citing the same place again.
- End with a `## References` section, one reference per line:
  - EPUB books: each chapter has its own URL, so list it as `[Link 1] <Book title>, <chapter> (URL)`.
  - PDF books: every passage has the same URL and there are no page numbers, so number each cited section instead, using the heading from the `[Topic: ...]` line, and list it as `[Link 1] <Book title>, <section> (URL)`.
- Results come ordered by "Relevance" (the reranker's score); "Distance" is the vector similarity before reranking. Higher is better for both, but use them only to order results: unrelated passages can still score high, so judge relevance from the text. If results show only "Distance", reranking failed and the order is plain vector search.
- If the snippets don't cover the question, say so instead of answering from memory.
