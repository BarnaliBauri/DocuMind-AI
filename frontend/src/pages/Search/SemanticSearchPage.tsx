import { useState } from "react";
import {
  Search,
  Loader2,
  AlertCircle,
  Sparkles,
  X,
  FileSearch,
} from "lucide-react";

import AppLayout from "../../components/layout/AppLayout";
import FileTypeIcon from "../../components/common/FileTypeIcon";
import {
  searchDocuments,
  type SearchResult,
} from "../../services/api/searchService";

function SemanticSearchPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [error, setError] = useState("");

  async function handleSearch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const trimmedQuery = query.trim();

    if (!trimmedQuery) {
      setError("Please enter something to search.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setSearched(false);
      setResults([]);

      const response = await searchDocuments({
        query: trimmedQuery,
        top_k: 5,
        min_similarity: 0.50,
      });

      setResults(response.results);
      setSearched(true);
    } catch (err: unknown) {
      console.error("Semantic search failed:", err);

      setError(
        "Unable to perform semantic search. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  function clearSearch() {
    setQuery("");
    setResults([]);
    setError("");
    setSearched(false);
  }

  return (
    <AppLayout
      title="Semantic Search"
      description="Find relevant information across your documents using AI."
    >
      <div className="semantic-search-page mx-auto w-full max-w-5xl space-y-7 sm:space-y-8">

        {/* Search introduction */}
        <section className="animate-fade-in">
          <div className="mb-3 flex items-center gap-2">
            <div className="premium-icon-tile rounded-xl p-2.5">
              <Sparkles className="h-5 w-5 text-indigo-600" />
            </div>

            <span className="text-sm font-semibold text-indigo-600">
              AI-Powered Discovery
            </span>
          </div>

          <h2 className="text-2xl font-bold text-slate-900">
            Search your knowledge base
          </h2>

          <p className="mt-2 text-sm leading-6 text-slate-500">
            Ask questions or describe what you're looking for.
            DocuMind AI finds relevant passages based on meaning,
            not just matching keywords.
          </p>
        </section>

        {/* Search form */}
        <form
          onSubmit={handleSearch}
          className="semantic-search-form premium-panel rounded-2xl p-4 shadow-sm transition-all duration-300 sm:p-6"
        >
          <label
            htmlFor="semantic-query"
            className="mb-3 block text-sm font-semibold text-slate-700"
          >
            What would you like to find?
          </label>

          <div className="flex flex-col gap-3 sm:flex-row">
            <div className="semantic-search-input flex min-w-0 flex-1 items-center gap-3 rounded-xl border border-slate-200 bg-slate-50/70 px-4 transition-all duration-200 focus-within:border-indigo-400 focus-within:bg-white focus-within:ring-4 focus-within:ring-indigo-100/70">
              <Search className="h-5 w-5 shrink-0 text-slate-400" />

              <input
                id="semantic-query"
                type="text"
                value={query}
                onChange={(event) => {
                  setQuery(event.target.value);
                  if (error) setError("");
                }}
                placeholder="e.g. What features does the application support?"
                maxLength={2000}
                disabled={loading}
                className="h-12 w-full bg-transparent text-sm text-slate-800 outline-none placeholder:text-slate-400 disabled:opacity-60"
              />

              {query && (
                <button
                  type="button"
                  onClick={clearSearch}
                  aria-label="Clear search"
                  disabled={loading}
                  className="rounded-md p-1 text-slate-400 transition hover:bg-slate-200 hover:text-slate-700 disabled:opacity-50"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>

            <button
              type="submit"
              disabled={loading || !query.trim()}
              className="premium-primary-button flex h-12 items-center justify-center gap-2 rounded-xl px-6 text-sm font-semibold text-white transition-all duration-200 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Searching...
                </>
              ) : (
                <>
                  <Search className="h-4 w-4" />
                  Search
                </>
              )}
            </button>
          </div>

          <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs text-slate-400">
              Searches your completed documents using semantic similarity.
            </p>

            <span className="text-xs font-medium text-slate-400">
              AI-powered retrieval
            </span>
          </div>
        </form>

        {/* Error message */}
        {error && (
          <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />

            <div>
              <p className="font-semibold">Search failed</p>
              <p className="mt-1">{error}</p>
            </div>
          </div>
        )}

        {/* Loading state */}
        {loading && (
          <div className="premium-panel flex flex-col items-center justify-center rounded-2xl px-6 py-16">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-50">
              <Loader2 className="h-8 w-8 animate-spin text-indigo-600" />
            </div>

            <p className="mt-5 font-semibold text-slate-700">
              Searching your documents...
            </p>

            <p className="mt-2 text-center text-sm text-slate-400">
              Comparing your query with document embeddings.
            </p>
          </div>
        )}

        {/* Search results */}
        {!loading && searched && (
          <section className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-semibold text-slate-900">
                  Search Results
                </h3>

                <p className="mt-1 text-sm text-slate-500">
                  {results.length} matching passage
                  {results.length !== 1 ? "s" : ""} found
                </p>
              </div>

              <span className="rounded-full bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700">
                <Sparkles className="mr-1 inline h-3.5 w-3.5" />
                Semantic Search
              </span>
            </div>

            {results.length === 0 ? (
              <div className="premium-empty-state rounded-2xl border border-slate-200 bg-white px-6 py-14 text-center">
                <Search className="mx-auto h-9 w-9 text-slate-300" />

                <h4 className="mt-4 font-semibold text-slate-800">
                  No relevant results found
                </h4>

                <p className="mt-2 text-sm leading-6 text-slate-500">
                  Try different keywords or describe your question
                  in another way.
                </p>
              </div>
            ) : (
              results.map((result, index) => {
                const percentage = Math.max(
                  0,
                  Math.min(
                    100,
                    Math.round(result.similarity_score * 100)
                  )
                );

                return (
                  <article
                    key={`${result.document_id}-${result.chunk_index}`}
                    className="semantic-search-form premium-panel rounded-2xl p-4 shadow-sm transition-all duration-300 hover:-translate-y-0.5 hover:border-indigo-200 hover:shadow-md sm:p-6"
                  >
                    {/* Document information */}
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="flex min-w-0 items-center gap-3">
                        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-slate-50">
                          <FileTypeIcon
                            fileType=""
                            filename={result.document_name}
                            size={20}
                          />
                        </div>

                        <div className="min-w-0">
                          <p className="truncate font-semibold text-slate-800">
                            {result.document_name}
                          </p>

                          <p className="mt-1 text-xs text-slate-400">
                            {result.page_number !== null
                              ? `Page ${result.page_number}`
                              : "Page information unavailable"}
                          </p>
                        </div>
                      </div>

                      {/* Similarity score */}
                      <div className="rounded-lg bg-emerald-50 px-3 py-2 text-right">
                        <p className="text-sm font-bold text-emerald-700">
                          {percentage}%
                        </p>

                        <p className="text-[10px] text-emerald-600">
                          Similarity
                        </p>
                      </div>
                    </div>

                    {/* Similarity progress */}
                    <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-indigo-500 transition-all duration-700 ease-out"
                        style={{ width: `${percentage}%` }}
                      />
                    </div>

                    {/* Retrieved passage */}
                    <div className="semantic-result-passage mt-4 rounded-xl bg-slate-50/80 p-4 sm:p-5">
                      <p className="whitespace-pre-wrap text-sm leading-7 text-slate-700">
                        {result.text}
                      </p>
                    </div>

                    <div className="mt-3 flex items-center justify-between gap-2">
                      <p className="text-xs text-slate-400">
                        Result {index + 1} · Retrieved from your document
                      </p>

                      <span className="text-xs font-medium text-indigo-500">
                        AI matched passage
                      </span>
                    </div>
                  </article>
                );
              })
            )}
          </section>
        )}

        {/* Initial empty state */}
        {!loading && !searched && !error && (
          <div className="premium-empty-state rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center transition-all duration-300">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-50">
              <FileSearch className="h-7 w-7 text-indigo-500" />
            </div>

            <h3 className="mt-5 font-semibold text-slate-800">
              Start exploring your documents
            </h3>

            <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
              Enter a natural-language query above to discover
              relevant information from your uploaded documents.
            </p>
          </div>
        )}
      </div>
    </AppLayout>
  );
}

export default SemanticSearchPage;
